<p align="center"><b>English</b> | <a href="README.zh.md">中文</a></p>

<h1 align="center">dsh-costbench</h1>

<p align="center">
  <b>Which token-saving DeepSeek Harness (dsh) plugins actually cut cost, and which ones quietly break tasks?</b><br>
  Fixed tasks, real runs, answer checks and 95% intervals. The results ship as a dsh plugin: type <code>/costbench</code>.
</p>

<p align="center">
  <a href="https://www.npmjs.com/package/dsh-costbench"><img alt="npm" src="https://img.shields.io/npm/v/dsh-costbench?color=0F766E&label=npm"></a>
  <a href="https://awesome-dsh-plugin.com/p/Yuzhanbo-98/dsh-costbench--plugin/"><img alt="awesome-dsh-plugin" src="https://img.shields.io/badge/awesome--dsh--plugin-listed-0F766E"></a>
  <img alt="448 runs" src="https://img.shields.io/badge/runs-448-555">
  <img alt="billed" src="https://img.shields.io/badge/billed-%C2%A55.58-555">
  <a href="#license"><img alt="license" src="https://img.shields.io/badge/license-MIT-555"></a>
</p>

<p align="center"><code>dsh plugin --profile &lt;your-profile&gt; add dsh-costbench</code></p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/chart/results-en-dark.svg">
  <img alt="Cost per task vs default dsh. Only dsh-readprune is clearly cheaper: −22% in five-turn sessions (95% interval −34% to −7%). Every other change is within run-to-run noise." src="docs/chart/results-en-light.svg">
</picture>

**In one line:** only dsh-readprune saved money, about a fifth in multi-turn sessions. The two compression plugins did not save anything at 30-60k tokens of context, and no setup lost answer quality.

## Results (2026-11-30, dsh 0.2.2-rc.5, deepseek-flash)

448 runs: 28 tasks × 4 setups × 4 repeats, all at off-peak price. Billed by DeepSeek: **¥5.58** in total.

