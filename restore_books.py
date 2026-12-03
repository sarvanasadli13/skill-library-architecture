"""
Restore library skills whose catalog path no longer exists.

The catalog pointed into plugins/cache, which Claude Code prunes on plugin
updates/uninstalls. The same skills still live in the marketplace clones
(plugins/marketplaces). This copies each missing skill's whole folder into
skill-library/books/<marketplace>/..., a location only the library owns.

Run:  python restore_books.py          (dry run: report only)
      python restore_books.py --apply  (copy)
"""
import json, os, re, shutil, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import library_core as core

ROOT = core.ROOT
LIB = core.LIB
BOOKS = os.path.join(LIB, "books")
MARKETS = os.path.join(ROOT, "plugins", "marketplaces")
LOCALE_SKIP = re.compile(r"[\\/]docs[\\/][a-z]{2}-[A-Z]{2}[\\/]")


def skill_name(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            head = f.read(4000)
    except OSError:
        return None
    m = re.match(r"^\s*---\s*\n(.*?)\n---", head, re.DOTALL)
    block = m.group(1) if m else head
    nm = re.search(r"^name:\s*(.+)$", block, re.MULTILINE)
    if nm:
        return nm.group(1).strip().strip("\"'")
    return os.path.basename(os.path.dirname(path))


def market_skills():
    """name (lower) -> list of SKILL.md paths in the marketplace clones."""
    found = {}
    for dirpath, dirs, files in os.walk(MARKETS):
        dirs[:] = [d for d in dirs if d != ".git"]
        if "SKILL.md" in files:
            p = os.path.join(dirpath, "SKILL.md")
            if LOCALE_SKIP.search(p):
                continue
            n = skill_name(p)
            if n:
                found.setdefault(n.lower().strip(), []).append(p)
    return found


def main():
    apply = "--apply" in sys.argv
    path = os.path.join(LIB, "catalog.json")
    if not os.path.exists(path):
        print("No catalog yet (first run): nothing to restore.")
        return
    with open(path, encoding="utf-8") as f:
        catalog = json.load(f)
    missing = [e for e in catalog if not os.path.exists(os.path.join(ROOT, e["path"]))]
    found = market_skills()
    restored, unresolved = 0, []
    for e in missing:
        hits = found.get(e["name"].lower().strip(), [])
        # Prefer the clone of the marketplace the cache path came from.
        market = e["path"].replace("\\", "/").split("/")[2] if e["path"].startswith("plugins") else ""
        hits.sort(key=lambda p: market not in p)
        if not hits:
            unresolved.append(e)
            continue
        src_dir = os.path.dirname(hits[0])
        dest = os.path.join(BOOKS, os.path.relpath(src_dir, MARKETS))
        if apply and not os.path.exists(dest):
            shutil.copytree(src_dir, dest, ignore=shutil.ignore_patterns(".git"))
        restored += 1
    print(f"catalog {len(catalog)} | missing {len(missing)} | restorable {restored} | unresolved {len(unresolved)}")
    for e in unresolved:
        print("  UNRESOLVED:", e["name"], "|", e["path"])
    if not apply:
        print("dry run — nothing copied")


if __name__ == "__main__":
    main()
