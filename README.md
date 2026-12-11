# Web Accessor — AI-Powered WCAG 2.2 Accessibility Checker & Auto-Repair

An end-to-end web accessibility auditing and automated repair platform. Submit any website URL to crawl multiple pages, detect WCAG 2.2 violations, retrieve accessibility guidelines via **RAG (Retrieval-Augmented Generation)**, generate targeted **HTML/CSS/JS** patches using an LLM, automatically **re-validate** the fixes in a real browser, inspect diffs in **Monaco Editor**, compare **Original vs. Improved** previews, and export **PDF assessment reports**.

---

## Key Features
- **Multi-Page Crawling & Auditing:** Same-origin BFS crawler using **Playwright** (Chromium) with **axe-core** (WCAG 2.0/2.1/2.2 A & AA), custom keyboard/alt-text heuristics, and optional **Lighthouse** accessibility scoring.
- **RAG-Grounded AI Repair:** Indexes WCAG 2.2 guidelines into **FAISS** using **Sentence Transformers** (`all-MiniLM-L6-v2`) and **LangChain**, then prompts **Groq / xAI Grok** to generate targeted HTML, CSS, and JS patches.
- **Closed-Loop Re-Validation:** Injects generated patches onto the live page in Playwright, re-runs `axe-core`, and marks each violation as `verified` or `failed`.
- **Developer Review Dashboard:** Black-and-white **React + Vite + Tailwind + shadcn/ui** dashboard with **Overview** analytics, **Scan** workspace, **Recent Scans** history, editable **Monaco DiffEditor** (`Save & Re-Test`, `Approve`, `Reject`), and **Hybrid Previews** (HTML Snapshot `<iframe>` with `Highlight Fixes` toggle + Before/After Screenshots).
- **Exportable Reports:** Download patched HTML or a **ReportLab PDF** report containing scan metrics, violation tables, and suggested code fixes.

---

## Complete Technology Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend** | React 18, Vite, TypeScript/JSX | Single-page developer dashboard |
| **Styling & UI** | Tailwind CSS, shadcn/ui, Lucide Icons, Recharts | Monochrome UI, charts, and layout |
| **Code Diff** | Monaco Editor (`@monaco-editor/react`) | Editable Original vs. Patched code diff |
| **Backend API** | Python 3.12, FastAPI, Uvicorn | REST API, scan orchestration, static serving |
| **Browser & Auditing** | Playwright (Chromium), `axe-core`, Lighthouse | Multi-page crawling, WCAG 2.2 detection, screenshots |
| **RAG & AI** | LangChain, Sentence Transformers, FAISS, Groq / xAI Grok API | Guideline retrieval and HTML/CSS/JS patch generation |
| **Parsing & Validation** | BeautifulSoup4, `tinycss2` | HTML patching and CSS syntax validation |
| **Database** | PostgreSQL (Docker) / SQLite (Local fallback), SQLAlchemy | Persist scans, pages, violations, and patches |
| **Background Jobs** | Celery + Redis (Docker) / FastAPI `BackgroundTasks` (Local) | Asynchronous scan execution |
| **PDF Reporting** | ReportLab | Downloadable WCAG 2.2 PDF assessment reports |
| **Deployment & CI** | Docker, Docker Compose, GitHub Actions | Containerized stack and automated build checks |

---

## How Each Component Works

1. **Scanner (`backend/app/services/scanner.py`):**
   - Launches headless Chromium via Playwright with `bypass_csp=True` so `axe-core` runs reliably even on strict CSP sites.
   - Crawls up to `MAX_CRAWL_PAGES` same-origin URLs, runs `axe-core` + custom heuristics (`non-descriptive-alt`, `positive-tabindex`, `clickable-non-semantic`), captures a self-contained HTML snapshot (`<base href>`), and saves a full-page `before` screenshot.
2. **RAG Engine (`backend/app/services/rag.py`):**
   - Embeds the WCAG 2.2 knowledge base using `all-MiniLM-L6-v2` into a local FAISS index (`data/faiss_wcag_index`) and retrieves the top-k relevant guidelines for each violation.
