# Tokenizer loading security: fixes reachable without `trust_remote_code`

Load when deciding a transformers pin for an engine install, or when a
preflight tool loads tokenizers from repos it does not control.

Three 2026 fixes landed in this exact code path. All are reachable from a plain
`AutoTokenizer.from_pretrained(...)` on a hostile repo, with **no**
`trust_remote_code`, which is the assumption most preflight code is built on.

| Fix | Shipped | What a hostile repo could do |
|---|---|---|
| **#46279** | v5.13.0 | Put `"vocab_file": "/etc/x"` or `"../x"` in `tokenizer_config.json`; the value was kept and opened verbatim — **arbitrary local file read**. Now the repo-resolved path wins over a config-supplied one for `vocab_file` / `merges_file` / `tokenizer_file`, while an explicit user kwarg is still honoured. |
| **#47498** | v5.15.0 | Put regex metacharacters in the tokenizer filename; it was passed straight to `re.search()` as a pattern — **ReDoS** via catastrophic backtracking. Now `re.escape()`d. |
| **#46191** | v5.10.1 | Name a chat template `"../../foo"`; template names became `<name>.jinja` paths under a directory join, so `save_pretrained` **wrote outside the target directory**. Names are now restricted to plain filenames in both `PreTrainedTokenizerBase.save_pretrained` and `ProcessorMixin.save_pretrained`. |

**Floor: transformers ≥ 5.15.0** clears all three. Check whether the engine's
floor reaches it before relying on it:

| vLLM | `requirements/common.txt` | Clears |
|---|---|---|
| v0.27.0, v0.28.0 | `transformers >= 5.5.3` | none of the three |
| v0.29.0, v0.30.0 | `transformers >= 5.10.4` | #46191 only |
| v0.31.0 | `transformers >= 5.10.4, < 5.18.0` | #46191 only |
| v0.32.0 | `transformers >= 5.16.1, < 5.20.0` | all three |
| v0.33.0 | `transformers >= 5.16.1, < 5.21.0` | all three |
| v0.34.0 | `transformers >= 5.16.1, < 5.23.0` | all three |
| v0.35.0 | `transformers >= 5.16.1, < 5.26.0` | all three |

On vLLM ≤ v0.31.0 an install resolving `transformers` from the engine floor
alone lands on 5.10.4, leaving the arbitrary-file-read and the ReDoS open:
**pin transformers explicitly at ≥ 5.15.0** there. From v0.31.0 the requirement
also carries an **upper bound**; keep any explicit pin inside it or the resolver
rejects the combination.

The version vLLM tests is a third number in a different file, and only
`common.txt` binds an install:

| File | v0.32.0 | What it governs |
|---|---|---|
| `requirements/common.txt` | `transformers >= 5.16.1, < 5.20.0` | what `pip install vllm` **enforces** |
| `requirements/test/{cuda,cpu,rocm}.txt` | `transformers==5.19.0` | what **CI validates** |

A release-note line "Transformers bumped to X" can name the **test pin**, not
the floor (v0.28.0 and v0.31.0 both did). Read both files at the tag you deploy,
and prefer the test-pin version: it is inside the cap and it is the one CI ran.
Test pins: v0.34.0 `5.22.0`, v0.35.0 `5.25.1`. The v0.35.0 pin is below the
5.26.0 cap and above 5.22.2, the release that hardened the chat-template
sandbox (`chat-template-contract.md`).

Two traps in the third fix's version numbers, both of which point the wrong way:

- The advisory records `first_patched_version: 5.10.0`, and **5.10.0 is yanked
  on PyPI** — its own yank reason reads *"We pushed from a week old main branch
  … mostly it is missing a bunch of fixes!"*. A resolver picking the latest will
  skip it, **but `transformers==5.10.0` pinned exactly still installs**, because
  pip honours an exact pin over a yank. An air-gapped mirror built from a pinned
  requirements file is exactly where that happens, and the advisory will tell
  you that version is patched. The first installable fix is **5.10.1**.
- vLLM's `>= 5.10.4` clears this one comfortably, which is why it is the only
  one of the three the engine floor covers.

The operational point is narrower than "untrusted models are dangerous". The
`trust_remote_code` flag is the control everyone reaches for, and none of these
three needed it. Treat **repo provenance**, not the flag, as the boundary — the
same conclusion `vllm-configuration` reaches from the opposite direction, where
a loader passed an inert `trust_remote_code` onward and executed model code with
it set to `False`.
