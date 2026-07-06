import chromadb
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer

# Persistent ChromaDB
chroma_client = chromadb.PersistentClient(
    path="chroma_db",
    settings=ChromaSettings(anonymized_telemetry=False)
)

collection = chroma_client.get_or_create_collection(
    name="rag_documents",
    metadata={"hnsw:space": "cosine"}
)

model = SentenceTransformer("mixedbread-ai/mxbai-embed-xsmall-v1")


def embed_and_store(chunks: list[dict], filename: str, username: str):
    texts = [c["text"] for c in chunks]
    embeddings = model.encode(texts, show_progress_bar=False).tolist()

    ids = [f"{username}::{filename}::page{c['page']}::chunk{c['chunk_index']}" for c in chunks]
    metadatas = [
        {"filename": filename, "username": username, "page": c["page"], "chunk_index": c["chunk_index"]}
        for c in chunks
    ]

    # Upsert to avoid duplicates on re-upload
    collection.upsert(ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas)


def retrieve(query: str, username: str, n_results: int = 10) -> list[dict]:
    query_embedding = model.encode([query], show_progress_bar=False).tolist()[0]

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        where={"username": username},
        include=["documents", "metadatas", "distances"]
    )

    chunks = []
    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0]
    ):
        chunks.append({
            "text": doc,
            "filename": meta["filename"],
            "page": meta["page"],
            "chunk_index": meta["chunk_index"],
            "score": round(1 - dist, 4)   # cosine similarity
        })
    return chunks


def delete_document(filename: str, username: str):
    results = collection.get(where={"$and": [{"username": username}, {"filename": filename}]})
    if results["ids"]:
        collection.delete(ids=results["ids"])
