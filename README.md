# Koorii Koorii

## Project structure

- `frontend/` — React, Vite, TypeScript, and Tailwind CSS
- `backend/` — Python and Flask API
- `koorii_core.py` — existing shared Python curriculum engine

The existing `Koorii-Koorii.py` and `Offical Assignment.py` files are not used by the web application.

## Run locally

Create a working virtual environment in a terminal opened at the project root:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
```

Start Flask:

```Backend
cd "D:\Norton\AI\AI_Assignment(Calculation Game)\backend"
python backend\app.py
python app.py
```

In a second terminal, start Vite:

```Frontend
cd frontend
npm install
npm run dev
```

Open the Vite URL shown in the terminal (normally `http://localhost:5173`). Vite proxies `/api` requests to Flask at `http://127.0.0.1:5000`.

## Accounts

Users must sign up or sign in before accessing the exercises. Accounts are stored in `koorii_accounts.sqlite3`, passwords are hashed, and Flask session cookies are HttpOnly/SameSite.

For a real deployment, set a strong Flask secret:

```powershell
$env:KOORII_SECRET_KEY="replace-with-a-long-random-secret"
python backend\app.py
```

If PowerShell blocks virtual-environment activation, run `Set-ExecutionPolicy -Scope Process Bypass` first or skip activation and use `.\.venv\Scripts\python.exe backend\app.py`.
