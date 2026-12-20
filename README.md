# Fakhir Academy

Premium academy management system with admin, teacher and student roles.

## Run locally

```powershell
python -m pip install -r requirements.txt
python -m uvicorn backend.app:app --reload --port 8000
```

Open http://127.0.0.1:8000/login

## Demo accounts

- Admin: `admin` / `Admin@123`
- Teacher: `ayesha` / `Teacher@123`
- Student: `ahmedkhan` / `Student@123`

The SQLite database is created automatically at `data/academy.db` on first start.
