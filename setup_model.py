"""
Download the meaning model once (BAAI/bge-small-en-v1.5, about 65 MB) into models/.
Run:  python setup_model.py      Afterwards everything works offline.
"""
import library_core as core
from fastembed import TextEmbedding

TextEmbedding(core.EMBED_MODEL, cache_dir=core.MODELS)
print("Ready." if core.embedder() is not None else "The model was downloaded but does not load.")
