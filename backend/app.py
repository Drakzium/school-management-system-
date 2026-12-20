from __future__ import annotations

import csv
import io
import os
import re
import secrets
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, EmailStr, Field

from .auth import (
    COOKIE_NAME,
    create_token,
    get_current_user,
    hash_password,
    log_activity,
    notify,
    public_user,
    require_roles,
    verify_password,
)
from .database import db, row_to_dict, rows_to_list
from .seed import seed_if_empty

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FRONTEND = os.path.join(ROOT, "frontend")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    seed_if_empty()
    yield


app = FastAPI(
    title="Fakhir Academy API",
    description="FastAPI backend for Fakhir Academy: auth, students, teachers, courses, attendance, fees and reports.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:8000",
        "http://localhost:8000",
        "http://127.0.0.1:5500",
        "http://localhost:5500",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException):
    message = exc.detail if isinstance(exc.detail, str) else "Request failed"
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "message": message, "detail": exc.detail},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"success": False, "message": "Validation failed", "detail": exc.errors()},
    )


def ok(data: Any = None, message: str = "OK") -> dict:
    return {"success": True, "message": message, "data": data}


def fail(message: str, status: int = 400) -> None:
    raise HTTPException(status_code=status, detail=message)


def paginate(page: int, page_size: int) -> tuple[int, int]:
    page = max(page, 1)
    page_size = min(max(page_size, 1), 100)
    return page, page_size


def teacher_record(conn, user: dict) -> dict | None:
    return row_to_dict(conn.execute("SELECT * FROM teachers WHERE user_id = ?", (user["id"],)).fetchone())


def student_record(conn, user: dict) -> dict | None:
    return row_to_dict(conn.execute("SELECT * FROM students WHERE user_id = ?", (user["id"],)).fetchone())


def assigned_course_ids(conn, user: dict) -> list[int]:
    if user["role"] == "admin":
        return [r["id"] for r in conn.execute("SELECT id FROM courses").fetchall()]
    if user["role"] == "teacher":
        teacher = teacher_record(conn, user)
        if not teacher:
            return []
        return [r["id"] for r in conn.execute("SELECT id FROM courses WHERE teacher_id = ?", (teacher["id"],)).fetchall()]
    student = student_record(conn, user)
    if not student:
        return []
    return [
        r["course_id"]
        for r in conn.execute(
            "SELECT course_id FROM enrollments WHERE student_id = ? AND status = 'enrolled'",
            (student["id"],),
        ).fetchall()
    ]


def fee_status(amount: float, paid: float) -> str:
    if paid <= 0:
        return "unpaid"
    if paid + 0.001 >= amount:
        return "paid"
    return "partial"


def next_code(conn, table: str, column: str, prefix: str) -> str:
    row = conn.execute(f"SELECT {column} AS code FROM {table} ORDER BY id DESC LIMIT 1").fetchone()
    n = 1
    if row and row["code"]:
        match = re.search(r"(\d+)$", row["code"])
        if match:
            n = int(match.group(1)) + 1
    return f"{prefix}-{n:04d}"


class LoginIn(BaseModel):
    identifier: str
    password: str
    remember: bool = False


class RegisterIn(BaseModel):
    full_name: str = Field(min_length=2)
    email: EmailStr
    phone: str = Field(min_length=7)
    password: str = Field(min_length=8)
    confirm_password: str
    course_id: int


class ForgotIn(BaseModel):
    email: EmailStr


class ResetIn(BaseModel):
    token: str
    password: str = Field(min_length=8)
    confirm_password: str


class PasswordChangeIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8)
    confirm_password: str


class StudentIn(BaseModel):
    full_name: str = Field(min_length=2)
    email: EmailStr
    phone: str = Field(min_length=7)
    course_id: int | None = None
    status: str = "active"
    password: str | None = None


class TeacherIn(BaseModel):
    full_name: str = Field(min_length=2)
    email: EmailStr
    phone: str = Field(min_length=7)
    qualification: str = ""
    course_ids: list[int] = []
    status: str = "active"
    password: str | None = None


class CourseIn(BaseModel):
    name: str = Field(min_length=2)
    description: str = ""
    fee: float = Field(ge=0)
    duration: str = ""
    teacher_id: int | None = None
    max_students: int = Field(default=40, ge=1)
    status: str = "active"


class AttendanceMark(BaseModel):
    student_id: int
    status: str


class AttendanceSaveIn(BaseModel):
    course_id: int
    date: str
    records: list[AttendanceMark]


class PaymentIn(BaseModel):
    fee_id: int
    amount: float = Field(gt=0)
    method: str = "cash"


class SettingsIn(BaseModel):
    academy_name: str | None = None
    tagline: str | None = None
    email: str | None = None
    phone: str | None = None
    address: str | None = None
    logo: str | None = None
    theme: str | None = None
    notify_email: str | None = None
    notify_attendance: str | None = None
    notify_fees: str | None = None


