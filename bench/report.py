"""Summarise results/*.jsonl into a per-variant leaderboard (markdown)."""
import json, statistics as st, sys, collections
rows = [json.loads(l) for f in sys.argv[1:] for l in open(f)]
by = collections.defaultdict(list)
for r in rows: by[r["variant"]].append(r)
base = by.get("baseline")
print("| Variant | Runs | Success | Mean cost (CNY, off-peak) | ± sd | vs baseline | Mean input | Mean cache | Mean output | Mean steps |")
print("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
bmean = st.mean(r["cost_cny_valley"] for r in base) if base else None
for v, rs in sorted(by.items(), key=lambda kv: st.mean(r["cost_cny_valley"] for r in kv[1])):
    c = [r["cost_cny_valley"] for r in rs]
    m = st.mean(c)
    rel = f"{(m / bmean - 1) * 100:+.0f}%" if bmean else ""
    f = lambda k: round(st.mean(r[k] for r in rs))
    print(f"| {v} | {len(rs)} | {sum(r['ok'] for r in rs) / len(rs):.0%} | {m:.4f} | {st.pstdev(c):.4f} | {rel} | {f('input')} | {f('cache')} | {f('output')} | {st.mean(r['steps'] for r in rs):.1f} |")
