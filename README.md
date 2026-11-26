# AccessBridge

**Removing barriers. Unlocking opportunities.**

A Kenya-first prototype for Track 2: Legal, Regulatory & Financial Access.

## Features
- Dashboard with checklist progress
- WorkAccess, EmployerConnect and FinanceAccess modules
- Access Readiness Navigator (rule-based action guidance; no AI API required)
- Official Kenya resource links
- FastAPI backend and SQLite persistence
- Profile and task progress saved locally

## Run locally (Windows PowerShell)

1. Open this folder in VS Code.
2. Open Terminal → New Terminal.
3. Create and activate a virtual environment:

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

4. Install dependencies:

```powershell
python -m pip install -r backend/requirements.txt
```

5. Start the application from the project root:

```powershell
python -m uvicorn backend.main:app --reload
```

6. Open http://127.0.0.1:8000

API documentation: http://127.0.0.1:8000/docs

## Important limitations
This is a demonstration prototype, not a legal, immigration, employment or financial adviser. It does not determine eligibility, grant permits, approve accounts or guarantee employment. Requirements change; verify directly with official authorities and regulated providers. Do not enter or upload passport numbers, refugee ID numbers, bank details or identity documents. Data is stored locally in `accessbridge.db`.
