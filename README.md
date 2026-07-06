# RAG Document AI Assistant

A full-stack RAG (Retrieval-Augmented Generation) app where users upload PDF/TXT documents and ask questions grounded in those documents — with source citations.

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | FastAPI |
| LLM | Groq (`llama3-70b-8192`) |
| Embeddings | `mxbai-embed-xsmall-v1` (local, via sentence-transformers) |
| Vector DB | ChromaDB (persistent, local) |
| Chat History DB | PostgreSQL (via SQLAlchemy) |
| Frontend | Streamlit |
| File Storage | `documents/<username>/` folder |

---

## Project Structure

```
RAG/
├── backend/
│   ├── main.py               # FastAPI routes
│   ├── config.py             # Env settings
│   ├── database.py           # PostgreSQL models & session
│   ├── document_processor.py # File saving, text extraction, chunking
│   ├── vector_store.py       # ChromaDB embed & retrieve
│   └── llm.py                # Groq LLM call + prompt builder
├── frontend/
│   └── app.py                # Streamlit UI
├── documents/                # Uploaded files (per user)
├── chroma_db/                # Persistent ChromaDB data
├── .env                      # Your secrets (not committed)
├── .env.example              # Template
├── requirements.txt
└── README.md
```

---

## How Chunking & Retrieval Works

### Chunking
1. **PDF**: Each page is extracted as a unit using `PyPDF2`. Pages longer than 500 characters are further split with a 50-character overlap to preserve context across chunk boundaries.
2. **TXT**: The file is split into 500-character chunks with 50-character overlap.
3. Each chunk stores metadata: `filename`, `page number`, `chunk index`, `username`.

### Retrieval
1. The user's query is embedded using `mxbai-embed-xsmall-v1`.
2. ChromaDB performs a **cosine similarity** search filtered by `username` — so users only retrieve from their own documents.
3. Top 5 most relevant chunks are returned with similarity scores.
4. Chunks are injected into the LLM prompt as numbered sources.

### Generation
The LLM (Groq `llama3-70b-8192`) receives the query + retrieved chunks and is instructed to:
- Answer strictly from the provided context.
- End the response with a `Sources:` section citing which file and page was used.

---

## Setup

### 1. Clone & install

```bash
git clone <repo-url>
cd RAG
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env and fill in your values
```

`.env` format:
```
GROQ_API_KEY=your_groq_api_key_here
DATABASE_URL=postgresql://username:password@localhost:5432/rag_db
```

### 3. Create PostgreSQL database

```bash
psql -U postgres -c "CREATE DATABASE rag_db;"
```

### 4. Run the backend

```bash
uvicorn backend.main:app --reload
```

### 5. Run the frontend (new terminal)

```bash
streamlit run frontend/app.py
```

Open [http://localhost:8501](http://localhost:8501)

---

## Usage

1. Enter your username in the sidebar.
2. Upload one or more PDF or TXT documents.
3. Ask questions in the chat — answers are grounded in your documents.
4. Click **"View Sources"** under any answer to see which file and page was used.
5. Chat history is persisted in PostgreSQL and reloaded on next login.

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/upload` | Upload & index a document |
| POST | `/chat` | Ask a question, get answer + sources |
| GET | `/history/{username}` | Get full chat history |
| GET | `/documents/{username}` | List uploaded documents |
| DELETE | `/documents/{username}/{filename}` | Remove a document |
