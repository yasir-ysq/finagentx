"""Show FAISS index summary: vector count, filenames, and chunk previews."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from langchain_community.vectorstores import FAISS
from src.embeddings import INDEX_PATH, get_embeddings


def main():
    if not INDEX_PATH.exists():
        print("No FAISS index found at", INDEX_PATH)
        sys.exit(0)

    emb = get_embeddings()
    vs = FAISS.load_local(str(INDEX_PATH), emb, allow_dangerous_deserialization=True)
    ds = getattr(vs.docstore, "_dict", {})

    files: dict[str, list] = {}
    for d in ds.values():
        files.setdefault(d.metadata.get("filename", "?"), []).append(d)

    print(
        f"Vectors: {vs.index.ntotal}  |  Documents: {len(files)}  |  Chunks: {len(ds)}"
    )
    print()

    for fn, chunks in sorted(files.items()):
        print(f"  {fn} ({len(chunks)} chunks)")
        for c in sorted(chunks, key=lambda x: x.metadata.get("chunk_index", 0))[:5]:
            idx = c.metadata.get("chunk_index", "?")
            preview = c.page_content[:90].replace("\n", " ")
            print(f"    [{idx}] {preview}...")
        over = len(chunks) - 5
        if over > 0:
            print(f"    ... and {over} more chunks")

    print()


if __name__ == "__main__":
    main()
