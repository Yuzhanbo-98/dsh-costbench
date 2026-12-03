<p align="center"><a href="README.md">English</a> | <b>中文</b></p>

<h1 align="center">dsh-costbench</h1>

<p align="center">
  <b>哪些省 token 的 DeepSeek Harness（dsh）插件真的省钱？哪些会悄悄把任务做坏？</b><br>
  固定任务、真实运行、自动判分、95% 区间。结果做成了 dsh 插件，输入 <code>/costbench</code> 就能看。
</p>

<p align="center">
  <a href="https://www.npmjs.com/package/dsh-costbench"><img alt="npm" src="https://img.shields.io/npm/v/dsh-costbench?color=0F766E&label=npm"></a>
  <a href="https://awesome-dsh-plugin.com/p/Yuzhanbo-98/dsh-costbench--plugin/"><img alt="awesome-dsh-plugin" src="https://img.shields.io/badge/awesome--dsh--plugin-listed-0F766E"></a>
  <img alt="448 次运行" src="https://img.shields.io/badge/runs-448-555">
  <img alt="实际扣费" src="https://img.shields.io/badge/billed-%C2%A55.58-555">
  <a href="#许可证"><img alt="license" src="https://img.shields.io/badge/license-MIT-555"></a>
</p>

<p align="center"><code>dsh plugin --profile &lt;你的配置名&gt; add dsh-costbench</code></p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/chart/results-zh-dark.svg">
  <img alt="每个任务的花费对比默认 dsh：只有 dsh-readprune 明显更便宜，五轮对话里 −22%（95% 区间 −34% 到 −7%）；其余变化都在正常波动范围内。" src="docs/chart/results-zh-light.svg">
</picture>

**一句话结论：**只有 dsh-readprune 省了钱，多轮对话里省了大约五分之一。两个压缩插件在 3 到 6 万 token 的上下文里没有省钱，所有配置的答题质量都没有下降。

## 结果（2026-11-30，dsh 0.2.2-rc.5，deepseek-flash）

448 次运行：28 个任务 × 4 种配置 × 4 次重复，全部在低价时段。DeepSeek 实际扣费合计 **¥5.58**。