| Setup | Success | Cost per task vs default | Single-turn tasks | 5-turn sessions (95% CI) |
| --- | --- | --- | --- | --- |
| [dsh-readprune](https://github.com/songrui111/dsh-readprune) 0.6.0 | 112/112 | **−9%** | +4% | **−22%** (−34% to −7%) |
| default dsh | 112/112 | — | — | — |
| [dsh-context-compression-improved](https://github.com/drscrewdriver/dsh-context-compression-improved) 0.15.9 | 112/112 | +8% | +6% | +9% (−4% to +26%) |
| [@lightcheng/dsh-strata](https://github.com/light-cheng/dsh-strata) 0.5.1 | 110/112 (2 unverified) | +9% | +4% | +14% (−3% to +34%) |

What this says:

- **dsh-readprune is the only plugin that saved money**, and only in multi-turn sessions, where it cut cost by about a fifth by reading files by range instead of whole. The biggest win was a five-turn refactor session (−57%). No answers got worse.
- **The two compression plugins cost a little more at these sizes.** Their main savings start when context reaches tens of percent of the 1M-token window; our sessions stay around 30-60k tokens. They add prompt and tool overhead before that point. Their confidence intervals include zero, so "no saving yet" is the safe reading, not "harmful".
- **Single-turn tasks: no plugin helps.** Short tasks never trigger pruning or compression, and each plugin adds a few hundred tokens of instructions.
- **Quality held.** After fixing the grader (below), every setup answered every task correctly, except two strata runs that could not be re-verified; 4 fresh strata runs of that task all passed.

<details>
<summary><b>Notes on the numbers</b></summary>

- **Grader fix.** The first pass marked 5 runs wrong; all had the right answer with decoration (`4.95 EUR`, `/orders (374 ms average)`). The answer parser now tolerates units and notes; `bench/regrade.py` re-graded the 3 text-only cases, and the 2 strata cart-session runs (which also check code) are counted as unverified. Raw and re-graded results are both in `bench/results/`.
- **Cost scale.** Summed step usage at the price table in `run.py` gives ¥7.92, but DeepSeek billed ¥5.58 (balance 21.15 → 15.57), a steady 0.70 ratio across the run. The table overstates absolute prices; relative comparisons are unaffected. No setup shows hidden spending beyond its step usage.
- **Small sample.** 4 repeats per task; per-task step counts vary a lot (sd is about as large as the mean across tasks). Treat differences under ~10% as noise.

</details>

## How it was measured

```mermaid
flowchart LR
    T["28 fixed tasks<br/>24 single-turn<br/>4 five-turn sessions"] --> S["4 setups<br/>default + 3 plugins<br/>one DSH_HOME each"]
    S --> R["4 interleaved rounds<br/>dsh headless --json"]
    R --> U["Tokens, cache, CNY cost<br/>balance before and after"]
    R --> G["Answer checks<br/>hidden tests for code"]
    U --> C["Cost vs default<br/>95% bootstrap interval"]
    G --> C
    C --> P["/costbench in dsh"]
```

- **Setups tested as shipped.** Each plugin runs with its default settings, because that is what most users get. Every plugin is source-reviewed first and installed from the exact tarball that was reviewed ([reviews](docs/plugin-reviews.md)).
- **Single-turn and multi-turn tasks.** 24 single-turn tasks plus 4 five-turn sessions. Compression plugins act at turn ends, so only the sessions exercise them; each session ends with a question about something seen in the first turn, to catch savings that come from forgetting.
- **Repeats.** The same task can take 4 or 6 steps on different runs, so every task runs several times per setup and results are reported as mean and spread.
- **Fair ordering.** Runs are interleaved (round 1 of every task and setup, then round 2, ...), so DeepSeek's prefix cache and time-of-day affect all setups alike.
- **Hidden plugin calls.** A plugin that calls the model itself may not show up in step usage; the account balance is logged at the start and end of each run as a cross-check.
- **Not covered yet.** Only `deepseek-flash`; context windows far below the 1M-token limit, so thresholds set as a share of the window (e.g. Strata's 50 % auto-fold) never fire; Chinese public holidays are ignored in peak/off-peak pricing.

## The dsh plugin

[`plugin/`](plugin/) brings these results into DeepSeek Harness. It is listed on [awesome-dsh-plugin](https://awesome-dsh-plugin.com/p/Yuzhanbo-98/dsh-costbench--plugin/), so you can also search for costbench in Plugins → Discover.

```sh
dsh plugin --profile <your-profile> add dsh-costbench
```

In the desktop app, use Plugins → Add plugin and enter `dsh-costbench` (the CLI cannot change the desktop profile). Run the commands inside a conversation; the empty new-chat page shows no command output.

| Command | What it does |
| --- | --- |
| `/costbench` | The leaderboard: cost change vs default dsh on all tasks, single-turn tasks and 5-turn sessions, with 95% intervals and correctness. |
| `/costbench check` | Which measured plugins this profile has, and what to change. |
| `/costbench apply` | Shows what would be installed. Changes nothing. |
| `/costbench apply --yes` | Installs the cheapest setup through dsh's own plugin manager, pinned to the exact version that was measured (`dsh-readprune@0.6.0` today). |

Commands never call the model, so they cost nothing. The data is `plugin/data/leaderboard.json`, generated from the results by `bench/export_leaderboard.py`. Output follows your system language (Chinese or English).

![/costbench in the dsh web app](docs/plugin-screenshot.png)

## Run it yourself

`scripts/setup.sh` installs Node 24, dsh 0.2.2-rc.5 and one isolated `DSH_HOME` per plugin, each from the exact tarball that was reviewed (checked by sha256), and prints the env vars `bench/run.py` needs.

```sh
cd bench
export DSH_BIN=/path/to/node_modules/.bin/dsh DEEPSEEK_API_KEY=...
export COSTBENCH_HOMES='{"strata": "/path/to/dsh-home-with-strata"}'   # plugin variants
python3 run.py --variants baseline,strata --repeats 4 --budget-cny 10
python3 report.py results/run.jsonl
python3 export_leaderboard.py results/run.jsonl      # writes plugin/data/leaderboard.json
python3 ../scripts/plot_results.py                   # redraws the chart above
```

`bench/tasks.py` holds the tasks (read-and-answer, code edits graded by hidden tests, longer-context lookups, five-turn sessions); every check was validated against a reference solution. The first prototype is in `prototype/` (`python3 prototype/run.py baseline no-pruner pruner-aggressive`; its paths point to the author's environment).

## Roadmap

1. ~~Task set: 20-30 realistic tasks with automatic checks.~~
2. ~~Repeated runs, mean and spread, cost in CNY with DeepSeek peak/off-peak prices.~~
3. ~~Third-party token-saver plugins, each source-reviewed before it is installed in an isolated `DSH_HOME`.~~
4. ~~Leaderboard + a dsh plugin that shows results and applies the best setup.~~ Done: `plugin/`.
5. Longer sessions (200k+ tokens) to test compression plugins where they are meant to help.

## License

MIT
