---
name: makefile-best-practices
description: Makefile best practices, patterns, and templates for GNU Make 4.x — dependency graphs, task-runner workflows, parallel-safe recipes, self-documenting help targets, and language-specific patterns (Go, Python, Node, Docker, Helm, POSIX).
when_to_use: Triggers on "write a Makefile", "review Makefile", "make target", "Makefile for Go/Python/Node/Docker/Helm", "fix Makefile", "parallel make", "make -j", "GNU Make", "self-documenting help target", "recursive make", a "missing separator" or "tab vs space" error, or improving any Makefile.
---

# Makefile Best Practices

**Target:** GNU Make 4.x. Covers Make as both a build system (dependency-driven
compilation) and a task runner (developer workflow automation).

**Boundary:** a Makefile that shells out to render templates is a Makefile
question here; the template body itself is `jinja-expert`.

## Write or review a Makefile

1. Classify every target: a **file target** (its recipe writes `$@`) or a
   **command** (listed in `.PHONY`). Never both.
2. For every recipe, list each file it reads as a prerequisite and each
   directory it writes into as an order-only prerequisite (`| $(BUILD_DIR)`).
3. Run the checks below on the default goal and on each target a user runs
   directly:

   | Check | Pass when |
   |---|---|
   | `make -n <goal>` | prints the recipe; no `missing separator`, no `overriding recipe for target` |
   | `make --warn-undefined-variables -n <goal>` | no `undefined variable` warning for the Makefile's own variables (it warns, it never fails) |
   | `make <goal> && make <goal>` | for a file target, the second run prints `'<file>' is up to date` and runs no recipe |
   | `make clean && make --shuffle=random -j <goal>` (4.4+), twice | both runs succeed |
   | `make help` | lists every target a user runs directly |

Done when every target is classified, every check passes, and every finding
is reported as `Makefile:<line>` with its fix.

## Golden Rules

### 0. Simplicity First

- Start with the minimum viable solution; each target does ONE thing well.
- Default to <=10 focused targets; expand only on explicit request.

### 1. Make is a Dependency Graph, Not a Script

Targets represent outputs; prerequisites represent inputs; recipes transform inputs → outputs.

```makefile
# WRONG: Script thinking - order-dependent, breaks with -j
build:
	compile src/a.c
	compile src/b.c
	link

# RIGHT: Graph thinking - declares real dependencies
program: a.o b.o
	$(CC) -o $@ $^

%.o: %.c
	$(CC) -c $< -o $@
```

### 2. Correctness Under `make -j` is the Real Bar

Always declare real dependencies.

```makefile
# WRONG: Hidden dependency, races under -j
generated.h:
	./generate-header.sh > $@

main.o: main.c  # Missing: generated.h
	$(CC) -c $< -o $@

# RIGHT: Explicit dependency
main.o: main.c generated.h
	$(CC) -c $< -o $@
```

Validate dependency correctness with `make --shuffle=random -j` (GNU Make 4.4+).
Randomizing prerequisite order exposes missing edges that a fixed order hides.

### 3. Phony vs File Targets Drive Behavior

Use `.PHONY` for commands, not for artifacts.

```makefile
.PHONY: clean test lint help  # Commands - always run
# Don't mark file-producing targets as phony
```

### 4. Variable Expansion Rules Matter

```makefile
# := immediate (evaluated when defined) - use for $(shell), most cases
FILES := $(shell find src -name '*.c')

# = deferred (evaluated when used) - use when referencing later-defined vars
CFLAGS = $(BASE_FLAGS) $(EXTRA_FLAGS)

# ?= conditional (set only if undefined) - use for user-overridable defaults
PREFIX ?= /usr/local
CC ?= gcc
```

`$(shell ...)` with `=` re-runs the command every time the variable is expanded
— always use `:=` for shell captures unless repeated execution is intentional.

### 5. Pattern Rules + Automatic Variables Enable Elegance

| Variable | Meaning |
|----------|---------|
| `$@` | Target name |
| `$<` | First prerequisite |
| `$^` | All prerequisites (deduped) |
| `$?` | Prerequisites newer than target |
| `$*` | Stem matched by `%` |
| `$(@D)` | Directory part of target |

```makefile
$(BUILD_DIR)/%.o: src/%.c | $(BUILD_DIR)
	@mkdir -p $(@D)
	$(CC) $(CFLAGS) -c $< -o $@
```

## Minimal Skeleton

The essential hygiene directives plus a self-documenting `help` target. For a
production-ready template with verbosity toggle, color output, and a GNU Make
3.82+ (`.RECIPEPREFIX`) compatibility check, see
**`references/Makefile.gnumake-template`**.

Each line of the preamble matters:

| Directive | Effect |
|---|---|
| `SHELL := bash` | Use bash (not `/bin/sh`/dash) for richer recipe syntax |
| `.SHELLFLAGS := -eu -o pipefail -c` | Unset vars, errors, and pipe failures all abort the recipe |
| `.DELETE_ON_ERROR:` | Remove the target file on recipe failure — prevents stale half-built artifacts |
| `--warn-undefined-variables` | Warn each time an undefined variable is expanded (recipe variables when the recipe runs); a warning only, never a failure |
| `--no-builtin-rules` | Strip implicit rules for faster parsing and explicit semantics |
| `.DEFAULT_GOAL := help` | Bare `make` prints help instead of building the first target |

```makefile
SHELL := bash
.SHELLFLAGS := -eu -o pipefail -c
.DELETE_ON_ERROR:
MAKEFLAGS += --warn-undefined-variables --no-builtin-rules
.DEFAULT_GOAL := help

.PHONY: build test clean help

build: ## Build the project
	go build ./...

test: ## Run tests
	go test ./...

clean: ## Remove build artifacts
	rm -rf build/

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $\$1, $\$2}'
```