class ProfileIn(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    email: EmailStr | None = None


class UserAdminIn(BaseModel):
    is_active: bool | None = None
    role: str | None = None


def set_session(response: Response, token: str, remember: bool) -> None:
    response.set_cookie(
        COOKIE_NAME,
        token,
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 24 * (14 if remember else 1),
        path="/",
    )


@app.get("/api/health")
def health():
    return ok(
        {
            "status": "ok",
            "framework": "FastAPI",
            "service": "Fakhir Academy API",
            "docs": "/docs",
        },
        "FastAPI is running",
    )


@app.get("/api")
def api_index():
    return ok(
        {
            "name": "Fakhir Academy API",
            "framework": "FastAPI",
            "version": "1.0.0",
            "docs": "/docs",
            "redoc": "/redoc",
            "openapi": "/openapi.json",
            "health": "/api/health",
            "modules": [
                "auth",
                "dashboard",
                "students",
                "teachers",
                "courses",
                "attendance",
                "fees",
                "reports",
                "settings",
                "notifications",
            ],
        }
    )


@app.post("/api/auth/login")
def login(payload: LoginIn, response: Response):
    ident = payload.identifier.strip()
    with db() as conn:
        user = row_to_dict(
            conn.execute(
                "SELECT * FROM users WHERE lower(email) = lower(?) OR lower(username) = lower(?)",
                (ident, ident),
            ).fetchone()
        )
        if not user or not verify_password(payload.password, user["password_hash"]):
            fail("Invalid email/username or password.", 401)
        if not user["is_active"]:
            fail("This account is inactive.", 403)
        token = create_token(user, payload.remember)
        set_session(response, token, payload.remember)
        log_activity(conn, user["id"], "auth", f"{user['full_name']} signed in")
        return ok({"token": token, "user": public_user(user)}, "Login successful")


@app.post("/api/auth/register")
def register(payload: RegisterIn, response: Response):
    if payload.password != payload.confirm_password:
        fail("Passwords do not match.")
    with db() as conn:
        if conn.execute("SELECT id FROM users WHERE lower(email) = lower(?)", (payload.email,)).fetchone():
            fail("An account with this email already exists.")
        course = row_to_dict(conn.execute("SELECT * FROM courses WHERE id = ? AND status = 'active'", (payload.course_id,)).fetchone())
        if not course:
            fail("Selected course is not available.")
        enrolled = conn.execute(
            "SELECT COUNT(*) AS c FROM enrollments WHERE course_id = ? AND status = 'enrolled'",
            (payload.course_id,),
        ).fetchone()["c"]
        if enrolled >= course["max_students"]:
            fail("This course is full.")
        username = payload.email.split("@")[0].replace(".", "")[:24] or f"student{secrets.token_hex(3)}"
        base = username
        i = 1
        while conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone():
            username = f"{base}{i}"
            i += 1
        conn.execute(
            """INSERT INTO users (username, email, password_hash, role, full_name, phone, avatar)
               VALUES (?, ?, ?, 'student', ?, ?, ?)""",
            (username, payload.email.lower(), hash_password(payload.password), payload.full_name.strip(), payload.phone, "/assets/student-avatar.png"),
        )
        user_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
        student_code = next_code(conn, "students", "student_code", "STU")
        conn.execute(
            """INSERT INTO students (user_id, student_code, full_name, email, phone, status, enrolled_at)
               VALUES (?, ?, ?, ?, ?, 'active', ?)""",
            (user_id, student_code, payload.full_name.strip(), payload.email.lower(), payload.phone, date.today().isoformat()),
        )
        student_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
        conn.execute(
            "INSERT INTO enrollments (student_id, course_id, status) VALUES (?, ?, 'enrolled')",
            (student_id, payload.course_id),
        )
        conn.execute(
            """INSERT INTO fees (student_id, course_id, amount, paid_amount, status, due_date)
               VALUES (?, ?, ?, 0, 'unpaid', ?)""",
            (student_id, payload.course_id, course["fee"], (date.today() + timedelta(days=14)).isoformat()),
        )
        user = row_to_dict(conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone())
        log_activity(conn, user_id, "student", f"New student enrolled: {payload.full_name.strip()}")
        notify(conn, user_id, "Registration complete", f"Welcome to Fakhir Academy. You are enrolled in {course['name']}.", "success")
        token = create_token(user, False)
        set_session(response, token, False)
        return ok({"token": token, "user": public_user(user)}, "Registration successful")


@app.post("/api/auth/logout")
def logout(response: Response, user: dict = Depends(get_current_user)):
    response.delete_cookie(COOKIE_NAME, path="/")
    return ok(message="Logged out")


@app.get("/api/auth/me")
def me(user: dict = Depends(get_current_user)):
    with db() as conn:
        extra = {}
        if user["role"] == "student":
            extra["student"] = student_record(conn, user)
        if user["role"] == "teacher":
            extra["teacher"] = teacher_record(conn, user)
        return ok({"user": public_user(user), **extra})


@app.post("/api/auth/forgot")
def forgot(payload: ForgotIn):
    with db() as conn:
        user = row_to_dict(conn.execute("SELECT * FROM users WHERE lower(email) = lower(?)", (payload.email,)).fetchone())
        if not user:
            return ok({"reset_token": None}, "If the account exists, a reset token has been created.")
        token = secrets.token_urlsafe(24)
        expires = (datetime.utcnow() + timedelta(hours=2)).isoformat()
        conn.execute(
            "INSERT INTO password_resets (user_id, token, expires_at) VALUES (?, ?, ?)",
            (user["id"], token, expires),
        )
        return ok({"reset_token": token}, "Reset token created. Use it to set a new password.")


@app.post("/api/auth/reset")
def reset_password(payload: ResetIn):
    if payload.password != payload.confirm_password:
        fail("Passwords do not match.")
    with db() as conn:
        row = row_to_dict(conn.execute("SELECT * FROM password_resets WHERE token = ? AND used = 0", (payload.token,)).fetchone())
        if not row or row["expires_at"] < datetime.utcnow().isoformat():
            fail("Reset token is invalid or expired.")
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(payload.password), row["user_id"]))
        conn.execute("UPDATE password_resets SET used = 1 WHERE id = ?", (row["id"],))
        return ok(message="Password updated. You can log in now.")


@app.post("/api/auth/change-password")
def change_password(payload: PasswordChangeIn, user: dict = Depends(get_current_user)):
    if payload.new_password != payload.confirm_password:
        fail("Passwords do not match.")
    if not verify_password(payload.current_password, user["password_hash"]):
        fail("Current password is incorrect.", 401)
    with db() as conn:
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(payload.new_password), user["id"]))
        return ok(message="Password changed successfully.")


@app.put("/api/auth/profile")
def update_profile(payload: ProfileIn, user: dict = Depends(get_current_user)):
    with db() as conn:
        full_name = payload.full_name or user["full_name"]
        phone = payload.phone if payload.phone is not None else user["phone"]
        email = str(payload.email).lower() if payload.email else user["email"]
        if email != user["email"] and conn.execute("SELECT id FROM users WHERE lower(email) = lower(?) AND id != ?", (email, user["id"])).fetchone():
            fail("Email is already in use.")
        conn.execute("UPDATE users SET full_name = ?, phone = ?, email = ? WHERE id = ?", (full_name, phone, email, user["id"]))
        if user["role"] == "student":
            conn.execute("UPDATE students SET full_name = ?, phone = ?, email = ? WHERE user_id = ?", (full_name, phone, email, user["id"]))
        if user["role"] == "teacher":
            conn.execute("UPDATE teachers SET full_name = ?, phone = ?, email = ? WHERE user_id = ?", (full_name, phone, email, user["id"]))
        updated = row_to_dict(conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone())
        return ok({"user": public_user(updated)}, "Profile updated")


@app.get("/api/public/courses")
def public_courses():
    with db() as conn:
        rows = rows_to_list(conn.execute("SELECT id, name, fee, duration FROM courses WHERE status = 'active' ORDER BY name").fetchall())
        return ok(rows)


def growth(current: int, previous: int) -> float:
    if previous <= 0:
        return 0.0
    return round(((current - previous) / previous) * 100, 1)