3. **AI Repair Engine (`backend/app/services/repair.py`):**
   - Combines the violation, HTML snippet, and retrieved WCAG 2.2 context into a structured prompt for Groq / Grok, validates generated CSS with `tinycss2`, and applies patches with `BeautifulSoup`.
4. **Validation Pipeline (`backend/app/services/pipeline.py`):**
   - Orchestrates `Scan -> RAG Repair -> Live-Origin Patch Injection -> axe-core Re-Test -> Score Calculation` and updates PostgreSQL/SQLite.
5. **PDF Generator (`backend/app/services/report.py`):**
   - Builds a formatted PDF report using ReportLab with scan summaries and per-page tables including each violation's AI-suggested fix.

---

## Prerequisites & Requirements

- **Option A (Recommended for Production/Team):** [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- **Option B (Local Development without Docker):**
  - **Python 3.12+**
  - **Node.js 20+** and **npm 10+**
  - **Git**
- **API Key:** A **Groq** (`gsk_...`) or **xAI Grok** API key.

---

## Installation & Setup

### Option A: Docker Compose (All Services Included)
1. Clone the repository and create `.env`:
   ```bash
   git clone <your-repo-url>
   cd web_accessor
   cp .env.example .env
   ```
2. Open `.env` and set your `GROK_API_KEY` (plus `GROK_BASE_URL` and `GROK_MODEL` if using Groq).
3. Build and start PostgreSQL, Redis, FastAPI, Celery Worker, and React Frontend:
   ```bash
   docker compose up --build
   ```
4. Open `http://localhost:5173`.

> [!TIP]
> **Low on `C:\` drive space on Windows?** In Docker Desktop, go to **Settings → Resources → Advanced → Disk image location**, browse to a folder on `E:\` (e.g. `E:\DockerData`), and click **Apply & restart**.

### Option B: Local Development (No Docker Required)
1. Run the one-command setup script:
   - **Windows (PowerShell):**
     ```powershell
     .\setup.ps1
     ```
   - **macOS / Linux:**
     ```bash
     chmod +x setup.sh && ./setup.sh
     ```
2. Add your API key to `.env` (created automatically from `.env.example`).
3. Start the **Backend** (Terminal 1):
   ```powershell
   cd backend
   .\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000
   ```
4. Start the **Frontend** (Terminal 2):
   ```powershell
   cd frontend
   npm run dev
   ```
5. Open `http://localhost:5173` (API docs at `http://localhost:8000/docs`).

---

## Project Structure

```text
web_accessor/
├── .github/workflows/ci.yml   # GitHub Actions CI (backend syntax + frontend build)
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI routes & static data serving
│   │   ├── config.py          # Environment & app settings
│   │   ├── database.py        # SQLAlchemy engine (PostgreSQL / SQLite)
│   │   ├── models.py          # Scan, PageScan, Violation, CodePatch models
│   │   ├── schemas.py         # Pydantic request/response schemas
│   │   ├── services/
│   │   │   ├── scanner.py     # Playwright + axe-core + custom heuristics + Lighthouse
│   │   │   ├── rag.py         # Sentence Transformers + FAISS WCAG 2.2 index
│   │   │   ├── repair.py      # LangChain + Groq/Grok patch generator + tinycss2
│   │   │   ├── pipeline.py    # End-to-end scan, repair & re-validation pipeline
│   │   │   └── report.py      # ReportLab PDF report generator
│   │   └── workers/
│   │       └── celery_app.py  # Celery + Redis background task worker
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx            # Scanner workspace, Monaco diff, hybrid preview
│   │   ├── components/ui/     # shadcn/ui components & App1 dashboard shell
│   │   └── lib/utils.ts
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
├── setup.ps1 / setup.sh
├── test_urls.txt              # 20 curated URLs for accessibility testing
└── .env.example
```
