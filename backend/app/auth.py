import hashlib
import secrets
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error
from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy import delete
from sqlalchemy.orm import Session as DB

from . import config
from .db import get_db
from .models import Session, User, now

COOKIE = "pt_session"
hasher = PasswordHasher()
_DUMMY = hasher.hash("not-a-real-password")
MAX_FAILURES, LOCK_MINUTES = 5, 5
_failures: dict[str, list] = {}  # per process; resets on restart


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def authenticate(db: DB, email: str, password: str) -> User:
    cutoff = now() - timedelta(minutes=LOCK_MINUTES)
    recent = [t for t in _failures.get(email, []) if t > cutoff]
    if len(recent) >= MAX_FAILURES:
        raise HTTPException(429, "Too many attempts. Try again in a few minutes.")
    user = db.query(User).filter_by(email=email).one_or_none()
    try:
        hasher.verify(user.password_hash if user else _DUMMY, password)
    except Argon2Error:
        user = None
    if not user or not user.active:
        _failures[email] = recent + [now()]
        raise HTTPException(401, "Wrong email or password")
    _failures.pop(email, None)
    return user


def start_session(db: DB, response: Response, user: User) -> None:
    token = secrets.token_urlsafe(32)
    db.execute(delete(Session).where(Session.expires_at < now()))
    db.add(Session(token_hash=digest(token), user_id=user.id,
                   expires_at=now() + timedelta(days=config.SESSION_DAYS)))
    db.commit()
    response.set_cookie(COOKIE, token, httponly=True, samesite="lax",
                        secure=config.COOKIE_SECURE, max_age=config.SESSION_DAYS * 86400)


def current_user(request: Request, db: DB = Depends(get_db)) -> User:
    token = request.cookies.get(COOKIE)
    session = db.get(Session, digest(token)) if token else None
    if session and session.expires_at > now():
        user = db.get(User, session.user_id)
        if user and user.active:
            return user
    raise HTTPException(401, "Please sign in")


def require_admin(user: User = Depends(current_user)) -> User:
    if user.account_type != "admin":
        raise HTTPException(403, "Administrator only")
    return user
