"""
Logbook of the skill library (local file usage.jsonl, nothing leaves this PC).
  python skill_log.py report "<skill>" worked|failed|unused "short note"
  python skill_log.py stats
unused = it was offered but was the wrong one for the job.
"""
import json, os, sys, time
from collections import Counter

LIB = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(LIB, "usage.jsonl")
RESULTS = ("worked", "failed", "unused")


def add(row):
    """Logging must never break a search."""
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": time.strftime("%Y-%m-%d %H:%M:%S"), **row}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def rows():
    try:
        with open(LOG, encoding="utf-8") as f:
            for line in f:
                try:
                    yield json.loads(line)
                except ValueError:
                    pass
    except OSError:
        return


def outcomes():
    out = {}
    for r in rows():
        if r.get("type") == "report":
            out.setdefault(r["skill"], Counter())[r["result"]] += 1
    return out


def report(skill, result, note=""):
    with open(os.path.join(LIB, "catalog.json"), encoding="utf-8") as f:
        names = {e["name"] for e in json.load(f)}
    if result not in RESULTS:
        raise SystemExit(f"Result must be one of {RESULTS}.")
    if skill not in names:
        raise SystemExit(f"No skill called {skill!r} in the catalog. Nothing logged.")
    add({"type": "report", "skill": skill, "result": result, "note": note})
    print(f"Logged: {skill} {result}")


def stats():
    all_rows = list(rows())
    searches = [r for r in all_rows if r.get("type") == "search"]
    print(f"Searches: {len(searches)}   verdicts: {dict(Counter(r['verdict'] for r in searches))}")
    print("\nGaps (searches where nothing fitted):")
    for q, n in Counter(r["query"] for r in searches if r["verdict"] == "nothing fits").most_common(15):
        print(f"  {n}x {q}")
    print("\nResults per skill (worked / failed / unused):")
    for s, c in sorted(outcomes().items(), key=lambda kv: -sum(kv[1].values())):
        print(f"  {s}: " + " / ".join(str(c[r]) for r in RESULTS))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) >= 4 and sys.argv[1] == "report":
        report(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "")
    elif sys.argv[1:] == ["stats"]:
        stats()
    else:
        print(__doc__)
