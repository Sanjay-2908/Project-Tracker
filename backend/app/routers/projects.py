import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, update
from sqlalchemy.orm import Session as DB

from .. import config, schemas, versioning
from ..access import membership
from ..auth import current_user, digest
from ..db import get_db
from ..models import Activity, Invite, Membership, Project, User, now

router = APIRouter(prefix="/api")


def progress(db: DB, project_id: int) -> dict:
    query = db.query(Activity).filter_by(project_id=project_id, archived=False)
    total, average = query.with_entities(func.count(), func.avg(Activity.percent)).one()
    overdue = query.filter(Activity.due_date < config.today(), Activity.status != "done").count()
    return {"activities": total, "progress": round(float(average or 0)), "overdue": overdue}


def summary(db: DB, project: Project, role: str) -> dict:
    return {**versioning.public(project), "role": role, **progress(db, project.id)}


def my_projects(db: DB, user: User) -> list[dict]:
    rows = (db.query(Project, Membership.role).join(Membership, Membership.project_id == Project.id)
            .filter(Membership.user_id == user.id).order_by(Project.name))
    return [summary(db, p, role) for p, role in rows]


@router.get("/projects")
def list_projects(user: User = Depends(current_user), db: DB = Depends(get_db)):
    return my_projects(db, user)


@router.post("/projects", status_code=201)
def create_project(body: schemas.ProjectIn, user: User = Depends(current_user), db: DB = Depends(get_db)):
    if user.account_type not in ("manager", "admin"):
        raise HTTPException(403, "Only project managers can create projects")
    if db.query(Project).filter(func.lower(Project.code) == body.code.lower()).first():
        raise HTTPException(409, "That project code is already used")
    project = Project(**body.model_dump())
    db.add(project)
    db.flush()
    db.add(Membership(project_id=project.id, user_id=user.id, role="manager"))
    versioning.record(db, project, user, "Created")
    db.commit()
    return summary(db, project, "manager")


@router.get("/projects/{project_id}")
def get_project(project_id: int, user: User = Depends(current_user), db: DB = Depends(get_db)):
    role = membership(db, project_id, user).role
    members = db.query(Membership).filter_by(project_id=project_id).all()
    return {**summary(db, db.get(Project, project_id), role),
            "members": [{"user_id": m.user_id, "name": m.user.name, "email": m.user.email,
                         "role": m.role} for m in members]}


@router.patch("/projects/{project_id}")
def edit_project(project_id: int, body: schemas.ProjectPatch,
                 user: User = Depends(current_user), db: DB = Depends(get_db)):
    membership(db, project_id, user, "manager")
    changes = body.model_dump(exclude_unset=True, exclude={"base_version", "change_note"})
    return versioning.save(db, db.get(Project, project_id), changes,
                           body.base_version, user, body.change_note)


@router.get("/projects/{project_id}/history")
def project_history(project_id: int, user: User = Depends(current_user), db: DB = Depends(get_db)):
    membership(db, project_id, user)
    return versioning.history(db, db.get(Project, project_id))


@router.post("/projects/{project_id}/restore")
def restore_project(project_id: int, body: schemas.Restore,
                    user: User = Depends(current_user), db: DB = Depends(get_db)):
    membership(db, project_id, user, "manager")
    project = db.get(Project, project_id)
    values = versioning.old_values(db, project, body.version)
    return versioning.save(db, project, values, body.base_version, user,
                           f"Restored version {body.version}")


def target_member(db: DB, project_id: int, user_id: int) -> Membership:
    row = db.query(Membership).filter_by(project_id=project_id, user_id=user_id).one_or_none()
    if not row:
        raise HTTPException(404, "Not a member of this project")
    return row


def keep_a_manager(db: DB, row: Membership) -> None:
    if row.role == "manager" and db.query(Membership).filter_by(
            project_id=row.project_id, role="manager").count() == 1:
        raise HTTPException(400, "A project needs at least one manager")


