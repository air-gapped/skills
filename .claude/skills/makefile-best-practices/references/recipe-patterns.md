# Recipe Patterns

Lookup patterns for writing individual recipes. Pick what you need; none of
these are required in every Makefile.

- [Target-Specific Variables](#target-specific-variables)
- [Non-Interactive Guards (CI-Safe)](#non-interactive-guards-ci-safe)
- [Color Output (Respecting NO_COLOR)](#color-output-respecting-no_color)
- [Section Headers — Group the `help` Output](#section-headers--group-the-help-output)

## Target-Specific Variables

A variable set on a target applies to that target and everything it pulls in,
so one build graph serves several flag sets:

```makefile
# Different flags for different targets
debug: CFLAGS += -g -O0 -DDEBUG
debug: all

release: CFLAGS += -O3 -DNDEBUG
release: all

test: CFLAGS += -DTEST --coverage
test: $(target)
	./run-tests
```

## Non-Interactive Guards (CI-Safe)

Anything that blocks on stdin deadlocks in CI, where there is no terminal to
answer it. Gate on an environment variable instead of a prompt:

```makefile
# BAD: Breaks in CI
confirm:
	@read -p "Are you sure? [y/N] " ans && [ "$$ans" = y ]

# GOOD: Environment variable guard
deploy: guard-CONFIRM ## Deploy (requires CONFIRM=1)
	./deploy.sh

guard-%:
	@if [ -z '${${*}}' ]; then \
		echo "ERROR: Variable $* is not set"; \
		exit 1; \
	fi
```

The `guard-%` pattern rule is reusable: depend on `guard-ANYVAR` to require
`ANYVAR` be set.

## Color Output (Respecting NO_COLOR)

Honour `NO_COLOR` (https://no-color.org) so output stays readable when piped to
a file or a CI log that does not interpret escapes:

```makefile
ifdef NO_COLOR
  CYAN :=
  GREEN :=
  RESET :=
else
  CYAN := $(shell printf '\033[36m')
  GREEN := $(shell printf '\033[32m')
  RESET := $(shell printf '\033[0m')
endif

.PHONY: build
build:
	@echo "$(CYAN)Building...$(RESET)"
	$(MAKE) all
	@echo "$(GREEN)Done$(RESET)"
```

Store the escape bytes, not the text `\033[36m`: bash's `echo` prints that
text literally, so it only colours where `/bin/sh` is dash.

## Section Headers — Group the `help` Output

The basic `help` target (SKILL.md §Minimal Skeleton) prints one flat alphabetical list and encodes no ordering. Use
`##@` headers instead whenever the Makefile is a *procedure* (release pipeline,
upgrade, migration) rather than a set of independent tasks. This is the
kubebuilder / operator-sdk convention:

```makefile
help: ## Show this help
	@awk 'BEGIN{FS=":.*?## "} \
	     /^##@/{printf "\n\033[1m%s\033[0m\n", substr($$0,5); next} \
	     /^[a-zA-Z_0-9-]+:.*?## /{printf "  \033[36m%-14s\033[0m %s\n",$$1,$$2}' $(MAKEFILE_LIST)

##@ 1 · Build
build: ## Compile the binary
test:  ## Run tests

##@ 2 · Release
push:  ## Push the image
```

```
1 · Build
  build          Compile the binary
  test           Run tests

2 · Release
  push           Push the image
```

- `substr($$0,5)` strips `##@ `; `next` stops the header line also matching the
  target rule.
- **Numbering the sections makes the help output the procedure**, so a human
  reads top-to-bottom and an agent gets the same ordering with no separate
  runbook to drift out of sync.
- Put a `##@ Help` line before the `help` target itself, or it lands under
  whatever section precedes it.
- Costs one awk clause and comments; works with `.DEFAULT_GOAL := help`.
