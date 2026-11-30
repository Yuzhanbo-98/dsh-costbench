"""Run the task suite under several dsh setups and record usage, cost and success.

Usage:
  python3 run.py --variants baseline,strata --repeats 4 [--tasks log_errors,...] [--out results/run.jsonl]

A variant is either a patch file variants/<name>.yml (applied to the shared DSH_HOME),
or a name listed in HOMES (a separate DSH_HOME with a plugin installed).
Results are appended as JSON lines; finished (task, variant, repeat) triples are skipped,
so an interrupted run can be resumed.
"""
import argparse, datetime, json, os, shutil, subprocess, sys, tempfile, time
import tasks as T

HERE = os.path.dirname(os.path.abspath(__file__))
DSH = os.environ.get("DSH_BIN", "dsh")
DEFAULT_HOME = os.environ.get("DSH_HOME", os.path.expanduser("~/.dsh"))
HOMES = json.loads(os.environ.get("COSTBENCH_HOMES", "{}"))  # {"strata": "/path/to/dsh-home"}

# CNY per million tokens, deepseek-flash (V4.1 Flash). Source: community billing plugins
# mirroring DeepSeek's price page; off-peak = half price. Verify before publishing.
PRICE = {"peak": {"input": 3.0, "cache": 0.1, "output": 9.0},
         "valley": {"input": 1.5, "cache": 0.05, "output": 4.5}}


def is_peak(ts):
    bj = datetime.datetime.fromtimestamp(ts, datetime.timezone(datetime.timedelta(hours=8)))
    return bj.weekday() < 5 and (9 <= bj.hour < 12 or 14 <= bj.hour < 18)  # holidays ignored


def cost(u, peak):
    p = PRICE["peak" if peak else "valley"]
    return (u["input"] * p["input"] + u["cache"] * p["cache"] + u["output"] * p["output"]) / 1e6


def versions(home):
    """dsh and plugin versions installed in a DSH_HOME, recorded with every result."""
    v = {}
    try:
        v["dsh"] = subprocess.run([DSH, "--version"], capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception:
        pass
    pkg = os.path.join(home, "profiles", "headless", "package.json")
    if os.path.exists(pkg):
        v.update(json.load(open(pkg)).get("dependencies", {}))
    return v


_VERS = {}


def run_one(task, variant, timeout):
    ws = tempfile.mkdtemp(prefix=f"cb-{task['id']}-")
    task["setup"](ws)
    env = dict(os.environ, DSH_HOME=HOMES.get(variant, DEFAULT_HOME))
    cmd = [DSH, "--profile", "headless"]
    patch = os.path.join(HERE, "variants", f"{variant}.yml")
    if os.path.exists(patch):
        cmd += ["--patch", patch]
    cmd += ["--permission-mode", "workspace-write", "--approval-policy", "never", "--json", ""]
    t0 = time.time()
    u = {"input": 0, "cache": 0, "output": 0, "steps": 0}
    final, reason, err, sid = "", "none", "", None
    prompts = task.get("turns") or [task["prompt"]]
    base = cmd[:-1]
    for turn, prompt in enumerate(prompts):
        c = base + (["--session-id", sid] if sid else []) + [prompt]
        try:
            p = subprocess.run(c, cwd=ws, env=env, capture_output=True, text=True, timeout=timeout)
            out, err = p.stdout, p.stderr[-500:]
        except subprocess.TimeoutExpired as e:
            out, reason = (e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")), "timeout"
        for line in out.splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("type") == "session" and not sid:
                sid = e.get("sessionId")
            if e.get("phase") == "step_end" and "usage" in e:
                us = e["usage"]
                u["input"] += us.get("inputTokens", 0); u["output"] += us.get("outputTokens", 0)
                u["cache"] += us.get("cacheReadTokens", 0); u["steps"] += 1
            if e.get("type") == "final":
                final = e.get("text", ""); reason = (e.get("reason") or {}).get("kind", reason)
        if reason == "timeout" or not sid:
            break
    u["turns"] = turn + 1
    try:
        ok = bool(task["check"](ws, final))
    except Exception:
        ok = False
    peak = is_peak(t0)
    rec = dict(task=task["id"], variant=variant, ok=ok, reason=reason, secs=round(time.time() - t0, 1),
               peak=peak, cost_cny=round(cost(u, peak), 5), cost_cny_valley=round(cost(u, False), 5),
               final=final[-200:], stderr=err if not ok else "", ts=int(t0),
               versions=_VERS.setdefault(variant, versions(env["DSH_HOME"])), **u)
    shutil.rmtree(ws, ignore_errors=True)
    return rec


def balance_cny():
    """Account balance from DeepSeek, used as a cross-check on summed step usage."""
    import urllib.request
    try:
        req = urllib.request.Request("https://api.deepseek.com/user/balance",
                                     headers={"Authorization": "Bearer " + os.environ.get("DEEPSEEK_API_KEY", "")})
        d = json.load(urllib.request.urlopen(req, timeout=20))
        return float(next(b["total_balance"] for b in d["balance_infos"] if b["currency"] == "CNY"))
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", required=True)
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--tasks", default="")
    ap.add_argument("--out", default=os.path.join(HERE, "results", "run.jsonl"))
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--budget-cny", type=float, default=0, help="stop once this much has been spent")
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    done, spent = set(), 0.0
    if os.path.exists(a.out):
        for l in open(a.out):
            r = json.loads(l); done.add((r["task"], r["variant"], r["repeat"])); spent += r["cost_cny"]
    want = set(a.tasks.split(",")) if a.tasks else None
    with open(a.out + ".balance", "a") as f:
        f.write(json.dumps({"ts": int(time.time()), "event": "start", "balance_cny": balance_cny(), "spent_so_far": spent}) + "\n")
    todo = [t for t in T.TASKS if not want or t["id"] in want]
    for rep in range(a.repeats):          # repeat-major order: every variant gets each round
        for t in todo:
            for v in a.variants.split(","):
                if (t["id"], v, rep) in done:
                    continue
                if a.budget_cny and spent >= a.budget_cny:
                    print(f"budget reached: {spent:.3f} CNY"); return
                r = run_one(t, v, a.timeout); r["repeat"] = rep
                spent += r["cost_cny"]
                with open(a.out, "a") as f:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
                print(f"[{rep}] {t['id']:24} {v:18} ok={r['ok']!s:5} steps={r['steps']:2} in={r['input']:6} cache={r['cache']:7} out={r['output']:5} ¥{r['cost_cny']:.4f} total ¥{spent:.3f}", flush=True)


if __name__ == "__main__":
    try:
        main()
    finally:
        a_out = next((sys.argv[i + 1] for i, x in enumerate(sys.argv) if x == "--out"), os.path.join(HERE, "results", "run.jsonl"))
        with open(a_out + ".balance", "a") as f:
            f.write(json.dumps({"ts": int(time.time()), "event": "end", "balance_cny": balance_cny()}) + "\n")
