"""Quality test of the search: python tests/bench.py   (odd questions were held out when the settings were chosen)"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from bench_queries import Q, NONE
import search_skills as s
lib = s.Library()
for label, part in (("tuning", 0), ("held-out", 1)):
    qs, r1, r3, r8, refused = Q[part::2], 0, 0, 0, 0
    for q, rx in qs:
        hits, best = lib.search(q)
        pos = next((i for i, (e, _) in enumerate(hits) if re.search(rx, e["name"], re.I)), 99)
        r1 += pos < 1; r3 += pos < 3; r8 += pos < 8; refused += best is not None and best < s.NOTHING
    n = len(qs)
    print(f"{label:9} top1 {r1/n:.0%}  top3 {r3/n:.0%}  top8 {r8/n:.0%}  wrongly 'nothing fits' {refused}/{n}")
print("no-fit questions wrongly accepted:", sum(lib.search(q)[1] >= s.NOTHING for q in NONE), "of", len(NONE))
