# AnalyticDoc AI

**Hybrid Agentic RAG** for documents: semantic search over text (FAISS) plus **structured analytics** (Pandas in a sandbox) with **Google Gemini** as the reasoning layer.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688.svg?logo=fastapi)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-14-black.svg?logo=next.js)](https://nextjs.org/)

---

## Why Docker is in the repo (optional)

**Docker** packages the backend (Python) and frontend (Node) into images so you can run the same stack on any machine with one command: reproducible builds, isolated dependencies, and easy deployment to a server or cloud.

You **do not** need Docker for local development. Use a Python virtual environment and `npm run dev` instead (see [Local development without Docker](#local-development-without-docker)).

---

## What this project does

| Query style | What runs | Example |
|-------------|-----------|---------|
| Knowledge / text | FAISS retrieval → Gemini answers from context | *“What does the SLA section say?”* |
| Numbers / charts | Gemini writes Pandas code → **RestrictedPython** sandbox → optional chart | *“Bar chart of errors by part number”* |

Embeddings for the vector index are **local** (`sentence-transformers`); only **Gemini** calls need a Google API key.

---

## Tech stack

| Area | Choice |
|------|--------|
| API | FastAPI (async) |
| LLM | [Google Gemini](https://ai.google.dev/) (`google-generativeai`) |
| Vectors | FAISS + Sentence Transformers |
| Documents | PyMuPDF, python-docx, openpyxl, etc. |
| Analytics | Pandas, Matplotlib (sandboxed) |
| Frontend | Next.js 14, Tailwind, Recharts |
| Optional deploy | Docker Compose |

---

## Prerequisites

- **Python 3.11 or 3.12** (recommended). Newer versions (e.g. 3.14) may lack pre-built wheels for some scientific/PDF packages and force slow or failing source builds—use `python3.12 -m venv` if `python3` is very new.
- **Node.js 20+** (for the frontend)
- **Gemini API key** from [Google AI Studio](https://aistudio.google.com/apikey)

---

## Local development (without Docker)

### 1. Clone and environment file

```bash
git clone https://github.com/<you>/analytic-doc-ai.git
cd analytic-doc-ai
cp .env.example .env
```

Edit `.env` and set `GEMINI_API_KEY`. Optionally adjust `GEMINI_MODEL` / `GEMINI_ROUTER_MODEL` (see Google’s model list for your account).

**Where to put `.env`:** the backend loads `.env` from the **current working directory** when you start Uvicorn. Either:

- copy `.env` into `backend/.env`, **or**
- run Uvicorn from the repo root with env vars set, **or**
- `cd backend && cp ../.env .env`

### 2. Backend — Python venv and packages

All backend libraries are listed in `backend/requirements.txt`. Install them inside a virtual environment:

```bash
cd backend
python3.12 -m venv .venv   # or: python3.11 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
```

Optional (better PII detection with Presidio):

```bash
python -m spacy download en_core_web_lg
```

Start the API (from `backend/` with venv active):

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- API: http://localhost:8000  
- Swagger: http://localhost:8000/docs  

### 3. Frontend

```bash
cd frontend
npm install
NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev
```

Open http://localhost:3000

---

## Run with Docker (optional)

Requires Docker Engine + Compose. Uses the root `.env` file (must include `GEMINI_API_KEY`).

```bash
docker compose up --build
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| Backend | http://localhost:8000 |

---

## API overview

- `POST /api/v1/upload/` — upload PDF, CSV, XLSX, DOCX, TXT  
- `POST /api/v1/chat/` — chat / RAG / analytics  
- `DELETE /api/v1/upload/{doc_id}` — remove a document from the index  
- `GET /health` — health + chunk count  

---

## Security notes

| Topic | Approach |
|-------|----------|
| API keys | Only via `.env` (gitignored) |
| LLM-generated code | `RestrictedPython` sandbox, blocked dangerous modules |
| PII in prompts | Optional Presidio / regex masking |
| Abuse | `slowapi` rate limits |

---

## Project layout

```
analytic-doc-ai/
├── backend/           # FastAPI app (Gemini, FAISS, sandbox)
├── frontend/          # Next.js dashboard
├── docker-compose.yml # optional full stack
├── .env.example       # template for secrets and settings
├── LICENSE            # MIT
└── README.md
```

---

## License

This project is released under the **MIT License** — see [LICENSE](LICENSE).
