# Fakhir Academy

Premium academy management system with admin, teacher and student roles.

The backend is a **FastAPI** application. It serves the web UI and the JSON API from one server.

## FastAPI system

| Item | Location |
| --- | --- |
| FastAPI app | `backend/app.py` |
| Root entrypoint | `main.py` |
| Auth and JWT | `backend/auth.py` |
| SQLite database | `backend/database.py` |
| Seed data | `backend/seed.py` |
| Interactive docs | http://127.0.0.1:8000/docs |
| ReDoc | http://127.0.0.1:8000/redoc |
| Health check | http://127.0.0.1:8000/api/health |
| API index | http://127.0.0.1:8000/api |

## Run locally

```powershell
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000
```

Or:

```powershell
python main.py
```

Open http://127.0.0.1:8000/login

## Demo accounts

- Admin: `admin` / `Admin@123`
- Teacher: `ayesha` / `Teacher@123`
- Student: `ahmedkhan` / `Student@123`

The SQLite database is created automatically at `data/academy.db` on first start.

## Main API routes

- `POST /api/auth/login` `POST /api/auth/register` `GET /api/auth/me`
- `GET /api/dashboard` `GET /api/students` `GET /api/teachers` `GET /api/courses`
- `GET /api/attendance/roster` `POST /api/attendance`
- `GET /api/fees` `POST /api/fees/pay` `GET /api/reports`
- `GET /api/settings` `GET /api/notifications`
