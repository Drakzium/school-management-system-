from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from fastapi import Depends, HTTPException, Request, status

from .database import db, row_to_dict

SECRET_KEY = os.environ.get("FAKHIR_SECRET", "fakhir-academy-local-secret-change-me")
ALGORITHM = "HS256"
COOKIE_NAME = "fakhir_session"


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000)
    return f"pbkdf2${salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, salt, digest = stored.split("$", 2)
    except ValueError:
        return False
    if scheme != "pbkdf2":
        return False
    check = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000).hex()
    return hmac.compare_digest(check, digest)


def create_token(user: dict, remember: bool = False) -> str:
    hours = 24 * 14 if remember else 12
    payload = {
        "sub": str(user["id"]),
        "role": user["role"],
        "exp": datetime.now(timezone.utc) + timedelta(hours=hours),
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> dict[str, Any]:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired. Please log in again.") from exc


def public_user(user: dict) -> dict:
    return {
        "id": user["id"],
        "username": user["username"],
        "email": user["email"],
        "role": user["role"],
        "full_name": user["full_name"],
        "phone": user.get("phone"),
        "avatar": user.get("avatar"),
        "is_active": bool(user.get("is_active", 1)),
    }


def get_token_from_request(request: Request) -> str | None:
    auth = request.headers.get("Authorization", "")
    if auth.lower().startswith("bearer "):
        return auth.split(" ", 1)[1].strip()
    return request.cookies.get(COOKIE_NAME)


def get_current_user(request: Request) -> dict:
    token = get_token_from_request(request)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    payload = decode_token(token)
    with db() as conn:
        user = row_to_dict(conn.execute("SELECT * FROM users WHERE id = ?", (int(payload["sub"]),)).fetchone())
    if not user or not user["is_active"]:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account is inactive or missing.")
    return user


def require_roles(*roles: str):
    def dependency(user: dict = Depends(get_current_user)) -> dict:
        if user["role"] not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have permission for this action.")
        return user

    return dependency


def log_activity(conn, actor_id: int | None, type_: str, description: str) -> None:
    conn.execute(
        "INSERT INTO activity_logs (actor_id, type, description) VALUES (?, ?, ?)",
        (actor_id, type_, description),
    )


def notify(conn, user_id: int | None, title: str, message: str, kind: str = "info") -> None:
    conn.execute(
        "INSERT INTO notifications (user_id, title, message, kind) VALUES (?, ?, ?, ?)",
        (user_id, title, message, kind),
    )
