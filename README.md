# RepoLens 🔍⚡

> **AI-Powered Repository Intelligence & Deterministic Change Impact Analysis Platform**

RepoLens is not another basic AI code-reviewer wrapper. It is an engineering platform that builds deterministic code dependency graphs (via AST & parser analysis) and simulates the exact **blast radius, ripple depth, and risk** when any function, class, or file is modified.

---

## 🚀 Key Features

* **Deterministic Code Analysis**: Shallow-clones public GitHub repositories and parses code structure (Python AST, JS/TS parser) without AI hallucinations.
* **Symbol & Dependency Graph Extraction**: Extracts functions, classes, methods, and resolves relative & absolute import dependencies into a traversable graph.
* **Change Impact Analysis Engine**: Reverse BFS graph traversal identifying direct vs. transitive downstream dependents, dependency paths, and ripple depth.
* **Multi-Factor Risk Scoring**: Evaluates changes using transparent engineering heuristics:
  - Direct Fan-Out (30%)
  - Blast Radius & Cross-file spread (25%)
  - Dependency Ripple Depth (20%)
  - Critical / Sensitive Module Exposure (Security, Payment, Core Database) (15%)
  - Structural Component Weight (10%)
  - Classifies into **LOW, MEDIUM, HIGH, CRITICAL** with actionable recommendations.
* **Interactive React Dashboard**: Modern dark-mode UI (Vite + React + TypeScript + Tailwind CSS) with repository switching, impact simulation, and dependency graph explorer.
* **Grounded AI Explanation Layer**: Translates deterministic findings into natural-language architectural summaries and mitigation advice (supports Gemini / OpenAI).

---

## 🏗️ Architecture

```
                 GitHub Repository
                        |
                        v
                Repository Ingestion
                        |
                        v
                  File Discovery
                        |
                        v
              Language Analysis Adapters
                  /              \
          Python AST          JS/TS Parser
                  \              /
                   v            v
                  Symbol Extraction
                        |
                        v
                Dependency Extraction
                        |
                        v
                 Dependency Graph
                        |
                        v
               Change Impact Engine (Reverse BFS)
                        |
                        v
             Deterministic Risk Scoring (0-100)
                        |
                        v
             Interactive React Dashboard
                        |
                        v
             AI Architectural Insights
```

---

## 🛠️ Tech Stack

* **Frontend**: React 18, TypeScript, Vite, Tailwind CSS
* **Backend**: Python 3.14+, FastAPI, SQLAlchemy, Alembic, Pydantic v2
* **Storage**: SQLite (zero-config local dev) / PostgreSQL (production ready via Docker)
* **Testing**: Automated unit tests for AST parsing, scan pipeline, impact analysis, and risk scoring

---

## 💻 Quick Start

### 1. Backend Setup
```bash
# Clone the repository
git clone https://github.com/Ravindu08/Repolens.git
cd Repolens

# Set up virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

# Install dependencies
pip install -r backend/requirements.txt

# Start backend server
# Windows (PowerShell):
$env:PYTHONPATH="backend"; .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
# Linux/macOS:
PYTHONPATH=backend uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```
Swagger API Documentation will be live at `http://127.0.0.1:8001/docs`.

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Dashboard will be live at `http://localhost:5174`.

---

## 🧪 Running Tests
```bash
$env:PYTHONPATH="backend"
python -m pytest backend/tests
```

---

## 👤 Author
**Ravindu** — Computer Science & Technology Undergraduate  
GitHub: [@Ravindu08](https://github.com/Ravindu08)
