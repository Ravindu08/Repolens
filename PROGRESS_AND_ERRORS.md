# RepoLens — Activity, Progress & Error Log

මෙම ගොනුවේ අප ක්‍රියාත්මක කරන සෑම පියවරක්ම, මුහුණ දුන් ගැටළු (Errors) සහ ඒවාට ලබා දුන් විසඳුම් (Fixes) සවිස්තරව සටහන් කරනු ලැබේ.

---

## 📅 Session Log: 2026-11-29

### 1. ව්‍යාපෘතිය පරීක්ෂා කිරීම සහ මූලික ධාවනය (Initial Health Check & Run)

#### සිදු කළ කාර්යයන් (Activities):
- [x] සම්පූර්ණ codebase එක සහ project documentation (`PHASE3_COMPLETION_REPORT.md`, `README.md`) පරීක්ෂා කිරීම.
- [x] Frontend build එක `npm run build` මඟින් compile වන බව තහවුරු කරගැනීම.
- [x] Backend FastAPI යෙදුම `.venv` python මඟින් ධාවනය කර `/health` සහ `/docs` endpoints සාර්ථකව ප්‍රතිචාර දක්වන බව පරීක්ෂා කිරීම.
- [x] `PROJECT_PLAN.md` සහ `PROGRESS_AND_ERRORS.md` ගොනු සාදා සැලැස්ම සටහන් කිරීම.
- [x] SQLite database (`repolens.db`) configure කර tables (5) සාර්ථකව create කිරීම.
- [x] සැබෑ public GitHub repositories 3ක් (`Spoon-Knife`, `expressjs/cookie-parser`, `encode/databases`) scan කර end-to-end පරීක්ෂා කිරීම.
- [x] `GET /repositories/{id}/graph` API එකෙන් සැබෑ Nodes (350) සහ Dependency Edges (70) සාර්ථකව ලබා ගැනීම.
- [x] **Phase 4: Change Impact Analysis Engine සම්පූර්ණ කිරීම:**
  - `ImpactAnalysisService` (Reverse BFS traversal with depth, fan-out, circular dependency protection) ගොඩනැගීම.
  - Pydantic schemas (`ImpactAnalysisRequest`, `AffectedComponentResponse`, `ImpactAnalysisResponse`) එක් කිරීම.
  - `POST /repositories/{id}/impact-analysis` REST API endpoint එක එක් කිරීම.
  - Unit tests 4ක් (`test_impact_analysis.py`) සාර්ථකව pass වීම.
- [x] **Phase 5: Deterministic Risk Scoring Algorithm සම්පූර්ණ කිරීම:**
  - Multi-factor risk engine එකක් (`RiskScoringService`) ගොඩනැගීම (Fan-out 30%, Blast Radius 25%, Cascade Depth 20%, Critical Module 15%, Component Type 10%).
  - Risk Level වර්ගීකරණය (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) සහ Explainable Factors & Recommended Actions උත්පාදනය කිරීම.
  - Unit tests 3ක් (`test_risk_scoring.py`) සාර්ථකව pass වීම.
  - සැබෑ `encode/databases` repo හි `Database` class symbol සඳහා **Score 87/100 (CRITICAL)** ලෙස නිවැරදිව ගණනය වීම.
- [x] **Phase 6: React Dashboard & Interactive Graph UI සම්පූර්ණ කිරීම:**
  - Fast-loading React + TypeScript + Tailwind CSS Dashboard එකක් ගොඩනැගීම.
  - `Header.tsx`, `StatsCards.tsx`, `ImpactAnalysisView.tsx`, `GraphView.tsx`, `FilesView.tsx`, `IngestModal.tsx`.
  - Frontend production build එක සාර්ථකව pass වීම (`npm run build` pass).
- [x] **Phase 7: AI Explanation Layer සම්පූර්ණ කිරීම:**
  - `AIExplanationService` ගොඩනැගීම (Grounded Prompt Engineering, Executive Summary, Architectural Context, Mitigation Plan).
  - Gemini / OpenAI live integration සහ Zero-dependency instant synthesis fallback සකස් කිරීම.
  - Frontend හි `AI Architectural Impact Insights` Card එක එක් කිරීම.
- [x] **Git Repository Initialization & GitHub Upload:**
  - Git repository එක initialize කර branch එක `main` ලෙස නම් කිරීම.
  - `.gitignore` ගොනුවට `.db`, `.sqlite`, screenshots, build artifacts එක් කර ආරක්ෂිතව තබා ගැනීම.
  - සම්පූර්ණ කේතය සහ professional `README.md` එක සාර්ථකව `https://github.com/Ravindu08/Repolens.git` වෙත push කිරීම.

