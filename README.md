# WorkTrack — Backend API

> **Employee Work From Home Attendance Tracking System**  
> Built with FastAPI · PostgreSQL · SQLAlchemy · JWT

---

## 📁 Folder Structure

```
WorkTrack/
├── frontend/              ← React app (separate project)
└── backend/               ← This project
    ├── main.py            ← FastAPI app, middleware, router mounts
    ├── requirements.txt
    ├── alembic.ini
    ├── .env.example       ← Copy → .env and fill in values
    │
    ├── alembic/           ← DB migration support
    │   ├── env.py
    │   ├── script.py.mako
    │   └── versions/
    │
    ├── database/
    │   ├── __init__.py
    │   └── db.py          ← Engine, SessionLocal, get_db()
    │
    ├── models/
    │   ├── __init__.py
    │   └── models.py      ← User, Attendance, Leave ORM tables
    │
    ├── schemas/
    │   ├── __init__.py
    │   └── schemas.py     ← Pydantic request/response schemas
    │
    ├── routes/
    │   ├── __init__.py
    │   ├── auth.py        ← /register, /login
    │   ├── attendance.py  ← /check-in, /check-out, /attendance/*
    │   └── leave.py       ← /leave/*
    │
    └── utils/
        ├── __init__.py
        ├── security.py    ← bcrypt + JWT helpers
        ├── dependencies.py← get_current_user, require_admin
        └── scheduler.py   ← auto-absent background job
```

---

## ⚙️ Setup

### 1. Create & activate a virtual environment
```bash
cd WorkTrack/backend
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Create the PostgreSQL database
```sql
CREATE DATABASE employee_attendance_db;
```

### 4. Configure environment
```bash
cp .env.example .env
# Edit .env — set DATABASE_URL and SECRET_KEY
```

### 5. Run database migrations (first time)
```bash
alembic revision --autogenerate -m "initial"
alembic upgrade head
```
> Or just start the server — `Base.metadata.create_all()` runs on startup.

### 6. Start the server
```bash
uvicorn main:app --reload --port 8000
```

Open **http://localhost:8000/docs** for the interactive Swagger UI.

---

## 🔐 Authentication

All protected routes require:
```
Authorization: Bearer <token>
```

| Route | Method | Auth Required | Role |
|-------|--------|--------------|------|
| `/register` | POST | No | — |
| `/login` | POST | No | — |
| `/check-in` | POST | Yes | Employee |
| `/check-out` | POST | Yes | Employee |
| `/attendance/today` | GET | Yes | Employee |
| `/attendance/monthly-summary` | GET | Yes | Employee |
| `/leave/apply` | POST | Yes | Employee |
| `/leave/status` | GET | Yes | Employee |
| `/leave/approve` | PUT | Yes | **Admin** |
| `/leave/all` | GET | Yes | **Admin** |

---

## 📋 API Reference

### POST `/register`
```json
{
  "name": "Alice",
  "email": "alice@company.com",
  "password": "secret123",
  "role": "employee"
}
```

### POST `/login`
```json
{ "email": "alice@company.com", "password": "secret123" }
```
Returns: `{ "access_token": "...", "token_type": "bearer", "role": "employee", "name": "Alice" }`

### POST `/check-in`
No body required. Uses JWT to identify the employee.

### POST `/check-out`
No body required. Calculates hours and sets Present / Half Day status.

### GET `/attendance/monthly-summary?month=6&year=2025`
```json
{
  "month": 6, "year": 2025,
  "total_present_days": 18,
  "total_half_days": 2,
  "total_absent_days": 1,
  "total_leave_days": 2,
  "total_holidays": 8
}
```

### POST `/leave/apply`
```json
{
  "leave_type": "Sick",
  "from_date": "2025-07-10",
  "to_date": "2025-07-11",
  "reason": "Fever"
}
```

### PUT `/leave/approve` _(Admin only)_
```json
{ "leave_id": 3, "status": "Approved" }
```

---

## 🤖 Auto-Absent Job

`utils/scheduler.py` contains `mark_absent_for_yesterday()`.  
Schedule it via a cron job or APScheduler:

```bash
# Example cron — runs every day at 00:05
5 0 * * * cd /path/to/backend && venv/bin/python -c "from utils.scheduler import mark_absent_for_yesterday; mark_absent_for_yesterday()"
```

---

## 🌐 CORS

The API allows requests from:
- `http://localhost:3000` (Create React App)
- `http://localhost:5173` (Vite)

Edit `main.py → CORSMiddleware` to add your production domain.