@app.get("/api/dashboard")
def dashboard(user: dict = Depends(get_current_user)):
    today = date.today()
    month_ago = (today - timedelta(days=30)).isoformat()
    with db() as conn:
        settings = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM academy_settings").fetchall()}
        if user["role"] == "admin":
            students = conn.execute("SELECT COUNT(*) AS c FROM students WHERE status = 'active'").fetchone()["c"]
            teachers = conn.execute("SELECT COUNT(*) AS c FROM teachers WHERE status = 'active'").fetchone()["c"]
            courses = conn.execute("SELECT COUNT(*) AS c FROM courses WHERE status = 'active'").fetchone()["c"]
            attendance = conn.execute(
                "SELECT COUNT(*) AS c FROM attendance WHERE date = ? AND status IN ('present','late')",
                (today.isoformat(),),
            ).fetchone()["c"]
            prev_students = conn.execute(
                "SELECT COUNT(*) AS c FROM students WHERE enrolled_at < ?",
                (month_ago,),
            ).fetchone()["c"]
            prev_teachers = conn.execute(
                "SELECT COUNT(*) AS c FROM teachers WHERE joined_at < ?",
                (month_ago,),
            ).fetchone()["c"]
            prev_courses = conn.execute(
                "SELECT COUNT(*) AS c FROM courses WHERE date(created_at) < ?",
                (month_ago,),
            ).fetchone()["c"]
            prev_att = conn.execute(
                "SELECT COUNT(*) AS c FROM attendance WHERE date = ? AND status IN ('present','late')",
                ((today - timedelta(days=7)).isoformat(),),
            ).fetchone()["c"]
            stats = {
                "students": students,
                "teachers": teachers,
                "courses": courses,
                "attendance": attendance,
                "students_growth": growth(students, prev_students),
                "teachers_growth": growth(teachers, prev_teachers),
                "courses_growth": growth(courses, prev_courses),
                "attendance_growth": growth(attendance, prev_att),
            }
        elif user["role"] == "teacher":
            teacher = teacher_record(conn, user)
            course_ids = assigned_course_ids(conn, user)
            students = 0
            if course_ids:
                q = ",".join("?" * len(course_ids))
                students = conn.execute(
                    f"SELECT COUNT(DISTINCT student_id) AS c FROM enrollments WHERE course_id IN ({q}) AND status = 'enrolled'",
                    course_ids,
                ).fetchone()["c"]
            attendance = 0
            if course_ids:
                q = ",".join("?" * len(course_ids))
                attendance = conn.execute(
                    f"SELECT COUNT(*) AS c FROM attendance WHERE date = ? AND course_id IN ({q}) AND status IN ('present','late')",
                    [today.isoformat(), *course_ids],
                ).fetchone()["c"]
            stats = {
                "students": students,
                "teachers": 1 if teacher else 0,
                "courses": len(course_ids),
                "attendance": attendance,
                "students_growth": 0,
                "teachers_growth": 0,
                "courses_growth": 0,
                "attendance_growth": 0,
            }
        else:
            student = student_record(conn, user)
            sid = student["id"] if student else 0
            courses = conn.execute(
                "SELECT COUNT(*) AS c FROM enrollments WHERE student_id = ? AND status = 'enrolled'",
                (sid,),
            ).fetchone()["c"]
            total = conn.execute("SELECT COUNT(*) AS c FROM attendance WHERE student_id = ?", (sid,)).fetchone()["c"]
            present = conn.execute(
                "SELECT COUNT(*) AS c FROM attendance WHERE student_id = ? AND status IN ('present','late')",
                (sid,),
            ).fetchone()["c"]
            unpaid = conn.execute(
                "SELECT COUNT(*) AS c FROM fees WHERE student_id = ? AND status != 'paid'",
                (sid,),
            ).fetchone()["c"]
            stats = {
                "students": 1,
                "teachers": courses,
                "courses": courses,
                "attendance": round((present / total) * 100, 1) if total else 0,
                "students_growth": 0,
                "teachers_growth": 0,
                "courses_growth": 0,
                "attendance_growth": 0,
                "unpaid_fees": unpaid,
                "labels": {
                    "students": "My Profile",
                    "teachers": "Enrolled Courses",
                    "courses": "Active Courses",
                    "attendance": "Attendance %",
                },
            }

        courses = rows_to_list(
            conn.execute(
                """SELECT c.*, t.full_name AS teacher_name,
                          (SELECT COUNT(*) FROM enrollments e WHERE e.course_id = c.id AND e.status = 'enrolled') AS enrolled
                   FROM courses c LEFT JOIN teachers t ON t.id = c.teacher_id
                   WHERE c.status = 'active'
                   ORDER BY CASE c.name
                     WHEN 'Web Development' THEN 1
                     WHEN 'Computer Science' THEN 2
                     WHEN 'Mathematics' THEN 3
                     WHEN 'English' THEN 4
                     ELSE 5 END, c.id LIMIT 4"""
            ).fetchall()
        )
        activity = rows_to_list(
            conn.execute("SELECT * FROM activity_logs ORDER BY id DESC LIMIT 8").fetchall()
        )
        return ok({"stats": stats, "courses": courses, "activity": activity, "settings": settings, "role": user["role"]})


@app.get("/api/dashboard/attendance-chart")
def attendance_chart(period: str = Query("week"), user: dict = Depends(get_current_user)):
    today = date.today()
    if period == "month":
        start = today.replace(day=1)
    elif period == "30d":
        start = today - timedelta(days=29)
    else:
        start = today - timedelta(days=today.weekday())
    days = []
    cursor = start
    while cursor <= today:
        days.append(cursor)
        cursor += timedelta(days=1)
    with db() as conn:
        course_ids = assigned_course_ids(conn, user)
        series = []
        for day in days:
            present = late = absent = 0
            if user["role"] == "student":
                student = student_record(conn, user)
                rows = conn.execute(
                    "SELECT status, COUNT(*) AS c FROM attendance WHERE student_id = ? AND date = ? GROUP BY status",
                    (student["id"], day.isoformat()),
                ).fetchall() if student else []
            elif course_ids:
                q = ",".join("?" * len(course_ids))
                rows = conn.execute(
                    f"SELECT status, COUNT(*) AS c FROM attendance WHERE date = ? AND course_id IN ({q}) GROUP BY status",
                    [day.isoformat(), *course_ids],
                ).fetchall()
            else:
                rows = []
            counts = {r["status"]: r["c"] for r in rows}
            present, late, absent = counts.get("present", 0), counts.get("late", 0), counts.get("absent", 0)
            series.append(
                {
                    "date": day.isoformat(),
                    "label": day.strftime("%a") if period == "week" else day.strftime("%d %b"),
                    "present": present,
                    "late": late,
                    "absent": absent,
                }
            )
        return ok({"period": period, "points": series})


@app.get("/api/search")
def search(q: str = Query(""), user: dict = Depends(get_current_user)):
    query = f"%{q.strip()}%"
    if not q.strip():
        return ok({"students": [], "teachers": [], "courses": []})
    with db() as conn:
        students = teachers = courses = []
        if user["role"] == "admin":
            students = rows_to_list(conn.execute("SELECT id, student_code, full_name, email FROM students WHERE full_name LIKE ? OR email LIKE ? OR student_code LIKE ? LIMIT 8", (query, query, query)).fetchall())
            teachers = rows_to_list(conn.execute("SELECT id, teacher_code, full_name, email FROM teachers WHERE full_name LIKE ? OR email LIKE ? LIMIT 8", (query, query)).fetchall())
            courses = rows_to_list(conn.execute("SELECT id, name, fee FROM courses WHERE name LIKE ? LIMIT 8", (query,)).fetchall())
        elif user["role"] == "teacher":
            ids = assigned_course_ids(conn, user)
            if ids:
                ph = ",".join("?" * len(ids))
                students = rows_to_list(
                    conn.execute(
                        f"""SELECT DISTINCT s.id, s.student_code, s.full_name, s.email
                            FROM students s JOIN enrollments e ON e.student_id = s.id
                            WHERE e.course_id IN ({ph}) AND (s.full_name LIKE ? OR s.email LIKE ?) LIMIT 8""",
                        [*ids, query, query],
                    ).fetchall()
                )
                courses = rows_to_list(conn.execute(f"SELECT id, name, fee FROM courses WHERE id IN ({ph}) AND name LIKE ?", [*ids, query]).fetchall())
        else:
            student = student_record(conn, user)
            if student:
                courses = rows_to_list(
                    conn.execute(
                        """SELECT c.id, c.name, c.fee FROM courses c
                           JOIN enrollments e ON e.course_id = c.id
                           WHERE e.student_id = ? AND c.name LIKE ?""",
                        (student["id"], query),
                    ).fetchall()
                )
        return ok({"students": students, "teachers": teachers, "courses": courses})


