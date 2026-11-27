"""The resume store: every application's text in Chroma (on disk), searchable by meaning ("who has worked with
logistics data?"). Contact details are removed BEFORE anything is embedded or stored (HR-08)."""
import re

import chromadb

from . import settings as S, storage
from .guardrails import redact_contacts
from .reader import application_text


def _db():
    return chromadb.PersistentClient(path=str(S.WORK / "chroma_db"))


def _collection(embed_model: str):
    """One collection per embedding model (vectors from two models can't be compared): resumes_<model>."""
    return _db().get_or_create_collection("resumes_" + re.sub(r"[^A-Za-z0-9._-]", "-", embed_model),
                                          metadata={"hnsw:space": "cosine"})


class ResumeStore:
    def __init__(self, client=None, embed_model: str | None = None):
        """client None: the embedder settings picks (the local one when any live application exists)."""
        if client is None:
            client, embed_model = S.embed_client(live=S.any_live())
        self.client, self.embed_model = client, embed_model
        self.col = _collection(embed_model)

    def add_new(self) -> list[str]:
        """Embed only the applications not in the store yet (one embedding call for all of them). Once a live
        application exists, the store moves to the local embedder for ALL resumes (a new collection, filled here)."""
        if not S.is_local(self.client) and S.any_live():
            self.client, self.embed_model = S.embed_client(live=True)
            self.col = _collection(self.embed_model)
        have = set(self.col.get()["ids"])
        new = [a for a in storage.load_index() if a["id"] not in have]
        if not new:
            return []
        S.assert_cloud_ok([a["id"] for a in new], self.client)      # the privacy guard
        docs = [redact_contacts(application_text(a["id"])) for a in new]
        vecs = self.client.models.embed_content(model=self.embed_model, contents=docs,
                                                config={"task_type": "RETRIEVAL_DOCUMENT"})
        self.col.add(ids=[a["id"] for a in new], documents=docs, embeddings=[e.values for e in vecs.embeddings],
                     metadatas=[{"name": a["name"], "job_id": a["job_id"]} for a in new])
        return [a["id"] for a in new]

    def search(self, query: str, job_id: str | None = None, k: int = 3) -> list[dict]:
        q = self.client.models.embed_content(model=self.embed_model, contents=[query], config={"task_type": "RETRIEVAL_QUERY"})
        r = self.col.query(query_embeddings=[q.embeddings[0].values], n_results=k,
                           where={"job_id": job_id} if job_id else None)
        return [{"app_id": i, "name": m["name"], "job_id": m["job_id"], "distance": round(d, 3), "text": doc[:600]}
                for i, m, d, doc in zip(r["ids"][0], r["metadatas"][0], r["distances"][0], r["documents"][0])]


def delete_ids(app_ids: list[str]) -> None:
    """Remove applications from the store (purge), from every model's collection."""
    db = _db()
    for c in db.list_collections():
        if c.name.startswith("resumes"):
            db.get_collection(c.name).delete(ids=app_ids)
