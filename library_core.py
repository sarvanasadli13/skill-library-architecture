"""
Shared parts of the skill library: reading skill files, word search, meaning search.
Used by build_catalog.py, build_index.py, search_skills.py and check_library.py.
Everything runs offline. Only setup_model.py downloads (the meaning model, once).
"""
import os, re
from collections import Counter

LIB = os.path.dirname(os.path.abspath(__file__))
# The Claude Code folder. Default: the parent of this folder (~/.claude/skill-library -> ~/.claude).
ROOT = os.environ.get("SKILL_LIBRARY_ROOT") or os.path.dirname(LIB)
MODELS = os.path.join(LIB, "models")
EMBED_MODEL = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

BLOCK = re.compile(r"[|>][0-9+-]*")
KEY = re.compile(r"^(name|description):[ \t]*(.*)$")
FRONT = re.compile(r"^﻿?\s*---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", re.S)
# Files that support a skill but are not a skill themselves.
REFERENCE = re.compile(
    r"[\\/](references|assets|examples?|prompts|templates)[\\/]"
    r"|(README|CHANGELOG|CREATION-LOG)\.md$|test-(pressure|academic)", re.I)


def read_text(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def parse(text):
    """Return (fields, body). Handles one-line, wrapped and YAML block (| or >) descriptions."""
    fields, body = {}, text
    m = FRONT.match(text)
    if m:
        body = text[m.end():]
        lines, i = m.group(1).splitlines(), 0
        while i < len(lines):
            k = KEY.match(lines[i])
            if k:
                value = k.group(2).strip()
                parts = [] if not value or BLOCK.fullmatch(value) else [value]
                while i + 1 < len(lines) and (not lines[i + 1].strip() or lines[i + 1][:1] in " \t"):
                    i += 1
                    if lines[i].strip():
                        parts.append(lines[i].strip())
                fields.setdefault(k.group(1), " ".join(parts).strip().strip("\"'"))
            i += 1
    return fields, body


def is_reference(path):
    return bool(REFERENCE.search(path))


def spaced(name):
    return re.sub(r"[-_:]", " ", name)


STOP = set("a an the my me i you your to for of in on with and or is are it this that how do does can "
           "want need help please make get set up use using when what which some more so at be run from as "
           "by into not if will each every all any out new one".split())


def stem(w):
    for s in ("ization", "ations", "ation", "ings", "ing", "ers", "er", "ies", "ed", "es", "s"):
        if w.endswith(s) and len(w) - len(s) >= 4:
            return w[:-len(s)]
    return w


def words(text):
    return [stem(w) for w in re.findall(r"[a-z0-9+#]+", text.lower()) if w not in STOP and len(w) > 1]


def postings(token_lists):
    """Word index for BM25: {word: [(doc, count), ...]} plus document lengths."""
    post, lengths = {}, []
    for i, toks in enumerate(token_lists):
        lengths.append(len(toks))
        for w, n in Counter(toks).items():
            post.setdefault(w, []).append((i, n))
    return {"post": post, "len": lengths}


def bm25(index, query, k1=1.2, b=0.75):
    import numpy as np
    lengths = np.asarray(index["len"], dtype=float)
    n, avg, out = len(lengths), lengths.mean(), np.zeros(len(lengths))
    for w in set(words(query)):
        hits = index["post"].get(w)
        if hits:
            idf = np.log(1 + (n - len(hits) + 0.5) / (len(hits) + 0.5))
            for i, tf in hits:
                out[i] += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * lengths[i] / avg))
    return out


def embedder():
    """The local meaning model, or None when it cannot be loaded (search then uses words only)."""
    if not os.path.isdir(MODELS):   # fastembed would create an empty folder here
        return None
    try:
        from loguru import logger
        logger.disable("fastembed")
    except ImportError:
        pass
    try:
        from fastembed import TextEmbedding
        return TextEmbedding(EMBED_MODEL, cache_dir=MODELS, local_files_only=True)
    except Exception:
        return None


def ranks(scores):
    import numpy as np
    ordered = np.sort(scores)
    return len(scores) - np.searchsorted(ordered, scores, side="right") + 1   # equal scores share a rank
