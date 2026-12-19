# TaskFlow

A task board with a React (Vite) frontend and a FastAPI + SQLite backend.

```
taskflow/
├── backend/    FastAPI app (main.py), SQLite storage
└── frontend/   React + Vite UI
```

## Run it

Backend (http://localhost:8000, docs at /docs):

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r ../requirements.txt
uvicorn main:app --reload
```

Frontend (http://localhost:5173):

```bash
cd frontend
npm install
npm run dev
```

Vite proxies `/api` to the backend, so no extra config is needed.

## API

| Method | Path | Purpose |
|--------|------|---------|
| GET | /api/tasks?status=todo | List tasks, optionally by status |
| POST | /api/tasks | Create a task |
| PATCH | /api/tasks/{id} | Update title, notes, priority or status |
| DELETE | /api/tasks/{id} | Delete a task |

Set `TASKFLOW_DB` to change the SQLite file location.
