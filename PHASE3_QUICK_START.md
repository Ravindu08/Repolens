# Phase 3 Quick Start Guide

## Prerequisites Setup

### 1. Verify Python Environment
```bash
cd backend
python --version  # Should be 3.9+
```

### 2. Verify Dependencies
```bash
# All required packages should be installed
pip list | grep -E "fastapi|sqlalchemy|psycopg|alembic|pydantic"
```

Output should show:
- fastapi >= 0.115
- uvicorn >= 0.30
- sqlalchemy >= 2.0
- psycopg >= 3.2
- alembic >= 1.13
- pydantic >= 2.4

### 3. Start PostgreSQL
```bash
cd ..  # Go to repo root
docker-compose up -d
```

Verify:
```bash
docker-compose ps
# Should show: repolens_db running on port 5432
```

### 4. Apply Database Migrations
```bash
cd backend
alembic upgrade head
```

Expected output:
```
INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.
INFO  [alembic.runtime.migration] Will assume transactional DDL.
INFO  [alembic.migration] Running upgrade 001_initial_schema -> 002_add_scan_statistics
```

---

## Starting the Server

```bash
cd backend
uvicorn app.main:app --reload
```

Server should start on `http://localhost:8000`

Verify with:
```bash
curl http://localhost:8000/health
# Response: {"status":"ok"}
```

API Documentation available at:
- `http://localhost:8000/docs` (Swagger UI)
- `http://localhost:8000/redoc` (ReDoc)

---

## Running Your First Scan

### Option 1: Using cURL (Simple)

**Step 1: Create Repository**
```bash
curl -X POST http://localhost:8000/repositories \
  -H "Content-Type: application/json" \
  -d '{
    "github_url": "https://github.com/pallets/flask",
    "description": "Flask web framework"
  }'
```

Note the `id` from response (e.g., 1)

**Step 2: Trigger Scan**
```bash
curl -X POST http://localhost:8000/repositories/1/scan \
  -H "Content-Type: application/json" \
  -d '{}'
```

Wait 2-5 minutes for completion. Response includes:
- `status`: "completed" or "failed"
- `total_files`: Number of files analyzed
- `total_symbols`: Symbols extracted
- `total_dependencies`: Dependency relationships found
- `languages_detected`: Languages found in repo

**Step 3: View Results**
```bash
# List files
curl http://localhost:8000/repositories/1/files

# List symbols
curl http://localhost:8000/repositories/1/symbols

# Get dependency graph (JSON)
curl http://localhost:8000/repositories/1/graph
```

### Option 2: Using Python Script

Save as `test_scan.py`:

```python
import requests
import time
import json

BASE_URL = "http://localhost:8000"

# 1. Create repository
print("Creating repository...")
repo_response = requests.post(
    f"{BASE_URL}/repositories",
    json={
        "github_url": "https://github.com/pallets/flask",
        "description": "Flask web framework"
    }
)
repo = repo_response.json()
repo_id = repo["id"]
print(f"✓ Repository created with ID: {repo_id}")

# 2. Trigger scan
print("\nTriggering scan (this may take 2-5 minutes)...")
scan_response = requests.post(
    f"{BASE_URL}/repositories/{repo_id}/scan",
    json={}
)
scan = scan_response.json()
print(f"✓ Scan completed with status: {scan['status']}")

# 3. Display statistics
print(f"\nScan Statistics:")
print(f"  Total Files:         {scan['total_files']}")
print(f"  Analyzed Files:      {scan['analyzed_files']}")
print(f"  Skipped Files:       {scan['skipped_files']}")
print(f"  Total Symbols:       {scan['total_symbols']}")
print(f"  Total Dependencies:  {scan['total_dependencies']}")
print(f"  Languages Detected:  {scan['languages_detected']}")

# 4. Get files
print(f"\nFetching files...")
files_response = requests.get(f"{BASE_URL}/repositories/{repo_id}/files")
files = files_response.json()
print(f"✓ Found {len(files)} files")
if files:
    print(f"  Sample: {files[0]['path']} ({files[0]['language']})")

# 5. Get symbols
print(f"\nFetching symbols...")
symbols_response = requests.get(f"{BASE_URL}/repositories/{repo_id}/symbols")
symbols = symbols_response.json()
print(f"✓ Found {len(symbols)} symbols")
if symbols:
    print(f"  Sample: {symbols[0]['name']} ({symbols[0]['type']}) at line {symbols[0]['line_start']}")

# 6. Get graph
print(f"\nFetching dependency graph...")
graph_response = requests.get(f"{BASE_URL}/repositories/{repo_id}/graph")
graph = graph_response.json()
print(f"✓ Graph has {len(graph['nodes'])} nodes and {len(graph['edges'])} edges")
```

Run it:
```bash
cd backend
python ../test_scan.py
```

---

## Running Tests

