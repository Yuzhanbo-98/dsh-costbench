# Third-party plugin reviews

Every community plugin is source-reviewed before it is installed, and it is installed from the exact tarball that was reviewed (`npm pack`), into its own `DSH_HOME`.

Checks: dependencies and install scripts; `child_process`/`eval`/`new Function`; outbound network calls; reads of env vars, home directory, credentials; file writes and deletes outside the plugin's own folder; obfuscated or encoded code.

| Plugin | Version | Deps / install scripts | Network | Files | Verdict |
| --- | --- | --- | --- | --- | --- |
| [dsh-readprune](https://github.com/songrui111/dsh-readprune) | 0.6.0 | none / none | none | writes and prunes its own archive under `$DSH_HOME`; delete paths are confined to that folder | OK |
| [@lightcheng/dsh-strata](https://github.com/light-cheng/dsh-strata) | 0.5.1 | none (peer: official dsh packages) / none | browser UI calls same-origin dsh API only | writes 0600 files under `$DSH_HOME/strata`; reads `STRATA_*` env vars for tuning | OK |
| [dsh-context-compression-improved](https://github.com/drscrewdriver/dsh-context-compression-improved) | 0.15.9 | `@huggingface/tokenizers` 0.1.3, `dsh-reference-session-collector` 0.2.12 (same author, reviewed: read-only over session logs, writes its own SQLite), js-yaml, schemastery / none | UI calls same-origin routes; optional estimator LLM endpoint is off unless the user configures it | collector writes `~/.dsh-reference-session-collector` (set `DSH_REFERENCE_SESSION_COLLECTOR_DIR`) | OK |
| [@zoria-lind/dsh-token-optimizer](https://github.com/Zoria-Lind/dsh-token-optimizer) | 3.0.0 | none / none | calls DeepSeek API with the user's key from a text-to-image module | spawns `powershell` | Skipped: declares compatibility only below dsh 0.2.2 |
| [dsh-ops](https://github.com/T-Auto/dsh-ops) | 0.5.7 | none / none | downloads PowerShell and PortableGit release binaries | spawns `cargo`, shells | Skipped: 138 MB toolkit that downloads executables; too large to review line by line, and token saving is a small part of it |
| [billion-context](https://github.com/ranxianglei/billion-context) | 0.1.218 | mysql2, zod / `prepare` | several provider endpoints | — | Skipped: shipped as minified bundles (one line is 1.4 MB), cannot be reviewed by reading |
| [@shuind/dsh-codex-harness](https://github.com/shuind/dsh-codex-harness) | 0.3.5 | schemastery, yaml, zod / `prepare` | OpenAI endpoints, GitHub release check | — | Skipped for now: built around Codex/OpenAI accounts; its remote compaction needs OpenAI |

Not on npm (skipped): LoveDoLove/dsh-token-saver, Shaw529/dsh-token-saver, dsh-cache-saver.

**Measurement caveat:** a plugin that calls the model on its own (e.g. to summarise history) may not show up in the step usage events. `run.py` therefore also records the DeepSeek account balance at the start and end of every run (`<out>.balance`), and a variant can be run on its own to compare its balance drop with its summed step cost.

## First run (2026-11-30, one run each, log-counting task)

| Variant | Correct | Steps | Input | Output | Cache read |
| --- | --- | --- | --- | --- | --- |
| baseline | yes | 6 | 1,621 | 595 | 36,992 |
| dsh-readprune | no (did not use the required answer format) | 5 | 7,276 | 507 | 26,240 |
| dsh-strata | yes | 4 | 7,713 | 480 | 21,632 |

One run per variant is not evidence; baseline itself took 4 steps in an earlier run. The task is also too small for strata's compaction to trigger (it starts at ~20k tokens of pressure).
