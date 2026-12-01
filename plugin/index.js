/**
 * dsh-costbench: see which token-saving DSH plugins actually save money, and apply the winner.
 *
 *   /costbench             the measured leaderboard (cost change vs default dsh, with 95% intervals)
 *   /costbench check       which measured plugins this profile has, and what to do about it
 *   /costbench apply       preview installing the cheapest measured setup
 *   /costbench apply --yes install it (pinned to the version that was measured)
 *
 * Optional (config exposeTool: true): a costbench_leaderboard tool so the agent can answer
 * "which plugin saves tokens?" itself. Off by default because every tool schema is sent with
 * every request, and a cost plugin should not add cost you did not ask for.
 *
 * Everything is local: the numbers ship in data/leaderboard.json, produced by the
 * benchmark in the same repository. No network call except the install you ask for.
 */
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

export const name = 'costbench'
export const inject = []

const HERE = dirname(fileURLToPath(import.meta.url))
const DEFINITION_ID = 'dsh-costbench'

export function loadBoard(path = join(HERE, 'data', 'leaderboard.json')) {
  return JSON.parse(readFileSync(path, 'utf8'))
}

/* ------------------------------------------------------------------ *
 * Text
 * ------------------------------------------------------------------ */

const T = {
  en: {
    title: (b) => `Token-saving plugins, measured (${b.date}, dsh ${b.dsh}, ${b.model})`,
    setup: (b) => `${b.tasks} tasks (${b.single_turn_tasks} single-turn, ${b.session_tasks} five-turn sessions) x ${b.repeats} repeats, ${b.runs} runs. Negative = cheaper than default dsh.`,
    head: ['Setup', 'Correct', 'All', 'Single', 'Sessions (95% CI)'],
    base: 'default dsh',
    unverified: (n) => `* = ${n} runs could not be re-verified after a grader fix.`,
    verdict: (w) => w
      ? `Cheapest: ${w.install.package} ${w.install.version}, mainly in multi-turn sessions. Run /costbench apply to install it.`
      : 'No plugin beat default dsh on this benchmark. Keep the default.',
    noise: 'Differences under ~10% are within run-to-run noise. Source and method: ',
    installed: 'Installed in this profile:',
    none: '(none of the measured plugins)',
    unknownInstalled: 'Could not read this profile\'s plugin list here; run /costbench check in the TUI or web app.',
    adviceWinnerMissing: (w) => `- Missing the cheapest setup: ${w.install.package}. Run /costbench apply.`,
    adviceWinnerOk: (w) => `- You already have the cheapest setup (${w.install.package}).`,
    adviceCostly: (e) => `- ${e.label} cost ${pct(e.all.change)} on this benchmark. It is built for very long contexts; if your sessions stay short, consider disabling it.`,
    previewApply: (w, how) => `This will install ${w.install.package}@${w.install.version} (the measured version) into the current profile.\n${w.install.url}\n${how}\nRun /costbench apply --yes to go ahead.`,
    viaManager: 'It is installed through dsh\'s own plugin manager, the same path as the plugin page.',
    viaCli: (cmd) => `This surface cannot install plugins. Run this in a terminal instead:\n  ${cmd}`,
    already: (w) => `${w.install.package} is already installed. Nothing to do.`,
    applied: (w, r) => `Installed ${w.install.package}@${w.install.version}.` + (r === 'restart-required' ? ' Restart dsh to load it.' : ' It is active now.'),
    failed: (w, e) => `Installing ${w.install.package} failed: ${e}`,
    noWinner: 'No plugin beat default dsh on this benchmark, so there is nothing to apply.',
    usage: 'Usage: /costbench [check | apply [--yes]]',
  },
  zh: {
    title: (b) => `省 token 插件实测排行（${b.date}，dsh ${b.dsh}，${b.model}）`,
    setup: (b) => `${b.tasks} 个任务（${b.single_turn_tasks} 个单轮，${b.session_tasks} 个五轮对话）× ${b.repeats} 次，共 ${b.runs} 次运行。负数 = 比默认 dsh 便宜。`,
    head: ['配置', '答对', '全部', '单轮', '多轮（95% 区间）'],
    base: '默认 dsh',
    unverified: (n) => `* = 有 ${n} 次在修正评分后没法复核。`,
    verdict: (w) => w
      ? `最省钱：${w.install.package} ${w.install.version}，主要省在多轮对话。输入 /costbench apply 安装。`
      : '这次实测没有插件比默认 dsh 更省，保持默认即可。',
    noise: '差距在 10% 以内基本是正常波动。数据和方法：',
    installed: '当前配置里已装：',
    none: '（实测过的插件一个都没装）',
    unknownInstalled: '这里读不到当前配置的插件列表，请在 TUI 或网页版里运行 /costbench check。',
    adviceWinnerMissing: (w) => `- 还没装最省钱的 ${w.install.package}。输入 /costbench apply 安装。`,
    adviceWinnerOk: (w) => `- 已经装了最省钱的 ${w.install.package}。`,
    adviceCostly: (e) => `- ${e.label} 在这次实测里花费 ${pct(e.all.change)}。它是为超长上下文设计的，如果你的对话一般不长，可以考虑停用。`,
    previewApply: (w, how) => `将把 ${w.install.package}@${w.install.version}（实测用的版本）装进当前配置。\n${w.install.url}\n${how}\n确认请输入 /costbench apply --yes`,
    viaManager: '通过 dsh 自带的插件管理器安装，和插件页面走同一条路。',
    viaCli: (cmd) => `这里没法直接装插件，请在终端运行：\n  ${cmd}`,
    already: (w) => `${w.install.package} 已经装好了，不用再装。`,
    applied: (w, r) => `已安装 ${w.install.package}@${w.install.version}。` + (r === 'restart-required' ? '重启 dsh 后生效。' : '现在已生效。'),
    failed: (w, e) => `安装 ${w.install.package} 失败：${e}`,
    noWinner: '这次实测没有插件比默认 dsh 更省，所以没有可以套用的配置。',
    usage: '用法：/costbench [check | apply [--yes]]',
  },
}