---

### 2. හමුවූ ගැටළු සහ ලබා දුන් විසඳුම් (Errors & Solutions)

#### 🔴 Issue 1: Port Collision (Port 8000 & 5173 already in use)
- **ගැටළුව:** පරිගණකයේ වෙනත් project එකක් (`Vision Fusion 2.0 website`) port 8000 සහ port 5173 භාවිතා කරමින් තිබීම.
- **විසඳුම:**
  - RepoLens Backend එක **Port 8001** මත ධාවනය කරන ලදී (`http://127.0.0.1:8001/docs`).
  - RepoLens Frontend එක **Port 5174** මත ධාවනය කරන ලදී (`http://localhost:5174`).
- **තත්ත්වය:** ✅ විසඳා ඇත (Resolved).

#### 🔴 Issue 2: Windows Git Clone Read-Only Cleanup Error (`[WinError 5] Access is denied`)
- **ගැටළුව:** Windows මෙහෙයුම් පද්ධතියේ Git repository එකක් clone කළ පසු `.git/objects/pack/` ගොනු read-only ලෙස සටහන් වේ. Python `shutil.rmtree()` මඟින් temporary directory එක delete කිරීමට උත්සාහ කිරීමේදී `Access is denied` වී scan එක fail විය.
- **විසඳුම:** `RepositoryIngestionService.cleanup_repo()` තුළ Windows read-only attribute එක clear කර නැවත delete කරන custom error handler (`onexc`/`onerror`) එකක් එක් කරන ලදී.
- **තත්ත්වය:** ✅ විසඳා ඇත (Resolved).

#### 🔴 Issue 3: Duplicate & Corrupted Code in `repositories.py` (`UnboundLocalError`)
- **ගැටළුව:** Copilot මඟින් කලින් code generate කිරීමේදී `backend/app/api/repositories.py` ගොනුවේ අගට duplicate endpoints සහ function එකක් මැදට imports paste වී තිබූ නිසා `UnboundLocalError: Symbol` දෝෂය පැමිණ `/graph` endpoint එක fail විය.
- **විසඳුම:** ගොනුවේ අග තිබූ අනවශ්‍ය duplicate code පේළි 117ක් සම්පූර්ණයෙන්ම ඉවත් කර clean කරන ලදී.
- **තත්ත්වය:** ✅ විසඳා ඇත (Resolved).

#### 🔴 Issue 4: Python & JS Import Resolution Failure (Total Dependencies was 0)
- **ගැටළුව:**
  1. Python AST parsing වලදී `node.level` නොසලකා හැර තිබූ නිසා relative imports (`from .core import ...`) සාමාන්‍ය imports ලෙස වැරදියට parse වීම.
  2. `_resolve_import` මඟින් `from databases.core import Database` වැනි imports වලදී `Database.py` සෙවුවද, එය `databases/core.py` තුළ ඇති Symbol එකක් බව හඳුනා නොගැනීම.
  3. Windows path slashes (`\`) සහ POSIX slashes (`/`) අතර නොගැලපීම නිසා `file_map` එකේ file එක match නොවීම.
- **විසඳුම:**
  - `python_adapter.py` හි `node.level` සහ `imported_name` නිවැරදිව capture කරන ලදී.
  - `service.py` හි hierarchical module resolution එක් කර Windows/POSIX path normalization සිදු කරන ලදී.
  - Target file එකේ අදාළ Symbol (e.g. `Database` class) එක සොයා `DependencyEdge` එකට direct link කරන ලදී.
- **තත්ත්වය:** ✅ විසඳා ඇත (Resolved - Edges 0 සිට 70 දක්වා සාර්ථකව උත්පාදනය විය).

#### 🔴 Issue 5: Pydantic Validation Error for `created_at`
- **ගැටළුව:** `DependencyEdgeResponse` schema හි `created_at` field එක required ලෙස තිබුණද graph response එකේදී එය pass නොවී තිබීම නිසා 500 error එකක් පැමිණීම.
- **විසඳුම:** `schemas/repository.py` හි `created_at: Optional[datetime] = None` සකසා, API endpoint එකෙන් `e.created_at` නිවැරදිව pass කරන ලදී.
- **තත්ත්වය:** ✅ විසඳා ඇත (Resolved).

---

## 📌 වත්මන් තත්ත්වය (Final Milestone Status)
- **RepoLens Roadmap හි සියලුම අදියර (Phases 3.5, 4, 5, 6, සහ 7) 100% ක් සම්පූර්ණයි!**
- ව්‍යාපෘතිය [https://github.com/Ravindu08/Repolens](https://github.com/Ravindu08/Repolens) වෙත සාර්ථකව push කර ඇත.