@app.get("/api/students")
def list_students(
    q: str = "",
    status: str = "",
    course_id: int | None = None,
    page: int = 1,
    page_size: int = 10,
    user: dict = Depends(get_current_user),
):
    page, page_size = paginate(page, page_size)
    with db() as conn:
        where = ["1=1"]
        params: list[Any] = []
        if user["role"] == "student":
            student = student_record(conn, user)
            where.append("s.id = ?")
            params.append(student["id"] if student else 0)
        elif user["role"] == "teacher":
            ids = assigned_course_ids(conn, user) or [0]
            where.append(f"s.id IN (SELECT student_id FROM enrollments WHERE course_id IN ({','.join('?' * len(ids))}))")
            params.extend(ids)
        if q:
            where.append("(s.full_name LIKE ? OR s.email LIKE ? OR s.student_code LIKE ? OR s.phone LIKE ?)")
            params.extend([f"%{q}%"] * 4)
        if status:
            where.append("s.status = ?")
            params.append(status)
        if course_id:
            where.append("s.id IN (SELECT student_id FROM enrollments WHERE course_id = ?)")
            params.append(course_id)
        where_sql = " AND ".join(where)
        total = conn.execute(f"SELECT COUNT(*) AS c FROM students s WHERE {where_sql}", params).fetchone()["c"]
        rows = rows_to_list(
            conn.execute(
                f"""SELECT s.*,
                           (SELECT c.name FROM enrollments e JOIN courses c ON c.id = e.course_id
                            WHERE e.student_id = s.id AND e.status = 'enrolled' ORDER BY e.id LIMIT 1) AS course_name,
                           (SELECT e.course_id FROM enrollments e WHERE e.student_id = s.id AND e.status = 'enrolled' ORDER BY e.id LIMIT 1) AS course_id
                    FROM students s WHERE {where_sql}
                    ORDER BY s.id DESC LIMIT ? OFFSET ?""",
                [*params, page_size, (page - 1) * page_size],
            ).fetchall()
        )
        return ok({"items": rows, "total": total, "page": page, "page_size": page_size})


@app.get("/api/students/{student_id}")
def get_student(student_id: int, user: dict = Depends(get_current_user)):
    with db() as conn:
        student = row_to_dict(conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone())
        if not student:
            fail("Student not found.", 404)
        if user["role"] == "student":
            me_student = student_record(conn, user)
            if not me_student or me_student["id"] != student_id:
                fail("You can only view your own records.", 403)
        if user["role"] == "teacher":
            ids = assigned_course_ids(conn, user)
            allowed = conn.execute(
                f"SELECT 1 FROM enrollments WHERE student_id = ? AND course_id IN ({','.join('?' * len(ids or [0]))})",
                [student_id, *(ids or [0])],
            ).fetchone()
            if not allowed:
                fail("You can only view students in your courses.", 403)
        enrollments = rows_to_list(
            conn.execute(
                """SELECT e.*, c.name AS course_name, c.fee, c.duration, t.full_name AS teacher_name
                   FROM enrollments e JOIN courses c ON c.id = e.course_id
                   LEFT JOIN teachers t ON t.id = c.teacher_id
                   WHERE e.student_id = ?""",
                (student_id,),
            ).fetchall()
        )
        attendance = rows_to_list(
            conn.execute(
                """SELECT a.*, c.name AS course_name FROM attendance a
                   JOIN courses c ON c.id = a.course_id
                   WHERE a.student_id = ? ORDER BY a.date DESC LIMIT 30""",
                (student_id,),
            ).fetchall()
        )
        total = conn.execute("SELECT COUNT(*) AS c FROM attendance WHERE student_id = ?", (student_id,)).fetchone()["c"]
        present = conn.execute(
            "SELECT COUNT(*) AS c FROM attendance WHERE student_id = ? AND status IN ('present','late')",
            (student_id,),
        ).fetchone()["c"]
        fees = rows_to_list(
            conn.execute(
                """SELECT f.*, c.name AS course_name FROM fees f JOIN courses c ON c.id = f.course_id
                   WHERE f.student_id = ?""",
                (student_id,),
            ).fetchall()
        )
        return ok(
            {
                "student": student,
                "enrollments": enrollments,
                "attendance": attendance,
                "attendance_percentage": round((present / total) * 100, 1) if total else 0,
                "fees": fees,
            }
        )


