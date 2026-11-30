# dsh-costbench

Which DeepSeek Harness (dsh) token-saving plugins and settings actually cut cost, and which ones quietly break tasks?

dsh-costbench runs the same fixed task set in `dsh --profile headless --json` under different plugin setups (one `--patch` overlay per setup), repeats each run, and reports tokens, cache hits, estimated cost and task success side by side.

## Status

Prototype (2026-11-30). Verified end to end on dsh 0.2.2-rc.5 with the DeepSeek API:

- headless runs emit per-step `inputTokens`, `outputTokens` and `cacheReadTokens`;
- a variant is a small patch file, e.g. disabling the built-in tool-result pruner:

  ```yaml
  - id: tool-result-pruner
    disabled: true
  ```

First 3-variant run (one log-counting task, all three answered correctly):

| Variant | Steps | Input | Output | Cache read |
| --- | --- | --- | --- | --- |
| baseline | 4 | 3,220 | 397 | 28,288 |
| no-pruner | 6 | 1,666 | 592 | 37,248 |
| pruner-aggressive | 5 | 1,490 | 630 | 31,744 |

Step counts vary between runs, so the real benchmark repeats every task 3-5 times per variant.

## Run the prototype

Requires Node.js 24.9+, `npm i @deepseek-ai/dsh`, a DeepSeek API key, and Python 3.

```sh
python3 prototype/run.py baseline no-pruner pruner-aggressive
```

Paths at the top of `prototype/run.py` point to the author's environment; edit them for yours.

## Run the benchmark

```sh
cd bench
export DSH_BIN=/path/to/node_modules/.bin/dsh DEEPSEEK_API_KEY=...
export COSTBENCH_HOMES='{"strata": "/path/to/dsh-home-with-strata"}'   # plugin variants
python3 run.py --variants baseline,strata --repeats 4 --budget-cny 10
python3 report.py results/run.jsonl
```

`bench/tasks.py` holds 24 tasks (read-and-answer, code edits graded by hidden tests, longer-context lookups); every check was validated against a reference solution.

## Roadmap

1. Task set: 20-30 realistic tasks with automatic checks.
2. Repeated runs, mean and spread, cost in CNY with DeepSeek peak/off-peak prices.
3. Third-party token-saver plugins, each source-reviewed before it is installed in an isolated `DSH_HOME`.
4. Leaderboard + a dsh plugin that shows results and applies the best setup.

## License

MIT
