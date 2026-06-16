import os
import wikipedia
import chromadb
from google import genai
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

wikipedia.set_user_agent("WikipediaDeepDiver/1.0 (educational RAG project)")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY)

app = FastAPI(title="Wikipedia RAG API")

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=".*",
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- ChromaDB ----------

chroma_client = chromadb.Client()
COLLECTION_NAME = "wiki_articles"
EMBED_MODEL = "gemini-embedding-001"


def reset_collection():
    try:
        chroma_client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass
    return chroma_client.create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


# ---------- Gemini embeddings (batched) ----------

def gemini_embed_documents(texts: list[str]) -> list[list[float]]:
    BATCH = 50  # stay within API limits
    all_embeddings = []
    for i in range(0, len(texts), BATCH):
        result = client.models.embed_content(
            model=EMBED_MODEL,
            contents=texts[i : i + BATCH],
            config={"task_type": "retrieval_document"},
        )
        all_embeddings.extend([e.values for e in result.embeddings])
    return all_embeddings


def gemini_embed_query(text: str) -> list[float]:
    result = client.models.embed_content(
        model=EMBED_MODEL,
        contents=[text],
        config={"task_type": "retrieval_query"},
    )
    return result.embeddings[0].values


# ---------- Text chunking ----------

def chunk_text(text: str, chunk_size: int = 200, overlap: int = 30) -> list[str]:
    words = text.split()
    chunks, step = [], chunk_size - overlap
    for i in range(0, len(words), step):
        chunk = " ".join(words[i : i + chunk_size])
        if chunk:
            chunks.append(chunk)
    return chunks


# ---------- Request model ----------

class QuestionRequest(BaseModel):
    question: str


# ---------- Main endpoint ----------

@app.get("/")
def root():
    return {"status": "ok"}


@app.post("/search-and-answer")
def search_and_answer(req: QuestionRequest):
    """
    Single endpoint:
    1. Search Wikipedia for the question → top 10 articles
    2. Load, chunk, embed all articles → ChromaDB
    3. Retrieve most relevant chunks
    4. Gemini generates a grounded answer
    """

    # 1. Wikipedia search
    try:
        titles = wikipedia.search(req.question, results=10)
    except Exception as e:
        raise HTTPException(503, f"Wikipedia search failed: {e}")

    if not titles:
        raise HTTPException(404, "No Wikipedia articles found for this question.")

    # 2. Load articles (skip disambiguation / missing pages)
    all_chunks: list[str] = []
    articles_info: list[dict] = []

    for title in titles:
        try:
            page = wikipedia.page(title, auto_suggest=False)
            chunks = chunk_text(page.content)[:25]  # cap at 25 chunks per article
            summary = page.summary
            if len(summary) > 300:
                summary = summary[:297] + "..."
            articles_info.append({
                "title": page.title,
                "url": page.url,
                "summary": summary,
                "chunks": len(chunks),
            })
            all_chunks.extend(chunks)
        except Exception:
            continue

    if not all_chunks:
        raise HTTPException(404, "Could not load any Wikipedia articles.")

    # 3. Gemini embeds all chunks → ChromaDB stores vectors
    embeddings = gemini_embed_documents(all_chunks)
    collection = reset_collection()
    collection.add(
        documents=all_chunks,
        embeddings=embeddings,
        ids=[f"chunk_{i}" for i in range(len(all_chunks))],
    )

    # 4. Embed question → ChromaDB retrieves top-5 relevant chunks
    query_vec = gemini_embed_query(req.question)
    results = collection.query(query_embeddings=[query_vec], n_results=5)
    top_chunks: list[str] = results["documents"][0]
    context = "\n\n---\n\n".join(top_chunks)

    # 5. Gemini generates grounded answer
    article_titles = "\n".join(f"- {a['title']}" for a in articles_info)
    prompt = f"""You are a helpful research assistant. Answer the question using ONLY the context
provided from these Wikipedia articles:

{article_titles}

Context:
{context}

Question: {req.question}

Answer clearly and concisely. If the answer is not in the context, say so."""

    # Try primary model, fall back if overloaded
    for model_name in ["gemini-3.5-flash", "gemini-2.0-flash-lite"]:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            break
        except Exception as e:
            if "503" in str(e) or "UNAVAILABLE" in str(e):
                continue
            raise
    else:
        raise HTTPException(503, "All Gemini models are currently busy. Please try again in a moment.")

    return {
        "answer": response.text,
        "articles": articles_info,
        "sources": [c[:250] + "..." for c in top_chunks],
        "total_chunks": len(all_chunks),
    }
