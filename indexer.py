import csv
import hashlib
import os
from pathlib import Path

from generate_catalog import CATALOG

ROOT = Path(__file__).resolve().parent
os.environ["ANONYMIZED_TELEMETRY"] = "False"
os.environ.setdefault("HF_HOME", str(ROOT / ".cache/hf"))
import chromadb
from sentence_transformers import SentenceTransformer


def products():
    with CATALOG.open(encoding="utf8") as f:
        for row in csv.DictReader(f):
            data = {k: v for k, v in row.items() if v}
            for key in ("stock", "pack", "price", "cores", "amps", "poles", "ma", "count", "diameter"):
                if key in data:
                    data[key] = int(data[key])
            if "section" in data:
                data["section"] = float(data["section"])
            yield data


class Index:
    def __init__(self):
        local = ROOT / ".cache/e5"
        self.model = SentenceTransformer(
            str(local) if (local / "model.safetensors").exists() else "intfloat/multilingual-e5-small",
            device="cpu")
        self.client = chromadb.PersistentClient(path=str(ROOT / "chroma_db"))
        digest = hashlib.sha256(CATALOG.read_bytes()).hexdigest()[:16]
        self.db = self.client.get_or_create_collection(
            "e5_v1_" + digest, embedding_function=None, metadata={"hnsw:space": "cosine"})
        rows = list(products())
        if self.db.count() != len(rows):
            docs = [f"passage: {r['name']}. {r['description']}" for r in rows]
            vectors = self.model.encode(docs, normalize_embeddings=True, show_progress_bar=False)
            self.db.upsert(ids=[r["sku"] for r in rows], documents=docs,
                           embeddings=vectors, metadatas=rows)

    def search(self, text, filters, limit=5):
        clauses = [{k: v} for k, v in filters.items()]
        where = {"$and": clauses} if len(clauses) > 1 else (clauses or [None])[0]
        vec = self.model.encode(["query: " + text], normalize_embeddings=True)
        result = self.db.query(query_embeddings=vec, where=where, n_results=limit)
        return [dict(row, similarity=round(1-d, 4)) for row, d in
                zip(result["metadatas"][0], result["distances"][0])]


if __name__ == "__main__":
    index = Index()
    print(index.db.count())
    for q in ["Холодильник двухкамерный", "Устройство для защиты сети от перегрузки", "Белая двойная розетка"]:
        print(q, index.search(q, {}, 1))