@app.post("/api/students")
def create_student(payload: StudentIn, user: dict = Depends(require_roles("admin"))):
    with db() as conn:
        if conn.execute("SELECT id FROM students WHERE lower(email) = lower(?)", (payload.email,)).fetchone():
            fail("A student with this email already exists.")
        password = payload.password or "Student@123"
        username = payload.email.split("@")[0].replace(".", "") or f"student{secrets.token_hex(3)}"
        base = username
        n = 1
        while conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone():
            username = f"{base}{n}"
            n += 1
        conn.execute(
            """INSERT INTO users (username, email, password_hash, role, full_name, phone, avatar)
               VALUES (?, ?, ?, 'student', ?, ?, ?)""",
            (username, payload.email.lower(), hash_password(password), payload.full_name, payload.phone, "/assets/student-avatar.png"),
        )
        user_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
        code = next_code(conn, "students", "student_code", "STU")
        conn.execute(
            """INSERT INTO students (user_id, student_code, full_name, email, phone, status, enrolled_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, code, payload.full_name, payload.email.lower(), payload.phone, payload.status, date.today().isoformat()),
        )
        student_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
        if payload.course_id:
            course = row_to_dict(conn.execute("SELECT * FROM courses WHERE id = ?", (payload.course_id,)).fetchone())
            if not course:
                fail("Course not found.")
            conn.execute("INSERT INTO enrollments (student_id, course_id) VALUES (?, ?)", (student_id, payload.course_id))
            conn.execute(
                "INSERT INTO fees (student_id, course_id, amount, paid_amount, status, due_date) VALUES (?, ?, ?, 0, 'unpaid', ?)",
                (student_id, payload.course_id, course["fee"], (date.today() + timedelta(days=14)).isoformat()),
            )
        log_activity(conn, user["id"], "student", f"New student enrolled: {payload.full_name}")
        notify(conn, user["id"], "Student added", f"{payload.full_name} was added to the academy.", "success")
        return ok({"id": student_id, "student_code": code, "default_password": password}, "Student created")


@app.put("/api/students/{student_id}")
def update_student(student_id: int, payload: StudentIn, user: dict = Depends(require_roles("admin"))):
    with db() as conn:
        student = row_to_dict(conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone())
        if not student:
            fail("Student not found.", 404)
        conn.execute(
            "UPDATE students SET full_name = ?, email = ?, phone = ?, status = ? WHERE id = ?",
            (payload.full_name, payload.email.lower(), payload.phone, payload.status, student_id),
        )
        if student["user_id"]:
            conn.execute(
                "UPDATE users SET full_name = ?, email = ?, phone = ? WHERE id = ?",
                (payload.full_name, payload.email.lower(), payload.phone, student["user_id"]),
            )
        if payload.course_id:
            exists = conn.execute(
                "SELECT id FROM enrollments WHERE student_id = ? AND course_id = ?",
                (student_id, payload.course_id),
            ).fetchone()
            if not exists:
                course = row_to_dict(conn.execute("SELECT * FROM courses WHERE id = ?", (payload.course_id,)).fetchone())
                conn.execute("INSERT INTO enrollments (student_id, course_id) VALUES (?, ?)", (student_id, payload.course_id))
                if course:
                    conn.execute(
                        "INSERT OR IGNORE INTO fees (student_id, course_id, amount, paid_amount, status, due_date) VALUES (?, ?, ?, 0, 'unpaid', ?)",
                        (student_id, payload.course_id, course["fee"], (date.today() + timedelta(days=14)).isoformat()),
                    )
        log_activity(conn, user["id"], "student", f"Student updated: {payload.full_name}")
        return ok(message="Student updated")


@app.delete("/api/students/{student_id}")
def delete_student(student_id: int, user: dict = Depends(require_roles("admin"))):
    with db() as conn:
        student = row_to_dict(conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone())
        if not student:
            fail("Student not found.", 404)
        conn.execute("DELETE FROM students WHERE id = ?", (student_id,))
        if student["user_id"]:
            conn.execute("DELETE FROM users WHERE id = ? AND role = 'student'", (student["user_id"],))
        log_activity(conn, user["id"], "student", f"Student deleted: {student['full_name']}")
        return ok(message="Student deleted")


@app.get("/api/teachers")
def list_teachers(q: str = "", status: str = "", page: int = 1, page_size: int = 10, user: dict = Depends(get_current_user)):
    if user["role"] == "student":
        fail("You do not have permission for this action.", 403)
    page, page_size = paginate(page, page_size)
    with db() as conn:
        where = ["1=1"]
        params: list[Any] = []
        if user["role"] == "teacher":
            teacher = teacher_record(conn, user)
            where.append("t.id = ?")
            params.append(teacher["id"] if teacher else 0)
        if q:
            where.append("(t.full_name LIKE ? OR t.email LIKE ? OR t.teacher_code LIKE ?)")
            params.extend([f"%{q}%"] * 3)
        if status:
            where.append("t.status = ?")
            params.append(status)
        where_sql = " AND ".join(where)
        total = conn.execute(f"SELECT COUNT(*) AS c FROM teachers t WHERE {where_sql}", params).fetchone()["c"]
        rows = rows_to_list(
            conn.execute(
                f"""SELECT t.*,
                           (SELECT GROUP_CONCAT(c.name, ', ') FROM courses c WHERE c.teacher_id = t.id) AS courses
                    FROM teachers t WHERE {where_sql}
                    ORDER BY t.id DESC LIMIT ? OFFSET ?""",
                [*params, page_size, (page - 1) * page_size],
            ).fetchall()
        )
        return ok({"items": rows, "total": total, "page": page, "page_size": page_size})


@app.get("/api/teachers/{teacher_id}")
def get_teacher(teacher_id: int, user: dict = Depends(get_current_user)):
    if user["role"] == "student":
        fail("You do not have permission for this action.", 403)
    with db() as conn:
        teacher = row_to_dict(conn.execute("SELECT * FROM teachers WHERE id = ?", (teacher_id,)).fetchone())
        if not teacher:
            fail("Teacher not found.", 404)
        if user["role"] == "teacher":
            me_teacher = teacher_record(conn, user)
            if not me_teacher or me_teacher["id"] != teacher_id:
                fail("You can only view your own teacher profile.", 403)
        courses = rows_to_list(conn.execute("SELECT * FROM courses WHERE teacher_id = ?", (teacher_id,)).fetchall())
        students = rows_to_list(
            conn.execute(
                """SELECT DISTINCT s.* FROM students s
                   JOIN enrollments e ON e.student_id = s.id
                   JOIN courses c ON c.id = e.course_id
                   WHERE c.teacher_id = ? AND e.status = 'enrolled'""",
                (teacher_id,),
            ).fetchall()
        )
        attendance = rows_to_list(
            conn.execute(
                """SELECT a.date, a.status, COUNT(*) AS total
                   FROM attendance a JOIN courses c ON c.id = a.course_id
                   WHERE c.teacher_id = ?
                   GROUP BY a.date, a.status ORDER BY a.date DESC LIMIT 40""",
                (teacher_id,),
            ).fetchall()
        )
        return ok({"teacher": teacher, "courses": courses, "students": students, "attendance": attendance})


@app.post("/api/teachers")
def create_teacher(payload: TeacherIn, user: dict = Depends(require_roles("admin"))):
    with db() as conn:
        if conn.execute("SELECT id FROM teachers WHERE lower(email) = lower(?)", (payload.email,)).fetchone():
            fail("A teacher with this email already exists.")
        password = payload.password or "Teacher@123"
        username = payload.email.split("@")[0].replace(".", "") or f"teacher{secrets.token_hex(3)}"
        base = username
        n = 1
        while conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone():
            username = f"{base}{n}"
            n += 1
        conn.execute(
            """INSERT INTO users (username, email, password_hash, role, full_name, phone, avatar)
               VALUES (?, ?, ?, 'teacher', ?, ?, ?)""",
            (username, payload.email.lower(), hash_password(password), payload.full_name, payload.phone, "/assets/teacher-avatar.png"),
        )
        user_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
        code = next_code(conn, "teachers", "teacher_code", "TCH")
        conn.execute(
            """INSERT INTO teachers (user_id, teacher_code, full_name, email, phone, qualification, joined_at, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_id, code, payload.full_name, payload.email.lower(), payload.phone, payload.qualification, date.today().isoformat(), payload.status),
        )
        teacher_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
        for course_id in payload.course_ids:
            conn.execute("UPDATE courses SET teacher_id = ? WHERE id = ?", (teacher_id, course_id))
        log_activity(conn, user["id"], "teacher", f"Teacher added: {payload.full_name}")
        return ok({"id": teacher_id, "teacher_code": code, "default_password": password}, "Teacher created")


@app.put("/api/teachers/{teacher_id}")
def update_teacher(teacher_id: int, payload: TeacherIn, user: dict = Depends(require_roles("admin"))):
    with db() as conn:
        teacher = row_to_dict(conn.execute("SELECT * FROM teachers WHERE id = ?", (teacher_id,)).fetchone())
        if not teacher:
            fail("Teacher not found.", 404)
        conn.execute(
            """UPDATE teachers SET full_name = ?, email = ?, phone = ?, qualification = ?, status = ? WHERE id = ?""",
            (payload.full_name, payload.email.lower(), payload.phone, payload.qualification, payload.status, teacher_id),
        )
        if teacher["user_id"]:
            conn.execute(
                "UPDATE users SET full_name = ?, email = ?, phone = ?, is_active = ? WHERE id = ?",
                (payload.full_name, payload.email.lower(), payload.phone, 1 if payload.status == "active" else 0, teacher["user_id"]),
            )
        conn.execute("UPDATE courses SET teacher_id = NULL WHERE teacher_id = ?", (teacher_id,))
        for course_id in payload.course_ids:
            conn.execute("UPDATE courses SET teacher_id = ? WHERE id = ?", (teacher_id, course_id))
        log_activity(conn, user["id"], "teacher", f"Teacher updated: {payload.full_name}")
        return ok(message="Teacher updated")


