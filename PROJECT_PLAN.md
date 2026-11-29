# RepoLens — Project Execution Plan

> **Core Vision**: AI-Powered Repository Intelligence and Change Impact Analysis Platform.  
> **Philosophy**: Deterministic code & graph analysis is the single source of truth. AI is strictly an explanation layer on top.

---

## 🎯 High-Level Roadmap

```
[ Phase 3.5: Real-World Validation ] ──► [ Phase 4: Change Impact Analysis Engine ]
                                                         │
[ Phase 6: Interactive Dashboard ]  ◄── [ Phase 5: Risk Scoring Algorithm ]
               │
               ▼
[ Phase 7: AI Explanation Layer ]
```

---

## 📋 Phase-by-Phase Plan

### Phase 3.5: Real-World Scan Validation (Completed ✅)
- [x] **Step 1: Database Setup & Migration**
  - SQLite database (`repolens.db`) සාර්ථකව configure කර connection එක ලබා දීම.
  - Tables (repositories, scans, files, symbols, dependency_edges) සාර්ථකව create කිරීම.
- [x] **Step 2: Real Repository Ingestion & Scan**
  - සැබෑ public GitHub repositories (`Spoon-Knife`, `cookie-parser`, `encode/databases`) scan කර pipeline එක run කිරීම.
  - Windows read-only git deletion bug එක සහ path normalization නිරාකරණය කිරීම.
- [x] **Step 3: Verification & Integrity Check**
  - Files (24), Symbols (350), සහ Dependency Edges (70) සාර්ථකව DB එකට ගබඩා වීම.
  - `GET /repositories/{id}/graph` API එකෙන් Nodes සහ Edges නිවැරදිව ලැබෙන බව තහවුරු කිරීම.
  - Import resolution bug එක විසඳා real code symbols (e.g. `Database` class in `databases/core.py`) සම්බන්ධ කිරීම.

---

