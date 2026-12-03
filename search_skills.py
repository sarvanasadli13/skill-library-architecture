"""
Search the skill library by meaning and words (offline).
Usage:  python search_skills.py "describe the task" [how_many] [--shelf NAME] [--no-log]
Says NOTHING FITS when no skill is close to the task; then proceed manually.
After using a skill:  python skill_log.py report "<skill>" worked|failed|unused "short note"
"""
import argparse, json, os, pickle, sys
import numpy as np
import library_core as core
import skill_log
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

NOTHING, WEAK = 0.59, 0.66   # meaning score; chosen on the tuning questions in tests/bench_queries.py


class Library:
    def __init__(self):
        with open(os.path.join(core.LIB, "index.pkl"), "rb") as f:
            self.idx = pickle.load(f)
        self.model = core.embedder()

    def search(self, query, n=8, shelf=None):
        """Return (hits, best meaning score or None). Each hit = (entry, meaning score)."""
        e, word = self.idx["entries"], core.bm25(self.idx["bm25"], query)
        score, near = 0.5 / (20 + core.ranks(word)), None
        if self.model is not None:
            v = np.asarray(next(iter(self.model.embed([core.QUERY_PREFIX + query]))))
            near = self.idx["short"] @ v
            score = score + 1 / (20 + core.ranks(near)) + 1 / (20 + core.ranks(self.idx["long"] @ v))
        order = [i for i in score.argsort()[::-1] if (not shelf or e[i]["shelf"] == shelf)
                 and (near is not None or word[i] > 0)][:n]
        return [(e[i], None if near is None else float(near[i])) for i in order], \
               (None if near is None else float(near.max()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("n", nargs="?", type=int, default=8)
    ap.add_argument("--shelf")
    ap.add_argument("--no-log", action="store_true")
    a = ap.parse_args()
    hits, best = Library().search(a.query, a.n, a.shelf)
    verdict = "words only" if best is None else "nothing fits" if best < NOTHING else "weak" if best < WEAK else "ok"
    print(f"Query: {a.query!r}")
    if verdict == "words only":
        print("** Meaning model not available: matched by words only. Judge with extra care. **")
    elif verdict == "nothing fits":
        print(f'** NOTHING FITS (best {best:.2f}). Say "No skill in the library covers this — proceeding manually" '
              "unless one below is clearly right. **")
    elif verdict == "weak":
        print(f"** WEAK MATCH (best {best:.2f}). Read the skill before trusting it. **")
    print("(judge relevance yourself; the order is a hint)\n")
    record = skill_log.outcomes()
    for rank, (e, s) in enumerate(hits, 1):
        tag = " · reference page" if e.get("kind") == "reference" else ""
        past = record.get(e["name"])
        tag += f" · helped {past['worked']} of {sum(past.values())}" if past else ""
        d = e["desc"][:160] + ("…" if len(e["desc"]) > 160 else "")
        print(f"{rank}. {e['name']}  ·  shelf={e['shelf']}" + (f"  ·  {s:.2f}" if s is not None else "") + tag)
        print(f"     {d}\n     {e['path']}")
    if not a.no_log:
        skill_log.add({"type": "search", "query": a.query, "verdict": verdict,
                       "best": best, "top": [e["name"] for e, _ in hits[:3]]})


if __name__ == "__main__":
    main()