@app.delete("/api/teachers/{teacher_id}")
def delete_teacher(teacher_id: int, user: dict = Depends(require_roles("admin"))):
    with db() as conn:
        teacher = row_to_dict(conn.execute("SELECT * FROM teachers WHERE id = ?", (teacher_id,)).fetchone())
        if not teacher:
            fail("Teacher not found.", 404)
        conn.execute("UPDATE courses SET teacher_id = NULL WHERE teacher_id = ?", (teacher_id,))
        conn.execute("DELETE FROM teachers WHERE id = ?", (teacher_id,))
        if teacher["user_id"]:
            conn.execute("DELETE FROM users WHERE id = ? AND role = 'teacher'", (teacher["user_id"],))
        log_activity(conn, user["id"], "teacher", f"Teacher deleted: {teacher['full_name']}")
        return ok(message="Teacher deleted")


@app.get("/api/courses")
def list_courses(q: str = "", status: str = "", user: dict = Depends(get_current_user)):
    with db() as conn:
        where = ["1=1"]
        params: list[Any] = []
        if user["role"] != "admin":
            ids = assigned_course_ids(conn, user) or [0]
            where.append(f"c.id IN ({','.join('?' * len(ids))})")
            params.extend(ids)
        if q:
            where.append("c.name LIKE ?")
            params.append(f"%{q}%")
        if status:
            where.append("c.status = ?")
            params.append(status)
        rows = rows_to_list(
            conn.execute(
                f"""SELECT c.*, t.full_name AS teacher_name,
                           (SELECT COUNT(*) FROM enrollments e WHERE e.course_id = c.id AND e.status = 'enrolled') AS enrolled
                    FROM courses c LEFT JOIN teachers t ON t.id = c.teacher_id
                    WHERE {' AND '.join(where)} ORDER BY c.id""",
                params,
            ).fetchall()
        )
        return ok(rows)


@app.get("/api/courses/{course_id}")
def get_course(course_id: int, user: dict = Depends(get_current_user)):
    with db() as conn:
        if user["role"] != "admin" and course_id not in assigned_course_ids(conn, user):
            fail("You do not have access to this course.", 403)
        course = row_to_dict(
            conn.execute(
                """SELECT c.*, t.full_name AS teacher_name FROM courses c
                   LEFT JOIN teachers t ON t.id = c.teacher_id WHERE c.id = ?""",
                (course_id,),
            ).fetchone()
        )
        if not course:
            fail("Course not found.", 404)
        students = rows_to_list(
            conn.execute(
                """SELECT s.* FROM students s JOIN enrollments e ON e.student_id = s.id
                   WHERE e.course_id = ? AND e.status = 'enrolled' ORDER BY s.full_name""",
                (course_id,),
            ).fetchall()
        )
        return ok({"course": course, "students": students})


@app.post("/api/courses")
def create_course(payload: CourseIn, user: dict = Depends(require_roles("admin"))):
    with db() as conn:
        if conn.execute("SELECT id FROM courses WHERE lower(name) = lower(?)", (payload.name,)).fetchone():
            fail("A course with this name already exists.")
        conn.execute(
            """INSERT INTO courses (name, description, fee, duration, teacher_id, max_students, status)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (payload.name, payload.description, payload.fee, payload.duration, payload.teacher_id, payload.max_students, payload.status),
        )
        course_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
        log_activity(conn, user["id"], "course", f"Course created: {payload.name}")
        return ok({"id": course_id}, "Course created")


@app.put("/api/courses/{course_id}")
def update_course(course_id: int, payload: CourseIn, user: dict = Depends(require_roles("admin"))):
    with db() as conn:
        if not conn.execute("SELECT id FROM courses WHERE id = ?", (course_id,)).fetchone():
            fail("Course not found.", 404)
        conn.execute(
            """UPDATE courses SET name = ?, description = ?, fee = ?, duration = ?, teacher_id = ?, max_students = ?, status = ?
               WHERE id = ?""",
            (payload.name, payload.description, payload.fee, payload.duration, payload.teacher_id, payload.max_students, payload.status, course_id),
        )
        log_activity(conn, user["id"], "course", f"Course updated: {payload.name}")
        return ok(message="Course updated")


@app.delete("/api/courses/{course_id}")
def delete_course(course_id: int, user: dict = Depends(require_roles("admin"))):
    with db() as conn:
        course = row_to_dict(conn.execute("SELECT * FROM courses WHERE id = ?", (course_id,)).fetchone())
        if not course:
            fail("Course not found.", 404)
        conn.execute("DELETE FROM courses WHERE id = ?", (course_id,))
        log_activity(conn, user["id"], "course", f"Course deleted: {course['name']}")
        return ok(message="Course deleted")


@app.get("/api/attendance/roster")
def attendance_roster(course_id: int, date_value: str = Query(alias="date"), user: dict = Depends(get_current_user)):
    if user["role"] == "student":
        fail("Students cannot mark attendance.", 403)
    with db() as conn:
        if user["role"] != "admin" and course_id not in assigned_course_ids(conn, user):
            fail("You can only mark attendance for assigned courses.", 403)
        students = rows_to_list(
            conn.execute(
                """SELECT s.id, s.student_code, s.full_name, a.status
                   FROM students s
                   JOIN enrollments e ON e.student_id = s.id AND e.course_id = ? AND e.status = 'enrolled'
                   LEFT JOIN attendance a ON a.student_id = s.id AND a.course_id = ? AND a.date = ?
                   ORDER BY s.full_name""",
                (course_id, course_id, date_value),
            ).fetchall()
        )
        return ok(students)


@app.post("/api/attendance")
def save_attendance(payload: AttendanceSaveIn, user: dict = Depends(get_current_user)):
    if user["role"] == "student":
        fail("Students cannot mark attendance.", 403)
    with db() as conn:
        if user["role"] != "admin" and payload.course_id not in assigned_course_ids(conn, user):
            fail("You can only mark attendance for assigned courses.", 403)
        for record in payload.records:
            if record.status not in ("present", "absent", "late"):
                fail("Invalid attendance status.")
            existing = conn.execute(
                "SELECT id FROM attendance WHERE student_id = ? AND course_id = ? AND date = ?",
                (record.student_id, payload.course_id, payload.date),
            ).fetchone()
            if existing:
                if user["role"] != "admin" and payload.date != date.today().isoformat():
                    fail("Teachers can edit only today's attendance. Ask an administrator for older records.", 403)
                conn.execute(
                    "UPDATE attendance SET status = ?, marked_by = ?, updated_at = datetime('now') WHERE id = ?",
                    (record.status, user["id"], existing["id"]),
                )
            else:
                conn.execute(
                    """INSERT INTO attendance (student_id, course_id, date, status, marked_by)
                       VALUES (?, ?, ?, ?, ?)""",
                    (record.student_id, payload.course_id, payload.date, record.status, user["id"]),
                )
        course = row_to_dict(conn.execute("SELECT name FROM courses WHERE id = ?", (payload.course_id,)).fetchone())
        log_activity(conn, user["id"], "attendance", f"Attendance marked for {course['name'] if course else 'course'} on {payload.date}")
        return ok(message="Attendance saved")


@app.get("/api/attendance/history")
def attendance_history(
    course_id: int | None = None,
    student_id: int | None = None,
    start: str | None = None,
    end: str | None = None,
    user: dict = Depends(get_current_user),
):
    with db() as conn:
        where = ["1=1"]
        params: list[Any] = []
        if user["role"] == "student":
            student = student_record(conn, user)
            where.append("a.student_id = ?")
            params.append(student["id"] if student else 0)
        elif user["role"] == "teacher":
            ids = assigned_course_ids(conn, user) or [0]
            where.append(f"a.course_id IN ({','.join('?' * len(ids))})")
            params.extend(ids)
        if course_id:
            where.append("a.course_id = ?")
            params.append(course_id)
        if student_id:
            where.append("a.student_id = ?")
            params.append(student_id)
        if start:
            where.append("a.date >= ?")
            params.append(start)
        if end:
            where.append("a.date <= ?")
            params.append(end)
        rows = rows_to_list(
            conn.execute(
                f"""SELECT a.*, s.full_name AS student_name, s.student_code, c.name AS course_name
                    FROM attendance a
                    JOIN students s ON s.id = a.student_id
                    JOIN courses c ON c.id = a.course_id
                    WHERE {' AND '.join(where)}
                    ORDER BY a.date DESC, s.full_name LIMIT 300""",
                params,
            ).fetchall()
        )
        return ok(rows)


@app.get("/api/fees")
def list_fees(q: str = "", status: str = "", user: dict = Depends(get_current_user)):
    with db() as conn:
        where = ["1=1"]
        params: list[Any] = []
        if user["role"] == "student":
            student = student_record(conn, user)
            where.append("f.student_id = ?")
            params.append(student["id"] if student else 0)
        elif user["role"] == "teacher":
            fail("Teachers cannot access fee records.", 403)
        if q:
            where.append("(s.full_name LIKE ? OR s.student_code LIKE ? OR c.name LIKE ?)")
            params.extend([f"%{q}%"] * 3)
        if status:
            where.append("f.status = ?")
            params.append(status)
        rows = rows_to_list(
            conn.execute(
                f"""SELECT f.*, s.full_name AS student_name, s.student_code, c.name AS course_name,
                           (f.amount - f.paid_amount) AS balance
                    FROM fees f
                    JOIN students s ON s.id = f.student_id
                    JOIN courses c ON c.id = f.course_id
                    WHERE {' AND '.join(where)}
                    ORDER BY f.id DESC""",
                params,
            ).fetchall()
        )
        return ok(rows)


@app.post("/api/fees/pay")
def pay_fee(payload: PaymentIn, user: dict = Depends(require_roles("admin"))):
    with db() as conn:
        fee = row_to_dict(conn.execute("SELECT * FROM fees WHERE id = ?", (payload.fee_id,)).fetchone())
        if not fee:
            fail("Fee record not found.", 404)
        balance = float(fee["amount"]) - float(fee["paid_amount"])
        if payload.amount - balance > 0.009:
            fail("Payment exceeds outstanding balance.")
        new_paid = float(fee["paid_amount"]) + payload.amount
        status = fee_status(float(fee["amount"]), new_paid)
        conn.execute("UPDATE fees SET paid_amount = ?, status = ? WHERE id = ?", (new_paid, status, fee["id"]))
        receipt = f"RCP-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{fee['id']}"
        conn.execute(
            """INSERT INTO payments (fee_id, student_id, amount, method, receipt_no, recorded_by)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (fee["id"], fee["student_id"], payload.amount, payload.method, receipt, user["id"]),
        )
        payment_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
        student = row_to_dict(conn.execute("SELECT full_name FROM students WHERE id = ?", (fee["student_id"],)).fetchone())
        log_activity(conn, user["id"], "fee", f"Fee received: Rs. {payload.amount:,.0f} from {student['full_name']}")
        return ok({"payment_id": payment_id, "receipt_no": receipt, "status": status}, "Payment recorded")