/** The system locale as Intl reports it. Windows sets no LANG, so this is what follows a Chinese Windows. */
export function systemLocale() {
  try {
    return Intl.DateTimeFormat().resolvedOptions().locale || ''
  } catch {
    return ''
  }
}

/** config.language, then LANG and friends, then the system locale. */
export function pickLanguage(config = {}, env = process.env, fallback = systemLocale()) {
  if (config.language === 'zh' || config.language === 'en') return config.language
  const loc = String(env.DSH_LANGUAGE || env.LC_ALL || env.LC_MESSAGES || env.LANG || fallback || '')
  return /^zh/i.test(loc) ? 'zh' : 'en'
}

/** Table label: drop the scope and the dsh- prefix so the table fits a narrow panel. */
const shortName = (pkg) => pkg.replace(/^@[^/]+\//, '').replace(/^dsh-/, '').replace(/^context-compression-/, 'compression-')

const pct = (x) => `${x > 0 ? '+' : x < 0 ? '−' : ''}${Math.round(Math.abs(x) * 100)}%`

/** The plugin that saved the most overall, if any saved at all. */
export function winner(board) {
  const best = board.entries.filter((e) => e.install && e.all).sort((a, b) => a.all.change - b.all.change)[0]
  return best && best.all.change < 0 ? best : undefined
}

function table(rows) {
  const width = (s) => [...s].reduce((n, ch) => n + (/[\u1100-\u115f\u2e80-\ua4cf\uac00-\ud7a3\uf900-\ufaff\ufe30-\ufe4f\uff00-\uff60\uffe0-\uffe6]/u.test(ch) ? 2 : 1), 0)
  const cols = rows[0].map((_, i) => Math.max(...rows.map((r) => width(r[i]))))
  return rows.map((r) => r.map((c, i) => c + ' '.repeat(cols[i] - width(c))).join('  ').trimEnd()).join('\n')
}

export function renderBoard(board, lang = 'en') {
  const t = T[lang]
  const rows = [t.head]
  for (const e of board.entries) {
    const label = e.install ? `${shortName(e.install.package)} ${e.install.version}` : t.base
    const correct = `${e.passed}/${e.runs}${e.unverified ? '*' : ''}`
    if (!e.all) {
      rows.push([label, correct, '—', '—', '—'])
      continue
    }
    const [lo, hi] = e.sessions.ci95
    rows.push([label, correct, pct(e.all.change), pct(e.single.change), `${pct(e.sessions.change)} (${pct(lo)}~${pct(hi)})`])
  }
  const unverified = board.entries.reduce((n, e) => n + (e.unverified || 0), 0)
  return [t.title(board), t.setup(board), '', table(rows), ...(unverified ? [t.unverified(unverified)] : []), '',
    t.verdict(winner(board)), t.noise + board.source].join('\n')
}

/* ------------------------------------------------------------------ *
 * Profile state
 * ------------------------------------------------------------------ */

/** Names of installed (profile) bundles, or undefined when this surface cannot tell. */
export async function installedPackages(manager) {
  if (!manager || typeof manager.listBundles !== 'function') return undefined
  const bundles = await manager.listBundles()
  return new Set(bundles.filter((b) => b.installed && b.enabled).map((b) => b.name))
}

export function renderCheck(board, installed, lang = 'en') {
  const t = T[lang]
  if (installed === undefined) return t.unknownInstalled
  const measured = board.entries.filter((e) => e.install)
  const have = measured.filter((e) => installed.has(e.install.package))
  const lines = [t.installed, have.length ? have.map((e) => `- ${e.install.package}`).join('\n') : t.none, '']
  const w = winner(board)
  if (w) lines.push(installed.has(w.install.package) ? t.adviceWinnerOk(w) : t.adviceWinnerMissing(w))
  for (const e of have) if (e !== w && e.all.change > 0.05) lines.push(t.adviceCostly(e))
  return lines.join('\n')
}

export async function apply_(board, manager, args, lang = 'en', profile = '<profile>') {
  const t = T[lang]
  const w = winner(board)
  if (!w) return { kind: 'success', text: t.noWinner }
  const spec = `${w.install.package}@${w.install.version}`
  const installed = await installedPackages(manager)
  if (installed?.has(w.install.package)) return { kind: 'success', text: t.already(w) }
  const canInstall = manager && typeof manager.installBundle === 'function'
  const cli = `dsh plugin --profile ${profile} add ${spec}`
  if (!args.includes('--yes')) return { kind: 'success', text: t.previewApply(w, canInstall ? t.viaManager : t.viaCli(cli)) }
  if (!canInstall) return { kind: 'error', text: t.viaCli(cli) }
  const result = await manager.installBundle(spec, { saveExact: true })
  if (result.application === 'failed' || result.application === 'cancelled') {
    const why = result.error?.message || result.error?.code || result.application
    return { kind: 'error', text: t.failed(w, why) }
  }
  return { kind: 'success', text: t.applied(w, result.application) }
}

/* ------------------------------------------------------------------ *
 * Plugin
 * ------------------------------------------------------------------ */

export function apply(ctx, config = {}) {
  const board = loadBoard()
  const lang = pickLanguage(config)

  ctx.inject(['commands'], (c) => {
    c.effect(() =>
      c.commands.register({
        definitionId: DEFINITION_ID,
        name: 'costbench',
        description: lang === 'zh' ? '省 token 插件实测排行，一键套用最省钱的配置' : 'Measured leaderboard of token-saving plugins; apply the cheapest',
        input: { hint: 'check | apply [--yes]' },
        async handler(invocation) {
          const args = invocation.rawInput.trim().split(/\s+/).filter(Boolean)
          const manager = c.get('pluginManager')
          try {
            if (args.length === 0 || args[0] === 'board') return { kind: 'success', text: renderBoard(board, lang) }
            if (args[0] === 'check') return { kind: 'success', text: renderCheck(board, await installedPackages(manager), lang) }
            if (args[0] === 'apply') return await apply_(board, manager, args.slice(1), lang, config.profile || process.env.DSH_PROFILE || '<profile>')
            return { kind: 'error', text: T[lang].usage }
          } catch (error) {
            return { kind: 'error', text: String(error && error.message ? error.message : error) }
          }
        },
      }),
    )
  })

  if (config.exposeTool !== true) return
  ctx.inject(['tools'], (c) => {
    c.effect(() =>
      c.tools.register({
        name: 'costbench_leaderboard',
        description:
          'Measured token cost of DeepSeek Harness token-saving plugins versus default dsh (fixed tasks, real runs). ' +
          'Use when the user asks which plugin or setting saves tokens or money.',
        parameters: { type: 'object', additionalProperties: false, properties: {} },
        output: {
          schema: { type: 'object', properties: { text: { type: 'string' } }, required: ['text'] },
          render: (_args, value) => [{ type: 'text', text: String(value && value.text ? value.text : '') }],
        },
        execute() {
          return { text: renderBoard(board, 'en') }
        },
      }),
    )
  })
}
