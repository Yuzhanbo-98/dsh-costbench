"""Turn benchmark results into plugin/data/leaderboard.json, the data the dsh-costbench plugin shows.

Cost change = ratio of summed per-task mean off-peak costs (variant / default) - 1,
with a 95% bootstrap interval that resamples the repeats within each task (seed 0, 10,000 draws).
Usage: python3 export_leaderboard.py results/<run>.regraded.jsonl [--date YYYY-MM-DD] [--billed 5.58]
"""
import argparse, collections, json, os, random, statistics as st

PLUGINS = {  # variant -> what a user installs; versions are the reviewed ones
    "readprune": {"package": "dsh-readprune", "version": "0.6.0", "url": "https://github.com/songrui111/dsh-readprune"},
    "cci": {"package": "dsh-context-compression-improved", "version": "0.15.9", "url": "https://github.com/drscrewdriver/dsh-context-compression-improved"},
    "strata": {"package": "@lightcheng/dsh-strata", "version": "0.5.1", "url": "https://github.com/light-cheng/dsh-strata"},
}
UNVERIFIED = {("strata", "session_feature_build")}  # code check could not be re-run after the grader fix


def change(means, base, tasks):
    b = sum(base[t] for t in tasks)
    return sum(means[t] for t in tasks) / b - 1 if b else None


def ci(runs, base_runs, tasks, n=10000):
    """Resample the repeated runs inside each task (run-to-run noise on this task set)."""
    rnd = random.Random(0)
    draw = lambda cs: st.mean(rnd.choices(cs, k=len(cs)))
    xs = sorted(change({t: draw(runs[t]) for t in tasks}, {t: draw(base_runs[t]) for t in tasks}, tasks) for _ in range(n))
    return [round(xs[int(n * .025)], 3), round(xs[int(n * .975)], 3)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("results")
    ap.add_argument("--date", default="2026-11-30")
    ap.add_argument("--billed", type=float, default=5.58)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "..", "plugin", "data", "leaderboard.json"))
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(a.results)]
    cost = collections.defaultdict(lambda: collections.defaultdict(list))
    ok = collections.defaultdict(lambda: [0, 0, 0])  # passed, runs, unverified
    multi = {r["task"] for r in rows if r.get("turns", 1) > 1}
    for r in rows:
        cost[r["variant"]][r["task"]].append(r["cost_cny_valley"])
        o = ok[r["variant"]]
        o[1] += 1
        if r["ok"]:
            o[0] += 1
        elif (r["variant"], r["task"]) in UNVERIFIED:
            o[2] += 1
    means = {v: {t: st.mean(c) for t, c in ts.items()} for v, ts in cost.items()}
    base = means["baseline"]
    tasks = sorted(base)
    groups = {"all": tasks, "single": [t for t in tasks if t not in multi], "sessions": [t for t in tasks if t in multi]}
    entries = []
    for v, m in means.items():
        e = {"variant": v, "label": "default dsh" if v == "baseline" else PLUGINS[v]["package"],
             **({} if v == "baseline" else {"install": PLUGINS[v]}),
             "passed": ok[v][0], "runs": ok[v][1], "unverified": ok[v][2],
             "mean_cost_cny": round(st.mean(m[t] for t in tasks), 5)}
        if v != "baseline":
            for g, ts in groups.items():
                e[g] = {"change": round(change(m, base, ts), 3), "ci95": ci(cost[v], cost["baseline"], ts)}
        entries.append(e)
    entries.sort(key=lambda e: e.get("all", {}).get("change", 0))
    out = {"date": a.date, "dsh": rows[0]["versions"].get("dsh"), "model": "deepseek-flash",
           "tasks": len(tasks), "single_turn_tasks": len(groups["single"]), "session_tasks": len(groups["sessions"]),
           "repeats": max(r["repeat"] for r in rows) + 1, "runs": len(rows), "billed_cny": a.billed,
           "source": "https://github.com/Yuzhanbo-98/dsh-costbench", "entries": entries}
    with open(a.out, "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
        f.write("\n")
    for e in entries:
        print(e["variant"], e.get("all"), e.get("single"), e.get("sessions"), e["passed"], e["runs"], e["unverified"])


if __name__ == "__main__":
    main()
