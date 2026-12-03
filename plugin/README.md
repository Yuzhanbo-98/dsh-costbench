**English** | [中文](https://github.com/Yuzhanbo-98/dsh-costbench/blob/main/plugin/README.zh.md)

# dsh-costbench

Which token-saving DeepSeek Harness plugins actually save money? This plugin shows the answer inside dsh, measured on real runs, and installs the winner for you.

![/costbench in the dsh web app](https://raw.githubusercontent.com/Yuzhanbo-98/dsh-costbench/main/docs/plugin-screenshot.png)

## Commands

| Command | What it does |
| --- | --- |
| `/costbench` | The leaderboard: cost change vs default dsh on all tasks, single-turn tasks and 5-turn sessions, with 95% intervals and correctness. |
| `/costbench check` | Which measured plugins this profile has, and what to change. |
| `/costbench apply` | Shows what would be installed. Changes nothing. |
| `/costbench apply --yes` | Installs the cheapest setup through dsh's own plugin manager, pinned to the exact version that was measured. |

Commands never call the model, so they cost nothing.

## Current results (2026-11-30, dsh 0.2.2-rc.5, deepseek-flash)

28 tasks (24 single-turn, 4 five-turn sessions) × 4 setups × 4 repeats = 448 runs.

| Setup | Correct | All tasks | Single-turn | Sessions (95% CI) |
| --- | --- | --- | --- | --- |
| dsh-readprune 0.6.0 | 112/112 | **−9%** | +4% | **−22%** (−34% ~ −7%) |
| default dsh | 112/112 | — | — | — |
| dsh-context-compression-improved 0.15.9 | 112/112 | +8% | +6% | +9% (−4% ~ +26%) |
| @lightcheng/dsh-strata 0.5.1 | 110/112 (2 unverified) | +9% | +4% | +14% (−3% ~ +34%) |

The compression plugins are built for much longer contexts than these sessions reach (30–60k tokens), so "no saving at this size" is the fair reading. Method, tasks and raw results: [github.com/Yuzhanbo-98/dsh-costbench](https://github.com/Yuzhanbo-98/dsh-costbench).

## Install

```bash
dsh plugin --profile <your-profile> add dsh-costbench
```

The desktop app's profile cannot be changed from the CLI: there, open Plugins → Add plugin and enter `dsh-costbench`. Run `/costbench` inside a conversation; the empty new-chat page shows no command output.

## Options

In your profile's `cordis.patch.yml`:

```yaml
- id: costbench
  config:
    language: zh        # zh or en; default follows LANG, or the system language when LANG is unset
    exposeTool: true    # also give the agent a costbench_leaderboard tool (off by default: every tool schema is sent with every request)
```

## Privacy

The numbers ship in `data/leaderboard.json`. The plugin makes no network request and no model call. The only change it can make is the install you confirm with `/costbench apply --yes`.

## License

MIT