| 配置 | 答对 | 每个任务的花费（对比默认） | 单轮任务 | 五轮对话（95% 区间） |
| --- | --- | --- | --- | --- |
| [dsh-readprune](https://github.com/songrui111/dsh-readprune) 0.6.0 | 112/112 | **−9%** | +4% | **−22%**（−34% ~ −7%） |
| 默认 dsh | 112/112 | — | — | — |
| [dsh-context-compression-improved](https://github.com/drscrewdriver/dsh-context-compression-improved) 0.15.9 | 112/112 | +8% | +6% | +9%（−4% ~ +26%） |
| [@lightcheng/dsh-strata](https://github.com/light-cheng/dsh-strata) 0.5.1 | 110/112（2 次未复核） | +9% | +4% | +14%（−3% ~ +34%） |

怎么看：

- **只有 dsh-readprune 省了钱**，而且只在多轮对话里。它按行范围读文件，不把整个文件读进来，多轮对话的花费降了大约五分之一。省得最多的是一个五轮重构对话（−57%）。答案质量没有变差。
- **两个压缩插件在这个长度下反而稍贵一点。**它们主要在上下文占到 100 万 token 窗口的几成之后才开始省；我们的对话只有 3 到 6 万 token，在那之前它们只会多出提示词和工具的开销。它们的 95% 区间都包含 0，所以稳妥的说法是“还没开始省”，而不是“有害”。
- **单轮任务：没有插件有用。**短任务根本触发不了剪枝或压缩，每个插件还会多出几百 token 的说明。
- **质量没有掉。**修正评分器之后，每种配置都答对了全部任务；只有 strata 的 2 次运行没法复核，那个任务重新跑的 4 次都通过了。

<details>
<summary><b>关于这些数字</b></summary>

- **评分器修正。**第一次评分判错了 5 次，其实答案都对，只是多带了单位或说明（`4.95 EUR`、`/orders (374 ms average)`）。现在的答案解析能容忍单位和备注；`bench/regrade.py` 重新评了其中 3 个纯文本的，strata 那 2 次购物车对话还要检查代码，算作未复核。原始结果和重评结果都在 `bench/results/` 里。
- **价格换算。**用 `run.py` 里的价格表把每一步的用量加起来是 ¥7.92，但 DeepSeek 实际扣了 ¥5.58（余额 21.15 → 15.57），整轮下来稳定是 0.70 倍。价格表高估了绝对价格，但不影响相对比较。没有哪种配置在步骤用量之外偷偷多花钱。
- **样本不大。**每个任务重复 4 次；同一个任务每次走的步数差别很大（各任务的标准差和均值差不多大）。10% 以内的差别当作正常波动。

</details>

## 怎么测的

```mermaid
flowchart LR
    T["28 个固定任务<br/>24 个单轮<br/>4 个五轮对话"] --> S["4 种配置<br/>默认 + 3 个插件<br/>各用独立 DSH_HOME"]
    S --> R["交错跑 4 轮<br/>dsh headless --json"]
    R --> U["token、缓存、花费<br/>运行前后的余额"]
    R --> G["自动判分<br/>代码题跑隐藏测试"]
    U --> C["对比默认的花费<br/>95% 自助抽样区间"]
    G --> C
    C --> P["dsh 里的 /costbench"]
```

- **按默认设置测。**每个插件都用默认设置，因为大多数人装上就是这么用的。每个插件先审源码，再从审过的那个安装包装进测试环境（[审查记录](docs/plugin-reviews.md)）。
- **单轮和多轮都有。**24 个单轮任务加 4 个五轮对话。压缩插件在每轮结束时才动手，所以只有多轮对话能测到它们；每个对话最后都会问第一轮里出现过的内容，防止靠“忘掉东西”来省钱。
- **重复运行。**同一个任务，这次 4 步、下次可能 6 步，所以每种配置下每个任务都跑好几次，结果报均值和波动范围。
- **公平的顺序。**交错着跑（所有任务和配置先跑第 1 轮，再跑第 2 轮……），DeepSeek 的前缀缓存和时段对所有配置的影响一样。
- **插件自己调模型的情况。**插件如果自己调用模型，这部分用量可能不出现在步骤记录里，所以每次运行前后都记一下账户余额做交叉核对。
- **还没覆盖的。**只测了 `deepseek-flash`；上下文远没到 100 万 token 的上限，所以按窗口比例设置的阈值（比如 Strata 50% 时自动折叠）从来没触发；计算高峰和低谷价格时没考虑中国的法定节假日。

## dsh 插件

[`plugin/`](plugin/) 把这些结果搬进了 DeepSeek Harness。它已经被 [awesome-dsh-plugin](https://awesome-dsh-plugin.com/p/Yuzhanbo-98/dsh-costbench--plugin/) 收录，也可以在“插件 → 发现”里搜 costbench。

```sh
dsh plugin --profile <你的配置名> add dsh-costbench
```

桌面版的配置不能用命令行改：在“插件 → 添加插件”里填 `dsh-costbench`，装好后点“立即启用”。命令要在已有的对话里输入，新会话的空白页里不显示命令结果。

| 命令 | 作用 |
| --- | --- |
| `/costbench` | 排行榜：全部任务、单轮任务、五轮对话三类下相对默认 dsh 的花费变化，带 95% 区间和答对率。 |
| `/costbench check` | 当前配置装了哪些实测过的插件，该怎么调整。 |
| `/costbench apply` | 预览将要安装什么，不做任何改动。 |
| `/costbench apply --yes` | 通过 dsh 自带的插件管理器安装最省钱的配置，版本锁定为实测时的版本（目前是 `dsh-readprune@0.6.0`）。 |

命令不调用模型，不花钱。数据在 `plugin/data/leaderboard.json`，由 `bench/export_leaderboard.py` 从测试结果生成。输出语言跟随系统语言（中文或英文）。

![dsh 网页版里的 /costbench](docs/plugin-screenshot.png)

## 自己跑一遍

`scripts/setup.sh` 会装好 Node 24 和 dsh 0.2.2-rc.5，给每个插件建一个独立的 `DSH_HOME`，每个插件都从审过的那个安装包装（用 sha256 校验），最后打印出 `bench/run.py` 需要的环境变量。

```sh
cd bench
export DSH_BIN=/path/to/node_modules/.bin/dsh DEEPSEEK_API_KEY=...
export COSTBENCH_HOMES='{"strata": "/path/to/dsh-home-with-strata"}'   # 装了插件的配置
python3 run.py --variants baseline,strata --repeats 4 --budget-cny 10
python3 report.py results/run.jsonl
python3 export_leaderboard.py results/run.jsonl      # 生成 plugin/data/leaderboard.json
python3 ../scripts/plot_results.py                   # 重画上面的图
```

`bench/tasks.py` 里是全部任务（读文件答题、改代码并用隐藏测试判分、较长上下文的查找、五轮对话），每个检查都用参考答案验证过。最早的原型在 `prototype/` 里（`python3 prototype/run.py baseline no-pruner pruner-aggressive`，里面的路径指向作者自己的环境）。

## 路线图

1. ~~任务集：20 到 30 个带自动检查的真实任务。~~
2. ~~重复运行，报均值和波动，按 DeepSeek 高峰和低谷价格换算成人民币。~~
3. ~~第三方省 token 插件，每个都先审源码，再装进独立的 `DSH_HOME`。~~
4. ~~排行榜 + 一个能显示结果、一键装上最优配置的 dsh 插件。~~ 已完成：`plugin/`。
5. 更长的对话（20 万 token 以上），在压缩插件真正该发挥作用的长度上测它们。

## 许可证

MIT
