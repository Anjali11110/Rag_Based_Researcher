# Wikipedia Deep-Diver

A Retrieval-Augmented Generation (RAG) application that answers any question by automatically searching the top 10 Wikipedia articles, vectorizing them with **Gemini Embeddings**, storing them in **ChromaDB**, and generating a grounded answer with **Gemini Flash**.

---

## Demo

![Demo](https://img.shields.io/badge/Status-Live-brightgreen)

1. Type any question — _"How does a black hole form?"_
2. App automatically fetches the top 10 Wikipedia articles
3. Each article is chunked, embedded with Gemini, and stored in ChromaDB
4. The most relevant chunks are retrieved and Gemini generates a precise answer
5. All 10 source articles are shown as cards with links

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | HTML, CSS, JavaScript + Nginx |
| Backend | Python, FastAPI |
| Embeddings | Google Gemini (`gemini-embedding-001`) |
| Vector Store | ChromaDB (in-memory) |
| Generation | Google Gemini (`gemini-2.0-flash-lite`) |
| Knowledge Base | Wikipedia API |
| Containerization | Docker + Docker Compose |

---

## Project Structure

```
project_name/
├── docker-compose.yml
├── README.md
├── backend/
│   ├── Dockerfile
│   ├── main.py            # FastAPI app — RAG pipeline
│   ├── requirements.txt
│   ├── .env               # Your API key (never commit this)
│   └── .env.example       # Template for new contributors
└── frontend/
    ├── Dockerfile
    ├── nginx.conf          # Proxies /api → backend
    ├── index.html
    ├── style.css
    └── script.js
```

---

## Getting Started

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) installed
- A free [Gemini API key](https://aistudio.google.com/apikey)

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd project_name
```

### 2. Set up environment variables

```bash
cp backend/.env.example backend/.env
```

Open `backend/.env` and add your Gemini API key:

```
GEMINI_API_KEY=your_actual_gemini_api_key_here
```

### 3. Run with Docker

```bash
docker compose up --build
```

Open your browser at: **http://localhost:3000**

### 4. Run locally (without Docker)

**Backend:**
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

**Frontend:**
```bash
cd frontend
python3 -m http.server 5500
```

Open: **http://localhost:5500**

---

## How It Works

```
User types a question
        ↓
wikipedia.search() → top 10 Wikipedia articles
        ↓
Each article is chunked into 200-word overlapping pieces
        ↓
Gemini embeds each chunk → vectors stored in ChromaDB
        ↓
User question is embedded → ChromaDB retrieves top 3 matching chunks
        ↓
Gemini Flash generates a grounded answer from retrieved context
        ↓
Answer + 10 article cards displayed to user
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Health check |
| `POST` | `/search-and-answer` | Main RAG endpoint — takes `{ "question": "..." }` |

**Example request:**
```bash
curl -X POST http://localhost:8000/search-and-answer \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the theory of relativity?"}'
```

**Example response:**
```json
{
  "answer": "The theory of relativity...",
  "articles": [
    { "title": "Theory of relativity", "url": "...", "summary": "...", "chunks": 25 }
  ],
  "sources": ["...chunk text..."],
  "total_chunks": 187
}
```

---

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `GEMINI_API_KEY` | Google Gemini API key from [AI Studio](https://aistudio.google.com/apikey) | Yes |

---

## Important Notes

- **Never commit `.env`** — it contains your secret API key. It is already listed in `.gitignore`.
- The Gemini free tier has rate limits. If you hit a `429` error, wait ~1 minute and try again.
- ChromaDB runs in-memory — vectors are reset when the backend restarts.

---

## .gitignore

Make sure your `.gitignore` includes:

```
backend/.env
__pycache__/
*.pyc
.DS_Store
```

---

## License

MIT
