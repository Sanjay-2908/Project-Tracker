import hashlib
import hmac
import secrets
import time

from argon2.exceptions import Argon2Error
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import delete
from sqlalchemy.orm import Session as DB

from .. import auth, config, schemas
from ..db import get_db
from ..models import Session, User

router = APIRouter(prefix="/api")


def user_out(u: User) -> dict:
    return {"id": u.id, "email": u.email, "name": u.name,
            "account_type": u.account_type, "active": u.active}


@router.post("/auth/login")
def login(body: schemas.Login, response: Response, db: DB = Depends(get_db)):
    user = auth.authenticate(db, body.email, body.password)
    auth.start_session(db, response, user)
    return user_out(user)


@router.get("/auth/options")
def options():
    return {"sso": bool(config.SSO_SHARED_SECRET)}


@router.post("/auth/sso")
def sso(body: schemas.SsoAssertion, response: Response, db: DB = Depends(get_db)):
    """Accepts a sign-in vouched for by the web server after company single sign-on."""
    refused = HTTPException(401, "Company sign-in was not accepted")
    if not config.SSO_SHARED_SECRET:
        raise refused
    expected = hmac.new(config.SSO_SHARED_SECRET.encode(),
                        f"{body.email}\n{body.name}\n{body.expires}".encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected.encode(), body.signature.encode()):
        raise refused
    if not 0 <= body.expires - time.time() <= 60:
        raise refused
    email = body.email.lower()
    user = db.query(User).filter_by(email=email).one_or_none()
    if not user:  # first visit: every company engineer gets a basic account
        user = User(email=email, name=body.name.strip()[:120] or email, account_type="engineer",
                    password_hash=auth.hasher.hash(secrets.token_urlsafe(32)))
        db.add(user)
        db.commit()
    if not user.active:
        raise refused
    auth.start_session(db, response, user)
    return user_out(user)


@router.post("/auth/logout", status_code=204)
def logout(request: Request, response: Response, db: DB = Depends(get_db)):
    token = request.cookies.get(auth.COOKIE)
    if token:
        db.execute(delete(Session).where(Session.token_hash == auth.digest(token)))
        db.commit()
    response.delete_cookie(auth.COOKIE)


@router.get("/auth/me")
def me(user: User = Depends(auth.current_user)):
    return user_out(user)


@router.post("/auth/password", status_code=204)
def change_password(body: schemas.PasswordChange, request: Request,
                    user: User = Depends(auth.current_user), db: DB = Depends(get_db)):
    try:
        auth.hasher.verify(user.password_hash, body.current)
    except Argon2Error:
        raise HTTPException(400, "Current password is wrong")
    user.password_hash = auth.hasher.hash(body.new)
    keep = auth.digest(request.cookies[auth.COOKIE])
    db.execute(delete(Session).where(Session.user_id == user.id, Session.token_hash != keep))
    db.commit()


@router.get("/users")
def list_users(_: User = Depends(auth.require_admin), db: DB = Depends(get_db)):
    return [user_out(u) for u in db.query(User).order_by(User.name)]


@router.post("/users", status_code=201)
def create_user(body: schemas.UserIn, _: User = Depends(auth.require_admin), db: DB = Depends(get_db)):
    if db.query(User).filter_by(email=body.email).first():
        raise HTTPException(409, "That email already has an account")
    user = User(email=body.email, name=body.name, account_type=body.account_type,
                password_hash=auth.hasher.hash(body.password))
    db.add(user)
    db.commit()
    return user_out(user)


@router.patch("/users/{user_id}")
def edit_user(user_id: int, body: schemas.UserPatch,
              admin: User = Depends(auth.require_admin), db: DB = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(404, "No such user")
    if user.id == admin.id and (body.active is False or body.account_type not in (None, "admin")):
        raise HTTPException(400, "You cannot remove your own administrator access")
    for field in ("name", "account_type", "active"):
        if (value := getattr(body, field)) is not None:
            setattr(user, field, value)
    if body.password:
        user.password_hash = auth.hasher.hash(body.password)
    if body.password or body.active is False:
        db.execute(delete(Session).where(Session.user_id == user.id))
    db.commit()
    return user_out(user)