When the Makefile encodes a procedure (release, upgrade, migration), group the
`help` output under numbered `##@` section headers instead of one flat list:
**`references/recipe-patterns.md`** §Section Headers.

## Essential Patterns

### Order-Only Prerequisites for Directories

```makefile
# BAD: Rebuilds when ANY file added to dir (timestamp changes)
$(objs): $(BUILD_DIR)

# GOOD: Only checks existence, not timestamp
$(objs): | $(BUILD_DIR)

$(BUILD_DIR):
	mkdir -p $@
```

### Auto-Generated Dependencies (C/C++)

```makefile
CPPFLAGS += -MMD -MP
-include $(deps)
```

Flags: `-MMD` generates `.d` files, `-MP` adds phony targets for headers (prevents errors if deleted).

### Grouped Targets (GNU Make 4.3+)

For rules producing multiple outputs, use `&:` instead of sentinel files:

```makefile
# Modern: grouped target (without -o, bison writes parser.tab.c)
parser.c parser.h &: parser.y
	bison -d -o parser.c $<

# Legacy: sentinel file pattern. The final `;` (empty recipe) keeps make from
# running its built-in yacc rule for parser.c.
.parser.sentinel: parser.y
	bison -d -o parser.c $<
	touch $@
parser.c parser.h: .parser.sentinel ;
```

### Target-Specific Variables, CI-Safe Guards, Color Output

See **`references/recipe-patterns.md`** — per-target `CFLAGS`, the reusable
`guard-%` rule for gating destructive targets on an env var instead of a
stdin prompt that deadlocks CI, and `NO_COLOR`-respecting output.

## Anti-Patterns to Avoid

### 1. Recursive Make as Architecture

```makefile
# AVOID: Incomplete dependency graph, poor -j performance
all:
	$(MAKE) -C lib
	$(MAKE) -C src  # Can't see lib's deps!

# PREFER: Non-recursive with includes
include lib/module.mk
include src/module.mk
```

If recursion is necessary, always use `$(MAKE)` not `make` (preserves jobserver).

### 2. Multi-Line Recipe `cd` Bug

```makefile
# WRONG: Each line runs in separate shell
install:
	cd /usr/local
	cp myapp bin/  # Runs in original directory!

# RIGHT: Chain commands
install:
	cd /usr/local && cp myapp bin/

# OR: Use .ONESHELL (changes all recipes)
```

**Never inline a heredoc in a recipe** — same root cause, unrecognisable
symptom. Each line still gets its own shell, so the heredoc body runs *as shell
commands*:

```makefile
# WRONG
gen:
	python3 - <<'PY'
	print("hello")
	PY
```
```
/bin/sh: -c: line 1: syntax error near unexpected token `"hello"'
```

On a terminal it does not even error: `python3 -` inherits stdin, never sees EOF,
and the build **hangs**. `.ONESHELL:` is no fix: make strips the
leading blanks of every line, so a flat body runs but indented Python breaks.
Use a sidecar script:

```makefile
# RIGHT
gen:
	python3 scripts/gen.py
```

### 3. Silencing Everything

```makefile
# BAD: CI failures are impossible to debug
build:
	@$(CC) -o $@ $^

# GOOD: Verbosity toggle
build:
	$(Q)$(CC) -o $@ $^
# Run: make V=1 for verbose
```

### 4. Non-Portable Shell Assumptions

```makefile
# BAD: Bashisms without declaring bash
build:
	[[ -f config ]] && source config  # Fails on /bin/sh

# GOOD: Declare shell or use POSIX
SHELL := bash
# OR use POSIX: [ -f config ] && . config
```

## Debugging and portability

Flag table, diagnostic functions and symptom-to-cause table for a misbehaving
Makefile, plus the GNU vs BSD vs POSIX 2024 feature matrix and shell-portability
rules: **`references/debugging-portability.md`**.

## Helm & Kubernetes Patterns

For Helm chart and Kubernetes Makefile patterns, consult
**`references/Makefile.helm-k8s`**. Key principles:

- **Artifact-first**: define chart identity once (`CHART_NAME`, `VERSION`),
  derive all artifact names — eliminates hardcoding
- **Cluster safety guards**: `verify-context` target that checks
  `kubectl config current-context` against an allowed list; all mutating
  targets depend on it
- **Air-gapped image extraction**: render with all features enabled, grep images
- **Resource ordering**: CRDs first, delete in reverse
- Do NOT set `KUBECTL_EXTERNAL_DIFF` in Makefiles — users have their own diff viewers

## Resources

Every file under `references/` is a catalog: copy the targets the project needs
(Golden Rule 0), never a whole file.

| Load when | File |
|---|---|
| Starting a Makefile for a language not listed below | `Makefile.gnumake-template` |
| Go module: build with ldflags, test, cross-compile | `Makefile.go` |
| Python project: venv, lint, typecheck, test, publish | `Makefile.python` |
| Node.js project driven through npm | `Makefile.node` |
| Building, tagging or pushing container images | `Makefile.docker` |
| Helm charts or kubectl operations | `Makefile.helm-k8s` |
| The Makefile must run under BSD make or plain POSIX make | `Makefile.portable` |
| Wiring targets into GitHub Actions or GitLab CI | `ci-integration.md` |
| Per-target flags, a CI-safe confirm guard, colour, `##@` help sections | `recipe-patterns.md` |
| A Makefile misbehaves, or GNU/BSD/POSIX feature support | `debugging-portability.md` |