@app.get("/api/payments")
def list_payments(user: dict = Depends(get_current_user)):
    with db() as conn:
        where = "1=1"
        params: list[Any] = []
        if user["role"] == "student":
            student = student_record(conn, user)
            where = "p.student_id = ?"
            params.append(student["id"] if student else 0)
        elif user["role"] == "teacher":
            fail("Teachers cannot access payment records.", 403)
        rows = rows_to_list(
            conn.execute(
                f"""SELECT p.*, s.full_name AS student_name, s.student_code, c.name AS course_name
                    FROM payments p
                    JOIN students s ON s.id = p.student_id
                    JOIN fees f ON f.id = p.fee_id
                    JOIN courses c ON c.id = f.course_id
                    WHERE {where}
                    ORDER BY p.id DESC""",
                params,
            ).fetchall()
        )
        return ok(rows)


@app.get("/api/receipts/{payment_id}")
def receipt(payment_id: int, user: dict = Depends(get_current_user)):
    with db() as conn:
        row = row_to_dict(
            conn.execute(
                """SELECT p.*, s.full_name AS student_name, s.student_code, s.email, c.name AS course_name,
                          f.amount AS course_fee, f.paid_amount, f.status AS fee_status
                   FROM payments p
                   JOIN students s ON s.id = p.student_id
                   JOIN fees f ON f.id = p.fee_id
                   JOIN courses c ON c.id = f.course_id
                   WHERE p.id = ?""",
                (payment_id,),
            ).fetchone()
        )
        if not row:
            fail("Receipt not found.", 404)
        if user["role"] == "student":
            student = student_record(conn, user)
            if not student or student["id"] != row["student_id"]:
                fail("You can only view your own receipts.", 403)
        if user["role"] == "teacher":
            fail("Teachers cannot access receipts.", 403)
        settings = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM academy_settings").fetchall()}
        return ok({"receipt": row, "settings": settings})


@app.get("/api/reports")
def reports(user: dict = Depends(get_current_user)):
    if user["role"] == "student":
        fail("Students cannot access academy reports.", 403)
    with db() as conn:
        course_ids = assigned_course_ids(conn, user)
        students = conn.execute("SELECT COUNT(*) AS c FROM students").fetchone()["c"] if user["role"] == "admin" else 0
        if user["role"] == "teacher" and course_ids:
            students = conn.execute(
                f"SELECT COUNT(DISTINCT student_id) AS c FROM enrollments WHERE course_id IN ({','.join('?' * len(course_ids))})",
                course_ids,
            ).fetchone()["c"]
        teachers = conn.execute("SELECT COUNT(*) AS c FROM teachers").fetchone()["c"] if user["role"] == "admin" else 1
        enrollment = rows_to_list(
            conn.execute(
                """SELECT c.name, COUNT(e.id) AS enrolled, c.max_students
                   FROM courses c LEFT JOIN enrollments e ON e.course_id = c.id AND e.status = 'enrolled'
                   GROUP BY c.id ORDER BY c.name"""
            ).fetchall()
        )
        if user["role"] == "teacher":
            enrollment = [row for row in enrollment if True]
            allowed_names = {
                r["name"]
                for r in conn.execute(
                    f"SELECT name FROM courses WHERE id IN ({','.join('?' * len(course_ids or [0]))})",
                    course_ids or [0],
                ).fetchall()
            }
            enrollment = [row for row in enrollment if row["name"] in allowed_names]
        attendance = rows_to_list(
            conn.execute(
                """SELECT c.name, a.status, COUNT(*) AS total
                   FROM attendance a JOIN courses c ON c.id = a.course_id
                   GROUP BY c.name, a.status"""
            ).fetchall()
        )
        fees = None
        unpaid = []
        monthly = []
        if user["role"] == "admin":
            fees = row_to_dict(
                conn.execute(
                    """SELECT COALESCE(SUM(amount),0) AS billed, COALESCE(SUM(paid_amount),0) AS collected,
                              COALESCE(SUM(amount - paid_amount),0) AS outstanding FROM fees"""
                ).fetchone()
            )
            unpaid = rows_to_list(
                conn.execute(
                    """SELECT s.full_name, s.student_code, c.name AS course_name, f.amount, f.paid_amount,
                              (f.amount - f.paid_amount) AS balance, f.status
                       FROM fees f JOIN students s ON s.id = f.student_id JOIN courses c ON c.id = f.course_id
                       WHERE f.status != 'paid' ORDER BY balance DESC"""
                ).fetchall()
            )
            monthly = rows_to_list(
                conn.execute(
                    """SELECT substr(paid_at, 1, 7) AS month, SUM(amount) AS collected
                       FROM payments GROUP BY month ORDER BY month"""
                ).fetchall()
            )
        return ok(
            {
                "students": students,
                "teachers": teachers,
                "enrollment": enrollment,
                "attendance": attendance,
                "fees": fees,
                "unpaid": unpaid,
                "monthly": monthly,
            }
        )


