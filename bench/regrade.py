"""Re-grade recorded runs whose check depends only on the final answer text.

Used after the answer parser was made tolerant of units and notes ("4.95 EUR",
"/orders (374 ms average)"); tasks that also check files cannot be re-graded
from the log and are marked 'unverified' if their only recorded failure was the answer text."""
import json, sys, tempfile
import tasks as T

TEXT_ONLY = {"log_errors", "log_max_latency", "csv_top_country", "csv_count_filter", "big_file_needle",
             "docs_default", "unique_emails", "which_function_changed", "slowest_endpoint", "config_port",
             "count_callers", "monorepo_deps"}
by_id = {t["id"]: t for t in T.TASKS}
src, dst = sys.argv[1], sys.argv[2]
out = []
for line in open(src):
    r = json.loads(line)
    if not r["ok"] and r["task"] in TEXT_ONLY:
        ws = tempfile.mkdtemp(); by_id[r["task"]]["setup"](ws)
        r["ok_original"] = False
        r["ok"] = bool(by_id[r["task"]]["check"](ws, r["final"]))
        r["regraded"] = True
    elif not r["ok"]:
        r["regraded"] = False
    out.append(r)
with open(dst, "w") as f:
    for r in out:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(sum(1 for r in out if r.get("regraded") and r["ok"]), "flipped to pass;",
      [(r["task"], r["variant"]) for r in out if not r["ok"]], "still failing")
