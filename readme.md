# RAG Conversational Agent

A context-aware Retrieval-Augmented Generation (RAG) conversational agent that allows users to upload documents and ask questions about their content.

The system combines semantic search, keyword-based retrieval, hybrid retrieval, reranking, conversational query rewriting, persistent conversation history, and Redis caching to provide grounded answers from uploaded documents.

---

## 🖥️ Screenshots

### Chat Interface

![Chat Interface](./screenshots/chat-interface.png)

### Conversation History

![Conversation History](./screenshots/conversation-history.png)

### Retrieved Sources

![Retrieved Sources](./screenshots/retrieved-sources.png)

---

## 🚀 Features

- 📄 Multi-format document upload and extraction
- ✂️ Structure-aware, token-aware chunking with Docling
- 🧠 Semantic embeddings using Sentence Transformers
- 🔎 Dense retrieval using FAISS
- 🔤 Keyword retrieval using BM25
- 🔀 Hybrid retrieval using Reciprocal Rank Fusion (RRF)
- 🎯 Cross-encoder reranking
- 🧾 Metadata-based document filtering
- 💬 Conversational context and chat history
- 🔄 Conversational query rewriting
- 🤖 Local LLM inference using Qwen
- ⚡ Redis-based answer caching
- 💾 Persistent conversations using SQLite + SQLAlchemy
- 🧪 Retrieval evaluation and automated tests
- 📊 Retrieval metrics such as Recall@1 and Recall@3
- 📝 Backend logging
- 🌐 React frontend
- 🎨 Tailwind CSS + shadcn/ui

---

## 🏗️ Architecture

```text
                    ┌─────────────────────┐
                    │      React UI       │
                    │ Tailwind + shadcn   │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │      FastAPI        │
                    │       Backend       │
                    └──────────┬──────────┘
                               │
              ┌────────────────┼────────────────┐
              │                │                │
              ▼                ▼                ▼
       ┌────────────┐   ┌─────────────┐   ┌────────────┐
       │  Document  │   │Conversation │   │   Redis    │
       │   Loader   │   │   Storage   │   │   Cache    │
       └─────┬──────┘   │   SQLite    │   └────────────┘
             │          └─────────────┘
             ▼
       ┌────────────┐
       │  Chunking  │
       └─────┬──────┘
             │
             ▼
       ┌──────────────┐
       │  Embeddings  │
       │   Sentence   │
       │ Transformers │
       └─────┬────────┘
             │
       ┌─────┴──────────────┐
       │                    │
       ▼                    ▼
 ┌────────────┐       ┌─────────────┐
 │   FAISS    │       │    BM25     │
 │Dense Search│       │Sparse Search│
 └─────┬──────┘       └─────┬───────┘
       │                    │
       └─────────┬──────────┘
                 ▼
        ┌─────────────────┐
        │       RRF       │
        │  Hybrid Fusion  │
        └────────┬────────┘
                 │
                 ▼
        ┌─────────────────┐
        │  Cross-Encoder  │
        │    Reranking    │
        └────────┬────────┘
                 │
                 ▼
        ┌─────────────────┐
        │  Context + Chat │
        │     History     │
        └────────┬────────┘
                 │
                 ▼
        ┌─────────────────┐
        │ Local Qwen LLM  │
        └────────┬────────┘
                 │
                 ▼
              Answer
```

---

## 🔄 RAG Pipeline

The main document-question answering flow is:

```text
Uploaded Document
 │
 ▼
Docling Extraction and Hybrid Chunking
 │
 ▼
Sentence Transformer Embeddings
 │
 ├───────────────► FAISS
 │
 └───────────────► BM25
                         │
                         ▼
                    RRF Fusion
                         │
                         ▼
                  Cross-Encoder
                    Reranking
                         │
                         ▼
                 Relevant Context
                         │
                         ▼
                Conversation History
                         │
                         ▼
                    RAG Prompt
                         │
                         ▼
                    Local Qwen
                         │
                         ▼
                       Answer
```

---

## 🚀 Getting Started

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd rag-conversational-agent
```

### 2. Backend setup

Create and activate a virtual environment (Windows):

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

### 3. Start Redis

Start a Redis server locally. If Docker is installed, you can run Redis in a
container:

```bash
docker run -d --name rag-redis -p 6379:6379 redis
```

Verify that the container is running:

```bash
docker ps
```

### 4. Start the backend

From the `backend` directory:

```bash
python -m uvicorn main:app --reload
```

- API: `http://localhost:8000`
- FastAPI docs: `http://localhost:8000/docs`

### 5. Start the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

The frontend will normally be available at `http://localhost:5173`.

---

## 🧠 Techniques Used

### Document Processing

**Document Loading**

LangChain’s `DoclingLoader` loads PDF, DOCX, PPTX, CSV, XLSX, HTML, PNG, JPG, JPEG, and TXT uploads. The first PDF or image conversion may download local layout, table, and OCR models.