```bash
cd backend

# Run all scan tests
pytest tests/test_scan_execution.py -v

# Run specific test
pytest tests/test_scan_execution.py::TestScanExecution::test_get_files_to_analyze -v

# Run with coverage
pytest tests/test_scan_execution.py --cov=app.services.scan_execution_service --cov-report=html
```

---

## Inspecting the Database

### Using psql

```bash
# Connect to database
psql -h localhost -U repolens -d repolens

# List tables
\dt

# View scan records
SELECT id, status, total_files, total_symbols, languages_detected FROM scans;

# View files from latest scan
SELECT path, language, size FROM files ORDER BY created_at DESC LIMIT 10;

# View symbols
SELECT name, type, line_start FROM symbols ORDER BY created_at DESC LIMIT 10;

# Exit
\q
```

### Using Docker

```bash
# Access container
docker exec -it repolens_db psql -U repolens -d repolens

# Then run SQL commands above
```

---

## Troubleshooting

### Server Won't Start

**Error**: `Address already in use`
```bash
# Kill existing process
lsof -ti:8000 | xargs kill -9
# Or use different port
uvicorn app.main:app --reload --port 8001
```

**Error**: `ModuleNotFoundError`
```bash
# Reinstall dependencies
pip install -r requirements.txt
```

**Error**: `Database connection error`
```bash
# Check PostgreSQL is running
docker-compose ps

# Check connection string in .env
cat .env | grep DATABASE_URL

# Verify credentials
psql -h localhost -U repolens -d repolens
```

### Scan Fails

**Check error message**:
```bash
# Get scan details
curl http://localhost:8000/scans/1

# Look at error_message field in response
```

**Common causes**:
- Network issues (can't reach GitHub)
- Invalid repository URL
- Repository doesn't exist
- GitHub rate limiting

**Solution**:
```bash
# Try with different (smaller) repository
curl -X POST http://localhost:8000/repositories \
  -H "Content-Type: application/json" \
  -d '{
    "github_url": "https://github.com/requests/requests",
    "description": "Python requests library"
  }'
```

### Scan Takes Too Long

**Expected time**: 2-5 minutes for small repo

If taking longer:
- Check system resources (CPU, disk, memory)
- Look for other processes using disk I/O
- Try smaller repository first
- Check internet connection

**Monitor progress**:
```bash
# Watch database grow during scan
watch -n 1 "psql -h localhost -U repolens -d repolens -c \
  'SELECT COUNT(*) as files FROM files; SELECT COUNT(*) as symbols FROM symbols;'"
```

---

## Example Repositories to Test

Small (< 1 min):
- `https://github.com/requests/requests` (HTTP library)
- `https://github.com/django/django` (Web framework)
- `https://github.com/pallets/flask` (Micro framework)

Medium (2-5 min):
- `https://github.com/psf/cpython` (Python interpreter)
- `https://github.com/nodejs/node` (Node.js)
- `https://github.com/facebook/react` (React library)

Large (5+ min):
- `https://github.com/torvalds/linux` (Linux kernel)
- `https://github.com/kubernetes/kubernetes` (Kubernetes)

---

## Verifying Implementation

Checklist of what should work:

- [ ] PostgreSQL running
- [ ] Server starts on port 8000
- [ ] `/health` endpoint responds
- [ ] Swagger UI available at `/docs`
- [ ] Can create repository via API
- [ ] Can trigger scan via API
- [ ] Scan completes with statistics
- [ ] Files appear in database
- [ ] Symbols appear in database
- [ ] Dependency graph endpoint returns data
- [ ] Can list repositories, scans, files, symbols
- [ ] Tests pass with `pytest`

---

## Performance Metrics

After running a scan, you should see:

**Small Repository (< 100 files)**
- Duration: 30 seconds - 2 minutes
- Files analyzed: 50-200
- Symbols: 200-500
- Dependencies: 100-300

**Medium Repository (100-500 files)**
- Duration: 2-5 minutes
- Files analyzed: 100-400
- Symbols: 500-2000
- Dependencies: 500-2000

**Large Repository (500+ files)**
- Duration: 5-15+ minutes
- Files analyzed: 400+
- Symbols: 2000+
- Dependencies: 2000+

---

## Next Steps

Once Phase 3 is validated:

1. **Phase 4**: Add frontend for visualization
2. **Phase 5**: Implement impact analysis algorithm
3. **Phase 6**: Add GitHub OAuth integration
4. **Phase 7**: Async processing with Celery

---

## Support

### Check Status
```bash
# Health check
curl http://localhost:8000/health

# API docs
curl http://localhost:8000/openapi.json | jq

# Database status
docker-compose ps

# View logs
docker-compose logs -f
```

### View Logs
```bash
# Server logs (if running with --reload)
# Appears in terminal

# Database logs
docker-compose logs db

# Docker logs
docker logs repolens_db
```

### Get Help
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- Check `PHASE3_COMPLETION_REPORT.md` for detailed docs
