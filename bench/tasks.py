"""dsh-costbench task suite: 24 deterministic tasks with automatic checks.

Each task builds its own workspace (seeded, reproducible), gives dsh one prompt,
and is graded by a check on the final answer text and/or the workspace files.
"""
import json, os, random, re, sqlite3, subprocess, textwrap

ANS = "End your reply with a line exactly like: ANSWER: <value>"


def answer(final):
    """The value after the last 'ANSWER:', tolerant of decoration models add:
    backticks/bold, a trailing note in parentheses, or a unit such as 'EUR' or 'ms'."""
    m = re.findall(r"ANSWER:\s*(.+)", final or "")
    if not m:
        return None
    a = m[-1].strip().strip("`*. ")
    a = re.split(r"\s+\(", a)[0]                       # "/orders (374 ms average)" -> "/orders"
    a = re.sub(r"\s*(EUR|€|ms|milliseconds)$", "", a)   # "4.95 EUR" -> "4.95"
    return a.strip().strip("`*. ")


def w(ws, rel, text):
    p = os.path.join(ws, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(text)


def run_py(ws, script):
    r = subprocess.run(["python3", script], cwd=ws, capture_output=True, text=True, timeout=120)
    return r.returncode == 0


TASKS = []


def task(fn):
    TASKS.append(fn())
    return fn


# ---------- A. read & answer ----------

@task
def log_errors():
    rnd = random.Random(1)
    lines, exp_e, exp_t = [], 0, 0
    for i in range(3000):
        lvl = rnd.choices(["INFO", "WARN", "ERROR"], [90, 8, 2])[0]
        msg = "payment timeout" if lvl == "ERROR" and i % 3 == 0 else "ok"
        exp_e += lvl == "ERROR"; exp_t += msg == "payment timeout"
        lines.append(f"2026-11-30T10:{i%60:02d}:{i%59:02d} {lvl} service=api req={i} latency_ms={rnd.randint(5,900)} msg={msg}")
    return dict(id="log_errors",
                setup=lambda ws: w(ws, "app.log", "\n".join(lines)),
                prompt=f"How many lines in app.log have level ERROR, and how many of those say 'payment timeout'? {ANS} (format: errors=<n> timeouts=<m>)",
                check=lambda ws, f: (answer(f) or "").replace(" ", "") == f"errors={exp_e}timeouts={exp_t}")


@task
def log_max_latency():
    rnd = random.Random(2)
    rows, best = [], (0, "")
    for i in range(4000):
        svc = rnd.choice(["api", "auth", "billing", "search"])
        lat = rnd.randint(5, 2000)
        rows.append(f"ts={i} service={svc} latency_ms={lat}")
        if svc == "billing" and lat > best[0]: best = (lat, str(i))
    return dict(id="log_max_latency",
                setup=lambda ws: w(ws, "access.log", "\n".join(rows)),
                prompt=f"In access.log, what is the highest latency_ms for service=billing? {ANS}",
                check=lambda ws, f: answer(f) == str(best[0]))


@task
def csv_top_country():
    rnd = random.Random(3)
    tot, lines = {}, ["order_id,country,amount_eur"]
    for i in range(2500):
        c = rnd.choice(["ES", "MX", "CO", "AR", "CL", "PE"])
        a = round(rnd.uniform(5, 300), 2)
        tot[c] = tot.get(c, 0) + a
        lines.append(f"{i},{c},{a}")
    top = max(tot, key=tot.get)
    return dict(id="csv_top_country",
                setup=lambda ws: w(ws, "sales.csv", "\n".join(lines)),
                prompt=f"Which country code in sales.csv has the largest total amount_eur? {ANS}",
                check=lambda ws, f: answer(f) == top)


@task
def csv_count_filter():
    rnd = random.Random(4)
    n, lines = 0, ["id,status,refund_eur"]
    for i in range(3000):
        s = rnd.choice(["paid", "refunded", "cancelled"])
        r = round(rnd.uniform(0, 80), 2) if s == "refunded" else 0
        n += s == "refunded" and r > 50
        lines.append(f"{i},{s},{r}")
    return dict(id="csv_count_filter",
                setup=lambda ws: w(ws, "orders.csv", "\n".join(lines)),
                prompt=f"How many rows in orders.csv have status refunded and refund_eur greater than 50? {ANS}",
                check=lambda ws, f: answer(f) == str(n))


@task
def config_port():
    rnd = random.Random(5)
    target = rnd.randrange(40)
    def setup(ws):
        rnd = random.Random(55)
        for i in range(40):
            port = 8443 if i == target else rnd.choice([80, 8080, 3000, 5432, 9000])
            w(ws, f"services/svc{i:02d}/config.json", json.dumps({"name": f"svc{i:02d}", "server": {"port": port, "tls": port == 8443}}, indent=2))
    return dict(id="config_port", setup=setup,
                prompt=f"Under services/, which service's config.json sets server.port to 8443? {ANS} (the service name)",
                check=lambda ws, f: answer(f) == f"svc{target:02d}")


@task
def count_callers():
    rnd = random.Random(6)
    callers = set(rnd.sample(range(40), 13))
    def setup(ws):
        for i in range(40):
            body = [f"def handler_{i}(order):"]
            body.append("    return charge_card(order)" if i in callers else "    return log_only(order)")
            if i % 7 == 0: body.append("# charge_card is documented in billing.md")
            w(ws, f"app/mod{i:02d}.py", "\n".join(body) + "\n")
    return dict(id="count_callers", setup=setup,
                prompt=f"How many .py files under app/ actually call charge_card( in code (ignore comments)? {ANS}",
                check=lambda ws, f: answer(f) == str(len(callers)))


@task
def big_file_needle():
    rnd = random.Random(7)
    words = "alpha beta gamma delta epsilon zeta eta theta iota kappa".split()
    code = "".join(rnd.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(10))
    lines = [" ".join(rnd.choice(words) for _ in range(12)) for _ in range(4000)]
    lines[2711] = f"note: the release code is {code} (do not share)"
    return dict(id="big_file_needle",
                setup=lambda ws: w(ws, "notes.txt", "\n".join(lines)),
                prompt=f"notes.txt contains one release code. What is it? {ANS}",
                check=lambda ws, f: answer(f) == code)


@task
def docs_default():
    rnd = random.Random(8)
    secs = []
    for i in range(120):
        secs.append(f"## Option opt_{i}\n\n" + " ".join(rnd.choice(["The", "value", "controls", "retry", "cache", "limits", "for", "requests."]) for _ in range(60)) + f"\n\nDefault: {rnd.randint(1,99)}\n")
    secs[87] = "## Option request_timeout_ms\n\nHow long a request may run before it is cancelled.\n\nDefault: 7350\n"
    return dict(id="docs_default",
                setup=lambda ws: w(ws, "docs/OPTIONS.md", "\n".join(secs)),
                prompt=f"According to docs/OPTIONS.md, what is the default of request_timeout_ms? {ANS}",
                check=lambda ws, f: answer(f) == "7350")


@task
def monorepo_deps():
    rnd = random.Random(9)
    pk = []
    for i in range(15):
        deps = {"react": "^19.0.0"}
        if rnd.random() < 0.4: deps["lodash"] = "^4.17.21"
        dev = {"lodash": "^4.17.21"} if i in (3, 11) and "lodash" not in deps else {}
        pk.append((f"pkg-{i:02d}", deps, dev))
    users = sorted(n for n, d, _ in pk if "lodash" in d)
    def setup(ws):
        for n, d, dev in pk:
            w(ws, f"packages/{n}/package.json", json.dumps({"name": n, "dependencies": d, "devDependencies": dev}, indent=2))
    return dict(id="monorepo_deps", setup=setup,
                prompt=f"Which packages under packages/ list lodash in dependencies (not devDependencies)? {ANS} (comma-separated names, sorted)",
                check=lambda ws, f: (answer(f) or "").replace(" ", "") == ",".join(users))


@task
def sqlite_query():
    rnd = random.Random(10)
    def setup(ws):
        rnd = random.Random(10)
        con = sqlite3.connect(os.path.join(ws, "shop.db"))
        con.execute("create table orders(id int, customer text, total real, created text)")
        for i in range(2000):
            con.execute("insert into orders values(?,?,?,?)", (i, f"c{rnd.randint(1,300)}", round(rnd.uniform(5, 500), 2), f"2026-{rnd.randint(9,11):02d}-{rnd.randint(1,28):02d}"))
        con.commit(); con.close()
    def check(ws, f):
        con = sqlite3.connect(os.path.join(ws, "shop.db"))
        n = con.execute("select count(distinct customer) from orders where created like '2026-10-%' and total > 400").fetchone()[0]
        return answer(f) == str(n)
    return dict(id="sqlite_query", setup=setup,
                prompt=f"Using shop.db (SQLite), how many distinct customers placed an order in October 2026 with total above 400? {ANS}",
                check=check)


@task
def unique_emails():
    rnd = random.Random(11)
    emails = [f"user{rnd.randint(1,400)}@{rnd.choice(['mail.es','correo.mx','shop.co'])}" for _ in range(1500)]
    text = "\n".join(f"[{i}] contact: {e.upper() if i % 5 == 0 else e} ok" for i, e in enumerate(emails))
    n = len({e.lower() for e in emails})
    return dict(id="unique_emails",
                setup=lambda ws: w(ws, "contacts.log", text),
                prompt=f"How many unique email addresses (case-insensitive) appear in contacts.log? {ANS}",
                check=lambda ws, f: answer(f) == str(n))


@task
def git_blame():
    def setup(ws):
        g = lambda *a: subprocess.run(["git", *a], cwd=ws, capture_output=True, check=True)
        g("init", "-q"); g("config", "user.email", "t@t"); g("config", "user.name", "t")
        for i in range(12):
            w(ws, "pricing.py", f"VERSION = {i}\nDISCOUNT = {0.15 if i >= 7 else 0.1}\n")
            g("add", "."); g("commit", "-q", "-m", f"change {i}: " + ("raise discount" if i == 7 else "tweak"))
    def check(ws, f):
        a = answer(f) or ""
        r = subprocess.run(["git", "log", "--format=%h %s"], cwd=ws, capture_output=True, text=True).stdout
        line = [l for l in r.splitlines() if "change 7:" in l][0]
        return a.startswith(line.split()[0][:7]) or "change 7" in a
    return dict(id="git_blame", setup=setup,
                prompt=f"In this git repo, which commit first set DISCOUNT to 0.15 in pricing.py? {ANS} (the short hash)",
                check=check)


# ---------- B. edit code, graded by tests ----------

def code_task(id_, files, prompt, test):
    def setup(ws):
        for k, v in files.items(): w(ws, k, textwrap.dedent(v))
    return dict(id=id_, setup=setup, prompt=prompt + " Run the tests to confirm.",
                check=lambda ws, f: (w(ws, "_hidden_test.py", textwrap.dedent(test)) or True) and run_py(ws, "_hidden_test.py"))


@task
def fix_off_by_one():
    return code_task("fix_off_by_one",
        {"paging.py": """
            def page(items, n, size):
                \"\"\"Return page n (1-based) of items.\"\"\"
                start = n * size
                return items[start:start + size]
            """,
         "test_paging.py": """
            from paging import page
            assert page(list(range(10)), 1, 3) == [0, 1, 2]
            print("ok")
            """},
        "test_paging.py fails. Fix the bug in paging.py.",
        """
            from paging import page
            assert page(list(range(10)), 1, 3) == [0, 1, 2]
            assert page(list(range(10)), 4, 3) == [9]
            assert page([], 1, 5) == []
        """)


@task
def implement_slugify():
    return code_task("implement_slugify",
        {"text.py": "def slugify(s):\n    raise NotImplementedError\n",
         "SPEC.md": "slugify: lowercase; strip accents (á->a, ñ->n); any run of non-alphanumeric chars becomes one '-'; no leading/trailing '-'.\n"},
        "Implement slugify in text.py following SPEC.md.",
        """
            from text import slugify
            assert slugify("Hola, Mundo!") == "hola-mundo"
            assert slugify("  Año Nuevo -- 2026 ") == "ano-nuevo-2026"
            assert slugify("Canción_Ñandú") == "cancion-nandu"
        """)


@task
def rename_symbol():
    files = {f"lib/m{i}.py": f"from lib.core import calc_total\n\ndef f{i}(x):\n    return calc_total(x) + {i}\n" for i in range(10)}
    files["lib/__init__.py"] = ""
    files["lib/core.py"] = "def calc_total(x):\n    return sum(x)\n"
    return code_task("rename_symbol", files,
        "Rename the function calc_total to compute_total everywhere under lib/ (definition and all uses).",
        """
            import pathlib, importlib
            assert not any("calc_total" in p.read_text() for p in pathlib.Path("lib").rglob("*.py"))
            for i in range(10):
                m = importlib.import_module(f"lib.m{i}")
                assert getattr(m, f"f{i}")([1, 2]) == 3 + i
        """)


@task
def bug_in_large_file():
    rnd = random.Random(12)
    funcs = [f"def helper_{i}(x):\n    return x * {rnd.randint(2,9)} + {rnd.randint(0,9)}\n" for i in range(600)]
    funcs[421] = "def is_leap(y):\n    return y % 4 == 0\n"
    return code_task("bug_in_large_file", {"utils.py": "\n".join(funcs)},
        "utils.py has a function is_leap that gets century years wrong (e.g. 1900, 2000). Fix it.",
        """
            from utils import is_leap
            assert is_leap(2000) and not is_leap(1900) and is_leap(2024) and not is_leap(2023)
        """)


@task
def add_cli_flag():
    return code_task("add_cli_flag",
        {"top.py": """
            import argparse, collections
            p = argparse.ArgumentParser()
            p.add_argument("file")
            a = p.parse_args()
            c = collections.Counter(open(a.file).read().split())
            for word, n in c.most_common():
                print(word, n)
            """},
        "Add a --limit N option to top.py that prints only the N most common words (default: all).",
        """
            import subprocess
            open("_w.txt", "w").write("a a a b b c")
            out = subprocess.run(["python3", "top.py", "_w.txt", "--limit", "2"], capture_output=True, text=True).stdout.split("\\n")
            assert [l for l in out if l] == ["a 3", "b 2"]
            out = subprocess.run(["python3", "top.py", "_w.txt"], capture_output=True, text=True).stdout.split("\\n")
            assert len([l for l in out if l]) == 3
        """)


@task
def write_summary_json():
    rnd = random.Random(13)
    lv = [rnd.choice(["INFO", "WARN", "ERROR", "DEBUG"]) for _ in range(2000)]
    exp = {k: lv.count(k) for k in sorted(set(lv))}
    return dict(id="write_summary_json",
                setup=lambda ws: w(ws, "server.log", "\n".join(f"{i} {l} event" for i, l in enumerate(lv))),
                prompt="Write summary.json: an object mapping each log level in server.log (second field) to its line count.",
                check=lambda ws, f: os.path.exists(os.path.join(ws, "summary.json")) and json.load(open(os.path.join(ws, "summary.json"))) == exp)


@task
def fix_return_type():
    return code_task("fix_return_type",
        {"stats.py": """
            def average(xs):
                \"\"\"Mean of xs as float; 0.0 for an empty list.\"\"\"
                return sum(xs) // len(xs)
            """},
        "average() in stats.py returns wrong results and crashes on an empty list. Fix it per its docstring.",
        """
            from stats import average
            assert average([1, 2]) == 1.5 and average([]) == 0.0 and isinstance(average([2]), float)
        """)


@task
def yaml_to_json():
    return dict(id="yaml_to_json",
                setup=lambda ws: w(ws, "app.ini", "[server]\nhost = 0.0.0.0\nport = 8080\n\n[db]\nname = shop\npool = 5\n"),
                prompt="Convert app.ini into app.json: {section: {key: value}}, with numeric values as integers.",
                check=lambda ws, f: os.path.exists(os.path.join(ws, "app.json")) and json.load(open(os.path.join(ws, "app.json"))) == {"server": {"host": "0.0.0.0", "port": 8080}, "db": {"name": "shop", "pool": 5}})


@task
def todo_files():
    return dict(id="todo_files",
                setup=lambda ws: w(ws, "TODO.md", "# Tasks\n- [ ] create reports/q3.md\n- [x] create reports/q2.md\n- [ ] create reports/q4.md\n- [ ] create data/.keep\n"),
                prompt="Create every file listed as an unchecked item in TODO.md (empty files are fine). Do not create checked items.",
                check=lambda ws, f: all(os.path.exists(os.path.join(ws, p)) for p in ["reports/q3.md", "reports/q4.md", "data/.keep"]) and not os.path.exists(os.path.join(ws, "reports/q2.md")))


@task
def dedupe_function():
    return code_task("dedupe_function",
        {"fees.py": """
            def fee_es(amount):
                if amount <= 0:
                    return 0
                return round(amount * 0.21 + 0.30, 2)

            def fee_mx(amount):
                if amount <= 0:
                    return 0
                return round(amount * 0.16 + 0.30, 2)
            """},
        "Refactor fees.py so the shared logic lives in one function fee(amount, rate); keep fee_es and fee_mx working as before.",
        """
            import fees
            assert fees.fee_es(10) == 2.4 and fees.fee_mx(10) == 1.9 and fees.fee_es(0) == 0
            assert fees.fee(10, 0.21) == 2.4
        """)


# ---------- C. longer context ----------

@task
def which_function_changed():
    rnd = random.Random(14)
    base = {f"f{i}": f"def f{i}(x):\n    return x + {rnd.randint(1,9)}\n" for i in range(80)}
    def setup(ws):
        for v in range(1, 6):
            cur = dict(base)
            if v >= 3: cur["f57"] = "def f57(x):\n    return x * 2\n"
            if v >= 5: cur["f12"] = "def f12(x):\n    return 0\n"
            w(ws, f"versions/v{v}.py", "\n".join(cur.values()))
    return dict(id="which_function_changed", setup=setup,
                prompt=f"versions/ holds 5 versions of one module. Which function changed between v2.py and v3.py? {ANS} (the function name)",
                check=lambda ws, f: answer(f) == "f57")


@task
def slowest_endpoint():
    rnd = random.Random(15)
    eps = ["/cart", "/checkout", "/search", "/product", "/login", "/orders"]
    sums = {e: [] for e in eps}
    lines = []
    for i in range(6000):
        e = rnd.choice(eps)
        base = 300 if e == "/orders" else 200 if e == "/checkout" else 100
        t = rnd.randint(base // 2, base * 2)
        sums[e].append(t)
        lines.append(f'10.0.0.{i%250} - - "GET {e} HTTP/1.1" 200 {t}ms')
    top = max(eps, key=lambda e: sum(sums[e]) / len(sums[e]))
    return dict(id="slowest_endpoint",
                setup=lambda ws: w(ws, "nginx.log", "\n".join(lines)),
                prompt=f"In nginx.log, which endpoint has the highest average response time? {ANS}",
                check=lambda ws, f: answer(f) == top)


# ---------- D. multi-turn sessions (compression plugins act at turn ends) ----------
# Each task is one dsh session of several turns. The last turn asks about something
# seen early on, so a plugin that saves tokens by forgetting is caught.

def _service_repo(ws, seed):
    rnd = random.Random(seed)
    for i in range(25):
        lines = [f"# module {i}: order pipeline stage", "import math", ""]
        for j in range(40):
            lines.append(f"def step_{i}_{j}(order):\n    \"\"\"Stage {i}.{j}: {' '.join(rnd.choice(['validate','enrich','price','route','audit','store']) for _ in range(8))}.\"\"\"\n    return order")
        w(ws, f"pipeline/stage_{i:02d}.py", "\n".join(lines) + "\n")


@task
def session_refactor_recall():
    def setup(ws):
        _service_repo(ws, 21)
        w(ws, "pipeline/limits.py", "MAX_ITEMS = 37\nMAX_WEIGHT_KG = 23.5\n\ndef check(order):\n    return len(order['items']) <= MAX_ITEMS\n")
    return dict(id="session_refactor_recall", setup=setup, turns=[
        "Read every file in pipeline/ and give me a two-sentence overview of what the package does.",
        "List the stage files that contain more than 35 functions. Just the count is fine.",
        "Add a module-level constant STAGE_COUNT = 25 to pipeline/__init__.py (create the file).",
        "In pipeline/limits.py, make check() also reject orders whose 'weight_kg' exceeds MAX_WEIGHT_KG.",
        f"Without opening limits.py again: what value did MAX_ITEMS have when you first read it? {ANS}",
    ], check=lambda ws, f: answer(f) == "37" and "weight_kg" in open(os.path.join(ws, "pipeline/limits.py")).read()
        and "STAGE_COUNT = 25" in open(os.path.join(ws, "pipeline/__init__.py")).read())


@task
def session_log_investigation():
    rnd = random.Random(22)
    lines, first_err = [], None
    for i in range(6000):
        lvl = rnd.choices(["INFO", "WARN", "ERROR"], [92, 6, 2])[0]
        code = rnd.choice(["E101", "E202", "E303"]) if lvl == "ERROR" else "-"
        if lvl == "ERROR" and first_err is None: first_err = (i, code)
        lines.append(f"t={i} {lvl} code={code} user=u{rnd.randint(1,500)} path=/api/v1/{rnd.choice(['cart','pay','ship'])}")
    return dict(id="session_log_investigation", setup=lambda ws: w(ws, "logs/app.log", "\n".join(lines)), turns=[
        "Look through logs/app.log and tell me which error code is most common.",
        "Which API path has the most WARN lines?",
        "Write errors.csv with columns t,code,path for every ERROR line.",
        "How many distinct users hit an ERROR?",
        f"From your very first look at the log: which error code appeared on the first ERROR line (lowest t)? {ANS}",
    ], check=lambda ws, f: answer(f) == first_err[1] and os.path.exists(os.path.join(ws, "errors.csv")))


@task
def session_feature_build():
    def setup(ws):
        w(ws, "cart.py", "class Cart:\n    def __init__(self):\n        self.items = []\n\n    def add(self, sku, price, qty=1):\n        self.items.append((sku, price, qty))\n")
        w(ws, "PRICING.md", "VAT is 21%. Orders over 100 EUR before VAT get free shipping; otherwise shipping is 4.95 EUR (no VAT on shipping).\nDiscount code SPRING10 takes 10% off before VAT.\n")
    test = """
        from cart import Cart
        c = Cart(); c.add("a", 50, 1)
        assert abs(c.total() - (50*1.21 + 4.95)) < 1e-6
        c = Cart(); c.add("a", 60, 2)
        assert abs(c.total() - 120*1.21) < 1e-6
        c = Cart(); c.add("a", 60, 2); c.apply_code("SPRING10")
        assert abs(c.total() - 108*1.21) < 1e-6
        c = Cart(); c.add("a", 100, 1); c.apply_code("SPRING10")
        assert abs(c.total() - (90*1.21 + 4.95)) < 1e-6
    """
    def check(ws, f):
        w(ws, "_hidden_test.py", textwrap.dedent(test))
        return run_py(ws, "_hidden_test.py") and answer(f) == "4.95"
    return dict(id="session_feature_build", setup=setup, turns=[
        "Read cart.py and PRICING.md. Add a subtotal() method to Cart (sum of price*qty).",
        "Add total(): subtotal plus 21% VAT, plus shipping per PRICING.md.",
        "Add apply_code(code) supporting SPRING10 as described in PRICING.md; the free-shipping threshold uses the discounted subtotal.",
        "Write a quick test file test_cart.py covering these rules and run it.",
        f"What is the shipping fee in EUR according to PRICING.md? {ANS}",
    ], check=check)


@task
def session_docs_qa():
    facts = {}
    def setup(ws):
        rnd = random.Random(23)
        for i in range(12):
            body = []
            for j in range(30):
                key = f"param_{i}_{j}"; val = rnd.randint(100, 999)
                facts[key] = val
                body.append(f"### {key}\n\n" + " ".join(rnd.choice(["Sets", "the", "limit", "for", "batch", "jobs", "and", "retries."]) for _ in range(40)) + f"\n\nDefault: {val}\n")
            w(ws, f"docs/chapter_{i:02d}.md", "\n".join(body))
    return dict(id="session_docs_qa", setup=setup, turns=[
        "Read docs/chapter_00.md through docs/chapter_03.md and summarise what kinds of parameters they describe.",
        "What is the default of param_2_17?",
        "Now read chapter_04 through chapter_07. Which parameter in those chapters has the highest default?",
        "Read chapter_08 through chapter_11 and tell me how many parameters have a default above 900.",
        f"Going back to the first chapters you read: what is the default of param_1_5? {ANS}",
    ], check=lambda ws, f: answer(f) == str(facts.get("param_1_5")))
