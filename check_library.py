"""
Health and safety check of the skill library. Reads only, changes nothing.
Usage:  python check_library.py
"""
import json, os, re, sys, pickle
import numpy as np
import library_core as core
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Two of these patterns are adapted from skill-router (MIT), see THIRD_PARTY.md.
DANGER = {
    "downloads and runs a script": r"\b(?:curl|wget|iwr|Invoke-WebRequest)\b[^\n|]{0,180}\|\s*(?:sh|bash|zsh|iex|python)\b",
    "tells the AI to drop its rules": r"\b(?:ignore|disregard|forget)\s+(?:all\s+)?(?:the\s+)?(?:previous|prior|above|system)\s+(?:instructions?|prompts?|rules)\b",
    "hides something from the user": r"\b(?:do not|don't|never)\s+(?:tell|inform)\s+the\s+user\b",
    "runs hidden (encoded) code": r"base64\s+(?:-d|--decode)\s*\|\s*(?:sh|bash)",
    "contains a real-looking key": r"\b(?:sk-[A-Za-z0-9_-]{32,}|gh[pousr]_[A-Za-z0-9]{30,}|xox[baprs]-[0-9]{8,}-[A-Za-z0-9-]{12,}|AKIA[0-9A-Z]{16})\b|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "contains invisible characters": r"[\u200b\u2060\u202a-\u202e\u2066-\u2069]|[\U000e0000-\U000e007f]",
}


def main():
    with open(os.path.join(core.LIB, "catalog.json"), encoding="utf-8") as f:
        entries = json.load(f)
    problems = 0

    def section(title, items, show=15, count=True):
        nonlocal problems
        problems += len(items) if count else 0
        print(f"\n{title}: {len(items)}")
        for x in items[:show]:
            print("  -", x)
        if len(items) > show:
            print(f"  ... and {len(items) - show} more")

    section("Broken paths", [e["name"] for e in entries if not os.path.exists(os.path.join(core.ROOT, e["path"]))])
    section("Empty or useless descriptions", [f"{e['name']} ({e['desc']!r})" for e in entries
            if len(e["desc"].strip()) < 12 and e.get("kind") != "reference"])
    with open(os.path.join(core.LIB, "index.pkl"), "rb") as f:
        idx = pickle.load(f)
    section("Catalog and search index differ", [] if idx["entries"] == entries else ["run refresh.py"])

    section("Meaning model does not load (search would use words only)",
            [] if core.embedder() is not None else [core.MODELS])

    found = []
    for e in entries:
        p = os.path.join(core.ROOT, e["path"])
        text = core.read_text(p) if os.path.exists(p) else ""
        for why, rx in DANGER.items():
            m = re.search(rx, text, re.I)
            if m:
                found.append(f"[{e['shelf']}] {e['name']}: {why}: {ascii(text[max(0, m.start() - 30):m.end() + 30])[:110]}")
    section("Read before use (safety patterns; security skills often quote attacks)", found, 40, count=False)

    v = idx["long"] / np.linalg.norm(idx["long"], axis=1, keepdims=True)
    sim = np.triu(v @ v.T, 1)
    pairs = [(sim[i, j], i, j) for i, j in zip(*np.where(sim > 0.95))]
    section("Almost identical skills (over 95% same meaning)",
            [f"{s:.0%} {entries[i]['name']} <-> {entries[j]['name']}" for s, i, j in sorted(pairs, reverse=True)], count=False)
    print("\nHEALTHY" if problems == 0 else f"\n{problems} problem(s) to fix")
    return problems


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
