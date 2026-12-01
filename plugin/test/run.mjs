// Local checks without a running dsh host: render, advice, apply paths, and plugin wiring.
import assert from 'node:assert/strict'
import { apply, apply_, installedPackages, loadBoard, pickLanguage, renderBoard, renderCheck, systemLocale, winner } from '../index.js'

const board = loadBoard()
const w = winner(board)
assert.equal(w.install.package, 'dsh-readprune')

for (const lang of ['en', 'zh']) {
  const text = renderBoard(board, lang)
  assert.match(text, /readprune 0\.6\.0/)
  assert.match(text, /−9%/)
  assert.match(text, /−22% \(−34%~−7%\)/)
  assert.ok(Math.max(...text.split('\n').slice(3, 8).map((l) => l.length)) <= 72, 'table fits a narrow panel')
  console.log(text + '\n')
}

assert.equal(pickLanguage({}, { LANG: 'zh_CN.UTF-8' }), 'zh')
assert.equal(pickLanguage({}, { LANG: 'en_GB.UTF-8' }), 'en')
assert.equal(pickLanguage({ language: 'zh' }, {}), 'zh')
// No LANG (Windows desktop): follow the system locale.
assert.equal(pickLanguage({}, {}, 'zh-CN'), 'zh')
assert.equal(pickLanguage({}, {}, 'en-GB'), 'en')
assert.equal(pickLanguage({}, {}, ''), 'en')
assert.equal(pickLanguage({}, { LANG: 'en_GB.UTF-8' }, 'zh-CN'), 'en', 'LANG wins over the system locale')
assert.equal(pickLanguage({ language: 'en' }, {}, 'zh-CN'), 'en', 'config wins over everything')
assert.equal(typeof systemLocale(), 'string')

// A fake plugin manager standing in for dsh's.
const fakeManager = (names, outcome = 'applied') => ({
  calls: [],
  async listBundles() { return names.map((name) => ({ name, installed: true, enabled: true })) },
  async installBundle(spec, opts) { this.calls.push([spec, opts]); return { application: outcome } },
})

assert.match(renderCheck(board, await installedPackages(fakeManager(['@lightcheng/dsh-strata'])), 'en'), /Missing the cheapest setup: dsh-readprune[\s\S]*dsh-strata cost \+9%/)
assert.match(renderCheck(board, await installedPackages(fakeManager(['dsh-readprune'])), 'en'), /already have the cheapest/)
assert.match(renderCheck(board, undefined, 'en'), /Could not read/)

let m = fakeManager([])
let r = await apply_(board, m, [], 'en')
assert.match(r.text, /--yes/); assert.equal(m.calls.length, 0, 'preview must not install')
r = await apply_(board, m, ['--yes'], 'en')
assert.deepEqual(m.calls, [['dsh-readprune@0.6.0', { saveExact: true }]]); assert.match(r.text, /active now/)
r = await apply_(board, fakeManager(['dsh-readprune']), ['--yes'], 'en')
assert.match(r.text, /already installed/)
r = await apply_(board, fakeManager([], 'failed'), ['--yes'], 'en')
assert.equal(r.kind, 'error')
r = await apply_(board, undefined, ['--yes'], 'en', 'tui')
assert.equal(r.kind, 'error'); assert.match(r.text, /dsh plugin --profile tui add dsh-readprune@0\.6\.0/)

// Wiring: the plugin registers /costbench and the deferred tool through ctx.inject.
const registered = {}
const child = {
  effect: (fn) => fn(),
  get: (k) => (k === 'pluginManager' ? fakeManager([]) : undefined),
  commands: { register: (d) => { registered.command = d } },
  tools: { register: (d) => { registered.tool = d } },
}
apply({ inject: (_deps, cb) => cb(child) }, { language: 'en' })
assert.equal(registered.tool, undefined, 'tool is opt-in')
apply({ inject: (_deps, cb) => cb(child) }, { language: 'en', exposeTool: true })
assert.equal(registered.command.name, 'costbench')
assert.equal(registered.tool.name, 'costbench_leaderboard')
assert.match((await registered.command.handler({ rawInput: '' })).text, /Cheapest: dsh-readprune/)
assert.match((await registered.command.handler({ rawInput: 'check' })).text, /Missing the cheapest/)
assert.equal((await registered.command.handler({ rawInput: 'nope' })).kind, 'error')
assert.match(registered.tool.execute().text, /dsh-readprune/)
console.log('all checks passed')