### Phase 4: Change Impact Analysis Engine (Completed ✅)
- [x] **Step 1: Dependency Graph Traversal Algorithm**
  - Symbol එකක් (Function/Class/Method) හෝ File එකක් වෙනස් වූ විට (Target), reverse dependency edges ඔස්සේ downstream dependents සොයා යන BFS traversal engine එකක් [service.py](file:///c:/Users/Dell/Desktop/Projects/Repo Lens/backend/app/analysis/impact_analysis/service.py) තුළ ලිවීම.
  - Circular dependency detection (`visited` set) සහ Direct vs Indirect (transitive) dependents වර්ගීකරණය කිරීම.
- [x] **Step 2: Metric Calculations**
  - **Depth**: Impact එක ගමන් කරන උපරිම පියවර ගණන (Max depth reached).
  - **Fan-out**: Target එක මත සෘජුව යැපෙන components ගණන (Direct dependents count).
  - **Path Tracking**: `Database -> AiopgBackend` ආදී වශයෙන් බලපෑම ගමන් කළ සම්පූර්ණ මාර්ගය (Dependency path & reasons).
- [x] **Step 3: API Endpoint Implementation**
  - `POST /repositories/{id}/impact-analysis` (Input: `symbol_id`, `file_id`, හෝ `file_path`, `max_depth`).
  - Unit tests 4ක් ([test_impact_analysis.py](file:///c:/Users/Dell/Desktop/Projects/Repo Lens/backend/tests/test_impact_analysis.py)) සාර්ථකව pass වීම සහ සැබෑ repo (`encode/databases`) මත test කර තහවුරු කරගැනීම.

---

### Phase 5: Deterministic Risk Scoring (Completed ✅)
- [x] **Step 1: Risk Heuristics & Weights**
  - Fan-out metric (30%), Cross-file blast radius (25%), Cascade depth (20%), Critical/Sensitive module keywords (15%), සහ Component structural weight (10%) මත පදනම් වූ විනිවිද පෙනෙන formula එකක් [service.py](file:///c:/Users/Dell/Desktop/Projects/Repo Lens/backend/app/analysis/risk_scoring/service.py) තුළ සකස් කිරීම.
- [x] **Step 2: Risk Classification & Explainability**
  - **Risk Score (0 - 100)** සහ **Risk Levels (LOW, MEDIUM, HIGH, CRITICAL)** ගණනය කිරීම.
  - සංවර්ධකයාට පැහැදිලි හේතු (**Risk Factors**) සහ ක්‍රියාමාර්ග (**Recommended Actions**) ස්වයංක්‍රීයව උත්පාදනය කර Impact Analysis response එක සමඟ ලබා දීම.
  - Unit tests 3ක් ([test_risk_scoring.py](file:///c:/Users/Dell/Desktop/Projects/Repo Lens/backend/tests/test_risk_scoring.py)) සාර්ථකව pass වීම සහ සැබෑ `Database` class symbol එක සඳහා Risk Score 87 (CRITICAL) ලෙස තහවුරු කරගැනීම.

---

### Phase 6: React Dashboard & Graph Visualization (Completed ✅)
- [x] **Step 1: Repository Management UI**
  - GitHub URL ලබා දී repo එකක් clone/scan කරගන්නා Ingest Modal එක සහ Header switcher එක සෑදීම.
  - Scans statistics (analyzed files, extracted symbols, dependency edges) පෙන්වන Stats Cards තැනීම.
- [x] **Step 2: Interactive Dependency Graph Explorer**
  - Dependency Graph Nodes සහ Edges ගවේෂණය කළ හැකි Explorer එකක් ([GraphView.tsx](file:///c:/Users/Dell/Desktop/Projects/Repo Lens/frontend/src/components/GraphView.tsx)) සෑදීම.
  - Node එකක් click කළ විට කෙලින්ම Impact Analysis tab එකට switch වී simulation එක run වීමට link කිරීම.
- [x] **Step 3: Change Impact & Risk Scoring UI**
  - සංවර්ධකයාට Symbol එකක් හෝ File එකක් තෝරා change impact එක simulate කළ හැකි Hero UI එක ([ImpactAnalysisView.tsx](file:///c:/Users/Dell/Desktop/Projects/Repo Lens/frontend/src/components/ImpactAnalysisView.tsx)) ගොඩනැගීම.
  - 0 - 100 Risk Score Meter, CRITICAL/HIGH/MEDIUM/LOW badges, Risk Factors, Recommended Actions, සහ Downstream affected components table එක (Evidence paths සමඟ) පෙන්වීම.

---

### Phase 7: AI Explanation Layer (Completed ✅)
- [x] **Step 1: Grounded Prompt & Context Engineering**
  - Graph traversal facts (target, direct/indirect dependents, depth, affected files, risk score) පමණක් input context එක ලෙස ලබා ගන්නා [AIExplanationService](file:///c:/Users/Dell/Desktop/Projects/Repo Lens/backend/app/analysis/ai_explanation/service.py) ගොඩනැගීම.
  - "AI is strictly an explanation layer, NOT the source of truth" යන ඉංජිනේරු ප්‍රතිපත්තිය 100% ක් සුරැකීම (Zero hallucinated dependencies).
- [x] **Step 2: Natural Language Architectural Insights**
  - **Executive Summary**: වෙනස්කමේ සමස්ත බලපෑම සංක්ෂිප්තව පැහැදිලි කිරීම.
  - **Architectural Context**: Downstream consumers (`AiopgBackend`, `MySQLBackend`, etc.) වෙත බලපෑම ගමන් කරන ආකාරය පැහැදිලි කිරීම.
  - **Mitigation Plan**: සංවර්ධකයා merge කිරීමට පෙර ගත යුතු ක්‍රියාමාර්ග (PR review, backward compatibility, testing) ලබා දීම.
  - Live Gemini / OpenAI API integration සඳහා සූදානම් කර ඇති අතර, API key එකක් නැතිවුවද graceful fallback මඟින් instant insights ලබා දීමට සකස් කිරීම.
  - Frontend [ImpactAnalysisView.tsx](file:///c:/Users/Dell/Desktop/Projects/Repo Lens/frontend/src/components/ImpactAnalysisView.tsx) හි AI Architectural Insights Card එක visual කිරීම.
