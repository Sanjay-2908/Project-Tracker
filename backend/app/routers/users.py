from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import delete
from sqlalchemy.orm import Session as DB

from .. import auth, schemas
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
