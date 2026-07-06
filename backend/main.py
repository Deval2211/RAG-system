import json
from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel

from backend.database import init_db, get_db, ChatHistory, Document
from backend.document_processor import save_file, extract_text, chunk_text
from backend.vector_store import embed_and_store, retrieve, delete_document
from backend.llm import generate_answer

app = FastAPI(title="RAG Assistant")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()


# ── Upload ──────────────────────────────────────────────────────────────────

@app.post("/upload")
async def upload_document(
    username: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    allowed = {".pdf", ".txt"}
    ext = "." + file.filename.rsplit(".", 1)[-1].lower()
    if ext not in allowed:
        raise HTTPException(400, "Only PDF and TXT files are supported.")

    file_bytes = await file.read()
    filepath = save_file(username, file_bytes, file.filename)

    pages = extract_text(filepath)
    if not pages:
        raise HTTPException(422, "Could not extract text from the file.")

    chunks = chunk_text(pages)
    embed_and_store(chunks, file.filename, username)

    # Avoid duplicate document records
    existing = db.query(Document).filter_by(username=username, filename=file.filename).first()
    if not existing:
        db.add(Document(username=username, filename=file.filename, filepath=filepath))
        db.commit()

    return {"message": f"'{file.filename}' uploaded and indexed.", "chunks": len(chunks)}


# ── Chat ────────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    username: str
    query: str


@app.post("/chat")
def chat(req: ChatRequest, db: Session = Depends(get_db)):
    chunks = retrieve(req.query, req.username)
    if not chunks:
        return {"answer": "No relevant documents found. Please upload documents first.", "sources": []}

    answer = generate_answer(req.query, chunks)

    sources = [
        {"filename": c["filename"], "page": c["page"], "score": c["score"]}
        for c in chunks
    ]

    db.add(ChatHistory(
        username=req.username,
        query=req.query,
        answer=answer,
        sources=json.dumps(sources),
    ))
    db.commit()

    return {"answer": answer, "sources": sources}


# ── History ─────────────────────────────────────────────────────────────────

@app.get("/history/{username}")
def get_history(username: str, db: Session = Depends(get_db)):
    rows = (
        db.query(ChatHistory)
        .filter_by(username=username)
        .order_by(ChatHistory.timestamp.asc())
        .all()
    )
    return [
        {
            "id": r.id,
            "query": r.query,
            "answer": r.answer,
            "sources": json.loads(r.sources) if r.sources else [],
            "timestamp": r.timestamp.isoformat(),
        }
        for r in rows
    ]


# ── Documents ────────────────────────────────────────────────────────────────

@app.get("/documents/{username}")
def list_documents(username: str, db: Session = Depends(get_db)):
    docs = db.query(Document).filter_by(username=username).all()
    return [{"filename": d.filename, "uploaded_at": d.uploaded_at.isoformat()} for d in docs]


@app.delete("/documents/{username}/{filename}")
def remove_document(username: str, filename: str, db: Session = Depends(get_db)):
    delete_document(filename, username)
    db.query(Document).filter_by(username=username, filename=filename).delete()
    db.commit()
    return {"message": f"'{filename}' removed."}
