[English](https://github.com/Yuzhanbo-98/dsh-costbench/blob/main/plugin/README.md) | **中文**

# dsh-costbench（省钱实测台）

哪些省 token 的 DeepSeek Harness 插件真的省钱？这个插件在 dsh 里直接给出实测答案，并且能一键装上最省钱的那个。

![dsh 网页版里的 /costbench](https://raw.githubusercontent.com/Yuzhanbo-98/dsh-costbench/main/docs/plugin-screenshot.png)

## 命令

| 命令 | 作用 |
| --- | --- |
| `/costbench` | 排行榜：全部任务、单轮任务、五轮对话三类下相对默认 dsh 的花费变化，带 95% 区间和答对率。 |
| `/costbench check` | 当前配置装了哪些实测过的插件，该怎么调整。 |
| `/costbench apply` | 预览将要安装什么，不做任何改动。 |
| `/costbench apply --yes` | 通过 dsh 自带的插件管理器安装最省钱的配置，版本锁定为实测时的版本。 |

命令不调用模型，不花钱。

## 当前结果（2026-11-30，dsh 0.2.2-rc.5，deepseek-flash）

28 个任务（24 个单轮，4 个五轮对话）× 4 种配置 × 4 次 = 448 次运行。

| 配置 | 答对 | 全部任务 | 单轮任务 | 多轮对话（95% 区间） |
| --- | --- | --- | --- | --- |
| dsh-readprune 0.6.0 | 112/112 | **−9%** | +4% | **−22%**（−34% ~ −7%） |
| 默认 dsh | 112/112 | — | — | — |
| dsh-context-compression-improved 0.15.9 | 112/112 | +8% | +6% | +9%（−4% ~ +26%） |
| @lightcheng/dsh-strata 0.5.1 | 110/112（2 次未复核） | +9% | +4% | +14%（−3% ~ +34%） |

两个压缩插件是为超长上下文设计的，这次的对话只到 3 到 6 万 token，所以合理的解读是“在这个长度下还没省钱”。方法、任务和原始数据：[github.com/Yuzhanbo-98/dsh-costbench](https://github.com/Yuzhanbo-98/dsh-costbench)。

## 安装

```bash
dsh plugin --profile <你的配置名> add dsh-costbench
```

桌面版的配置不能用命令行改：请在“插件 → 添加插件”里填 `dsh-costbench`。装好后在已有的对话里输入 `/costbench`，新会话的空白页里不显示命令结果。

## 选项

写在配置的 `cordis.patch.yml` 里：

```yaml
- id: costbench
  config:
    language: zh        # zh 或 en，默认跟随 LANG，没有 LANG 时跟随系统语言
    exposeTool: true    # 额外给模型一个 costbench_leaderboard 工具（默认关闭：每个工具的定义都会随每次请求发送）
```

## 隐私

数据在 `data/leaderboard.json` 里随插件附带。插件不联网、不调模型，唯一可能做的改动是你用 `/costbench apply --yes` 确认的那次安装。

## 许可证

MIT