**Chunking**

Docling’s `HybridChunker` uses document structure and the embedding model’s tokenizer. It reserves room for special tokens within the model’s input limit. Citations use the first source page, slide, or sheet reported in each chunk’s provenance. Documents without page provenance use page 1.

### Embeddings

The project uses `all-MiniLM-L6-v2` from Sentence Transformers. Each chunk is converted into a 384-dimensional vector, which is used for semantic similarity search.

### Dense Retrieval

FAISS is used for vector similarity search with an `IndexFlatL2` index. L2 distance determines similarity between the query embedding and document embeddings (lower distance → more similar).

### Sparse Retrieval

BM25 is used for keyword-based retrieval. This helps when exact terminology, names, or keywords are important (higher BM25 score → more relevant).

### Hybrid Retrieval

FAISS and BM25 results are combined using **Reciprocal Rank Fusion (RRF)**. RRF combines the ranking positions from different retrieval systems instead of directly comparing their raw scores.

### Reranking

The retrieved candidates are reranked using `cross-encoder/ms-marco-MiniLM-L-6-v2`. Unlike a bi-encoder, the cross-encoder evaluates the `(query, document)` pair together and produces a relevance score.

### Conversational Retrieval

The system maintains conversation history. For questions containing conversational references such as "it", "they", "this", or "that", the system rewrites the question into a standalone search query before retrieval.

```text
Previous:
"What is JWT?"

User:
"How does it expire?"

↓

Rewritten search query:
"How does a JWT expire?"
```

### Local LLM

The project uses `Qwen/Qwen2.5-1.5B-Instruct` for local answer generation, so the application runs without requiring a paid external LLM API.

---

## ⚡ Caching

Redis is used to cache generated answers. The cache key incorporates conversation state and query information so that cached responses correspond to the appropriate conversational context.

Cached responses use a TTL of 3600 seconds (1 hour).

---

## 💾 Data Storage

SQLite + SQLAlchemy are used for persistent application data.

```text
Documents
    └── Chunks

Conversations
    └── Messages
```

FAISS is used for the vector index, while Redis is used as a temporary cache.

---

## 📊 Evaluation

The project includes a retrieval evaluation dataset.

```text
Questions: 50

Recall@1: 90%
Recall@3: 100%
```

The evaluation checks whether the expected document page appears within the retrieved results.

```text
backend/
└── eval/
    ├── retrieval_questions.json
    ├── evaluate_retrieval.py
    └── answer_questions.json
```

---

## 🧪 Testing

The backend includes automated tests covering:

- FAISS retrieval
- Metadata filtering
- Conversation persistence

Run tests with:

```bash
cd backend
python -m pytest tests/
```

---

## 🛠️ Tech Stack

### Backend

| Technology | Purpose |
|---|---|
| Python | Backend language |
| FastAPI | REST API |
| LangChain Docling | Document loading, OCR, and hybrid chunking |
| Sentence Transformers | Text embeddings |
| FAISS | Dense vector retrieval |
| BM25 | Sparse retrieval |
| Cross-Encoder | Reranking |
| Transformers | Local LLM inference |
| Qwen | Answer generation |
| SQLAlchemy | Database ORM |
| SQLite | Persistent storage |
| Redis | Caching |

### Frontend

| Technology | Purpose |
|---|---|
| React | UI |
| JavaScript | Frontend language |
| Tailwind CSS | Styling |
| shadcn/ui | UI components |
| Vite | Frontend tooling |

### DevOps

| Technology | Purpose |
|---|---|
| Git | Version control |
| GitHub | Source control |

---

## 🔌 API Endpoints

### Documents

```http
POST /documents/upload
```
Upload a supported document in the multipart `file` field. Unsupported extensions return HTTP 415. Empty files and failed conversions return HTTP 422.

```http
GET /documents
```
Retrieve uploaded documents.

```http
DELETE /documents/{document_id}
```
Delete a document.

### Conversations

```http
POST /conversations
```
Create a new conversation.

```http
GET /conversations/{conversation_id}
```
Retrieve conversation history.

```http
DELETE /conversations/{conversation_id}
```
Delete a conversation.

### Query

```http
POST /query
```
Ask a question about the uploaded documents.

Example request:

```json
{
  "conversation_id": "conversation-id",
  "question": "What is JWT?",
  "document_id": "document-id"
}
```

The endpoint streams Server-Sent Events. Each `data:` payload is a JSON object:

```text
data: {"type":"chunk","content":"JWT is "}
data: {"type":"chunk","content":"..."}
data: {"type":"done","sources":[...],"cached":false}
```

`chunk` events contain answer text as it is generated. The final `done` event
contains the retrieved sources and whether the answer came from cache.

---

## 👨‍💻 Author

**Jatin**

Built as an end-to-end learning and engineering project focused on understanding and implementing modern RAG systems.

---

## ⭐ If you found this project useful

Feel free to star the repository and explore the implementation.