@router.patch("/projects/{project_id}/members/{user_id}")
def change_role(project_id: int, user_id: int, body: schemas.MemberPatch,
                user: User = Depends(current_user), db: DB = Depends(get_db)):
    membership(db, project_id, user, "manager")
    row = target_member(db, project_id, user_id)
    if body.role != "manager":
        keep_a_manager(db, row)
    row.role = body.role
    db.commit()
    return {"user_id": user_id, "role": row.role}


@router.delete("/projects/{project_id}/members/{user_id}", status_code=204)
def remove_member(project_id: int, user_id: int,
                  user: User = Depends(current_user), db: DB = Depends(get_db)):
    membership(db, project_id, user, "manager")
    row = target_member(db, project_id, user_id)
    keep_a_manager(db, row)
    for activity in db.query(Activity).filter_by(project_id=project_id, owner_id=user_id):
        versioning.save(db, activity, {"owner_id": None}, activity.version, user,
                        "Owner removed from project")
    db.delete(row)
    db.commit()


@router.get("/projects/{project_id}/invites")
def list_invites(project_id: int, user: User = Depends(current_user), db: DB = Depends(get_db)):
    membership(db, project_id, user, "manager")
    rows = db.query(Invite).filter(Invite.project_id == project_id, Invite.used_at.is_(None),
                                   Invite.revoked.is_(False), Invite.expires_at > now())
    return [{"id": i.id, "email": i.email, "role": i.role,
             "expires_at": i.expires_at.isoformat() + "Z"} for i in rows]


@router.post("/projects/{project_id}/invites", status_code=201)
def create_invite(project_id: int, body: schemas.InviteIn,
                  user: User = Depends(current_user), db: DB = Depends(get_db)):
    membership(db, project_id, user, "manager")
    if (db.query(Membership).join(User, User.id == Membership.user_id)
            .filter(Membership.project_id == project_id, User.email == body.email).first()):
        raise HTTPException(409, "That person is already on the project")
    db.execute(update(Invite).where(Invite.project_id == project_id, Invite.email == body.email)
               .values(revoked=True))  # a new link replaces older ones
    token = secrets.token_urlsafe(32)
    db.add(Invite(project_id=project_id, email=body.email, role=body.role, token_hash=digest(token),
                  created_by=user.id, expires_at=now() + timedelta(days=config.INVITE_DAYS)))
    db.commit()
    has_account = db.query(User).filter_by(email=body.email).first() is not None
    return {"token": token, "email": body.email, "has_account": has_account}


@router.delete("/projects/{project_id}/invites/{invite_id}", status_code=204)
def revoke_invite(project_id: int, invite_id: int,
                  user: User = Depends(current_user), db: DB = Depends(get_db)):
    membership(db, project_id, user, "manager")
    invite = db.get(Invite, invite_id)
    if not invite or invite.project_id != project_id:
        raise HTTPException(404, "No such invite")
    invite.revoked = True
    db.commit()


@router.post("/invites/{token}/accept")
def accept_invite(token: str, user: User = Depends(current_user), db: DB = Depends(get_db)):
    invite = db.query(Invite).filter_by(token_hash=digest(token)).one_or_none()
    # One message for every failure, so a forwarded link reveals nothing.
    invalid = HTTPException(404, "This invite link is not valid for your account")
    if not invite or invite.revoked or invite.expires_at <= now() or invite.email != user.email:
        raise invalid
    claimed = db.execute(update(Invite).where(Invite.id == invite.id, Invite.used_at.is_(None))
                         .values(used_at=now())).rowcount
    if not claimed:
        raise invalid
    if not db.query(Membership).filter_by(project_id=invite.project_id, user_id=user.id).first():
        db.add(Membership(project_id=invite.project_id, user_id=user.id, role=invite.role))
    db.commit()
    return {"project_id": invite.project_id}