@app.get("/api/reports/export")
def export_report(kind: str = "students", user: dict = Depends(require_roles("admin"))):
    with db() as conn:
        output = io.StringIO()
        writer = csv.writer(output)
        if kind == "fees":
            writer.writerow(["Student", "Course", "Amount", "Paid", "Balance", "Status"])
            for row in conn.execute(
                """SELECT s.full_name, c.name, f.amount, f.paid_amount, (f.amount - f.paid_amount) AS balance, f.status
                   FROM fees f JOIN students s ON s.id = f.student_id JOIN courses c ON c.id = f.course_id"""
            ):
                writer.writerow([row["full_name"], row["name"], row["amount"], row["paid_amount"], row["balance"], row["status"]])
        elif kind == "attendance":
            writer.writerow(["Date", "Student", "Course", "Status"])
            for row in conn.execute(
                """SELECT a.date, s.full_name, c.name, a.status
                   FROM attendance a JOIN students s ON s.id = a.student_id JOIN courses c ON c.id = a.course_id
                   ORDER BY a.date DESC"""
            ):
                writer.writerow([row["date"], row["full_name"], row["name"], row["status"]])
        else:
            writer.writerow(["Student ID", "Name", "Email", "Phone", "Status", "Enrolled"])
            for row in conn.execute("SELECT student_code, full_name, email, phone, status, enrolled_at FROM students"):
                writer.writerow([row["student_code"], row["full_name"], row["email"], row["phone"], row["status"], row["enrolled_at"]])
        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=fakhir-{kind}.csv"},
        )


@app.get("/api/settings")
def get_settings(user: dict = Depends(get_current_user)):
    with db() as conn:
        settings = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM academy_settings").fetchall()}
        users = []
        if user["role"] == "admin":
            users = [
                public_user(u)
                for u in rows_to_list(conn.execute("SELECT * FROM users ORDER BY id").fetchall())
            ]
        return ok({"settings": settings, "users": users, "profile": public_user(user)})


@app.put("/api/settings")
def update_settings(payload: SettingsIn, user: dict = Depends(require_roles("admin"))):
    with db() as conn:
        data = payload.model_dump(exclude_none=True)
        for key, value in data.items():
            conn.execute(
                "INSERT INTO academy_settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, str(value)),
            )
        log_activity(conn, user["id"], "settings", "Academy settings updated")
        return ok(message="Settings saved")


@app.put("/api/users/{user_id}")
def update_user(user_id: int, payload: UserAdminIn, user: dict = Depends(require_roles("admin"))):
    with db() as conn:
        target = row_to_dict(conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone())
        if not target:
            fail("User not found.", 404)
        if payload.is_active is not None:
            conn.execute("UPDATE users SET is_active = ? WHERE id = ?", (1 if payload.is_active else 0, user_id))
        return ok(message="User updated")


@app.get("/api/notifications")
def list_notifications(user: dict = Depends(get_current_user)):
    with db() as conn:
        rows = rows_to_list(
            conn.execute(
                """SELECT * FROM notifications
                   WHERE user_id = ? OR user_id IS NULL
                   ORDER BY id DESC LIMIT 30""",
                (user["id"],),
            ).fetchall()
        )
        unread = conn.execute(
            "SELECT COUNT(*) AS c FROM notifications WHERE (user_id = ? OR user_id IS NULL) AND is_read = 0",
            (user["id"],),
        ).fetchone()["c"]
        return ok({"items": rows, "unread": unread})


@app.post("/api/notifications/{notification_id}/read")
def read_notification(notification_id: int, user: dict = Depends(get_current_user)):
    with db() as conn:
        conn.execute(
            "UPDATE notifications SET is_read = 1 WHERE id = ? AND (user_id = ? OR user_id IS NULL)",
            (notification_id, user["id"]),
        )
        return ok(message="Notification marked as read")


@app.post("/api/notifications/read-all")
def read_all_notifications(user: dict = Depends(get_current_user)):
    with db() as conn:
        conn.execute(
            "UPDATE notifications SET is_read = 1 WHERE user_id = ? OR user_id IS NULL",
            (user["id"],),
        )
        return ok(message="All notifications marked as read")


@app.get("/api/activity")
def activity(user: dict = Depends(get_current_user)):
    with db() as conn:
        if user["role"] == "student":
            rows = rows_to_list(
                conn.execute(
                    "SELECT * FROM activity_logs WHERE actor_id = ? ORDER BY id DESC LIMIT 50",
                    (user["id"],),
                ).fetchall()
            )
        else:
            rows = rows_to_list(conn.execute("SELECT * FROM activity_logs ORDER BY id DESC LIMIT 80").fetchall())
        return ok(rows)


@app.get("/")
def root():
    return FileResponse(os.path.join(FRONTEND, "index.html"))


@app.get("/login")
def login_page():
    return FileResponse(os.path.join(FRONTEND, "login.html"))


@app.get("/register")
def register_page():
    return FileResponse(os.path.join(FRONTEND, "register.html"))


@app.get("/{page_name}")
def spa_pages(page_name: str):
    if page_name.startswith("api"):
        fail("Not found", 404)
    index = os.path.join(FRONTEND, "index.html")
    allowed = {
        "dashboard",
        "attendance",
        "students",
        "teachers",
        "courses",
        "fees",
        "reports",
        "settings",
        "activity",
    }
    if page_name in allowed:
        return FileResponse(index)
    file_path = os.path.join(FRONTEND, page_name)
    if os.path.isfile(file_path):
        return FileResponse(file_path)
    return FileResponse(index)


app.mount("/css", StaticFiles(directory=os.path.join(FRONTEND, "css")), name="css")
app.mount("/js", StaticFiles(directory=os.path.join(FRONTEND, "js")), name="js")
app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND, "assets")), name="assets")
