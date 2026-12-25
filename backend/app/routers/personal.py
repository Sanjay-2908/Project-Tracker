"""Personal work: every query is limited to the owner, with no exception for admins."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session as DB

from .. import config, schemas, versioning
from ..auth import current_user
from ..db import get_db
from ..models import Activity, Membership, PersonalItem, Project, User
from .projects import my_projects

router = APIRouter(prefix="/api")


def mine(db: DB, item_id: int, user: User) -> PersonalItem:
    item = db.get(PersonalItem, item_id)
    if not item or item.owner_id != user.id:
        raise HTTPException(404, "Not found")
    return item


def my_items(db: DB, user: User, archived: bool = False) -> list[dict]:
    rows = (db.query(PersonalItem).filter_by(owner_id=user.id, archived=archived)
            .order_by(PersonalItem.due_date.is_(None), PersonalItem.due_date, PersonalItem.id))
    return [versioning.public(x) for x in rows]


@router.get("/portal")
def portal(user: User = Depends(current_user), db: DB = Depends(get_db)):
    today = config.today()
    rows = (db.query(Activity, Project.name, Membership.role)
            .join(Project, Project.id == Activity.project_id)
            .join(Membership, (Membership.project_id == Project.id) & (Membership.user_id == user.id))
            .filter(Activity.owner_id == user.id, Activity.archived.is_(False))
            .order_by(Activity.due_date.is_(None), Activity.due_date, Activity.id))
    tasks = [{**versioning.public(a), "project_name": name, "role": role} for a, name, role in rows]
    items = my_items(db, user)
    overdue = sum(1 for x in tasks + items
                  if x["due_date"] and x["due_date"] < today.isoformat() and x["status"] != "done")
    return {"today": today.isoformat(), "projects": my_projects(db, user),
            "tasks": tasks, "personal": items, "overdue": overdue}


@router.get("/personal")
def list_items(archived: bool = False, user: User = Depends(current_user), db: DB = Depends(get_db)):
    return my_items(db, user, archived)


@router.post("/personal", status_code=201)
def create_item(body: schemas.PersonalIn, user: User = Depends(current_user), db: DB = Depends(get_db)):
    return versioning.create(db, PersonalItem(owner_id=user.id, **body.model_dump()), user)


@router.patch("/personal/{item_id}")
def edit_item(item_id: int, body: schemas.PersonalPatch,
              user: User = Depends(current_user), db: DB = Depends(get_db)):
    changes = body.model_dump(exclude_unset=True, exclude={"base_version", "change_note"})
    return versioning.save(db, mine(db, item_id, user), changes, body.base_version,
                           user, body.change_note)


@router.get("/personal/{item_id}/history")
def item_history(item_id: int, user: User = Depends(current_user), db: DB = Depends(get_db)):
    return versioning.history(db, mine(db, item_id, user))


@router.post("/personal/{item_id}/restore")
def restore_item(item_id: int, body: schemas.Restore,
                 user: User = Depends(current_user), db: DB = Depends(get_db)):
    item = mine(db, item_id, user)
    return versioning.save(db, item, versioning.old_values(db, item, body.version),
                           body.base_version, user, f"Restored version {body.version}")
