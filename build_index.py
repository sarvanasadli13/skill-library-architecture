"""
Build the search index over catalog.json: word index (BM25) + meaning vectors.
Only new or changed skills are re-read by the model; the rest come from vectors.npz.
Run after build_catalog.py:  python build_index.py
"""
import os, sys, json, hashlib, pickle
import numpy as np
import library_core as core
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def texts_for(entry):
    _, body = core.parse(core.read_text(os.path.join(core.ROOT, entry["path"])))
    name, desc = core.spaced(entry["name"]), entry["desc"]
    return f"{name}: {desc}", f"{name}\n{desc[:200]}\n{body[:1200]}", body


def key(text):
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()


def main():
    with open(os.path.join(core.LIB, "catalog.json"), encoding="utf-8") as f:
        entries = json.load(f)
    short, long_, bodies = zip(*[texts_for(e) for e in entries])

    vec_path = os.path.join(core.LIB, "vectors.npz")
    cache = {}
    if os.path.exists(vec_path):
        with np.load(vec_path) as z:
            cache = dict(zip(z["keys"].tolist(), z["vecs"]))
    todo = sorted({t for t in short + long_ if key(t) not in cache}, key=len)
    if todo:
        model = core.embedder()
        if model is None:
            raise SystemExit("STOP: the local model in models/ did not load. Nothing was changed.")
        print(f"Reading {len(todo)} new or changed texts ...", flush=True)
        for i in range(0, len(todo), 16):
            part = todo[i:i + 16]
            for t, v in zip(part, model.embed(part, batch_size=16)):
                cache[key(t)] = np.asarray(v, dtype=np.float32)
    used = sorted({key(t) for t in short + long_})

    index = {
        "entries": entries,
        "bm25": core.postings([core.words(core.spaced(e["name"])) * 3 + core.words(e["desc"]) * 2
                               + core.words(b[:6000]) for e, b in zip(entries, bodies)]),
        "short": np.array([cache[key(t)] for t in short], dtype=np.float32),
        "long": np.array([cache[key(t)] for t in long_], dtype=np.float32),
    }
    for path, write in (("vectors.npz", lambda f: np.savez(f, keys=np.array(used), vecs=np.array([cache[k] for k in used], dtype=np.float32))),
                        ("index.pkl", lambda f: pickle.dump(index, f))):
        tmp = os.path.join(core.LIB, path + ".tmp")
        with open(tmp, "wb") as f:
            write(f)
        os.replace(tmp, os.path.join(core.LIB, path))
    print(f"Indexed {len(entries)} entries ({len(todo)} re-read, rest reused).")


if __name__ == "__main__":
    main()
