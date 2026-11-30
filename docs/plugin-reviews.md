# Third-party plugin reviews

Every community plugin is source-reviewed before it is installed, and it is installed from the exact tarball that was reviewed (`npm pack`), into its own `DSH_HOME`.

Checks: dependencies and install scripts; `child_process`/`eval`/`new Function`; outbound network calls; reads of env vars, home directory, credentials; file writes and deletes outside the plugin's own folder; obfuscated or encoded code.

| Plugin | Version | Deps / install scripts | Network | Files | Verdict |
| --- | --- | --- | --- | --- | --- |
| [dsh-readprune](https://github.com/songrui111/dsh-readprune) | 0.6.0 | none / none | none | writes and prunes its own archive under `$DSH_HOME`; delete paths are confined to that folder | OK |
| [@lightcheng/dsh-strata](https://github.com/light-cheng/dsh-strata) | 0.5.1 | none (peer: official dsh packages) / none | browser UI calls same-origin dsh API only | writes 0600 files under `$DSH_HOME/strata`; reads `STRATA_*` env vars for tuning | OK |

Queued for review: dsh-context-compression-improved 0.15.9 (has runtime deps incl. `@huggingface/tokenizers` and another plugin), @zoria-lind/dsh-token-optimizer 3.0.0, dsh-ops 0.5.7, billion-context 0.1.218 (has a `prepare` script), @shuind/dsh-codex-harness 0.3.5 (has a `prepare` script).

## First run (2026-11-30, one run each, log-counting task)

| Variant | Correct | Steps | Input | Output | Cache read |
| --- | --- | --- | --- | --- | --- |
| baseline | yes | 6 | 1,621 | 595 | 36,992 |
| dsh-readprune | no (did not use the required answer format) | 5 | 7,276 | 507 | 26,240 |
| dsh-strata | yes | 4 | 7,713 | 480 | 21,632 |

One run per variant is not evidence; baseline itself took 4 steps in an earlier run. The task is also too small for strata's compaction to trigger (it starts at ~20k tokens of pressure).
