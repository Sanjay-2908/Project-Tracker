from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session as DB

from .. import schemas, versioning
from ..access import item_in_project, membership
from ..auth import current_user
from ..db import get_db
from ..models import Link, User

router = APIRouter(prefix="/api")
PLANNERS = ("manager", "lead")


@router.get("/projects/{project_id}/links")
def list_links(project_id: int, archived: bool = False,
               user: User = Depends(current_user), db: DB = Depends(get_db)):
    membership(db, project_id, user)
    rows = db.query(Link).filter_by(project_id=project_id, archived=archived).order_by(Link.title)
    return [versioning.public(x) for x in rows]


@router.post("/projects/{project_id}/links", status_code=201)
def create_link(project_id: int, body: schemas.LinkIn,
                user: User = Depends(current_user), db: DB = Depends(get_db)):
    membership(db, project_id, user)
    return versioning.create(db, Link(project_id=project_id, **body.model_dump()), user)


@router.patch("/links/{link_id}")
def edit_link(link_id: int, body: schemas.LinkPatch,
              user: User = Depends(current_user), db: DB = Depends(get_db)):
    link, _ = item_in_project(db, Link, link_id, user)
    changes = body.model_dump(exclude_unset=True, exclude={"base_version", "change_note"})
    if "archived" in changes:
        membership(db, link.project_id, user, *PLANNERS)
    return versioning.save(db, link, changes, body.base_version, user, body.change_note)


@router.get("/links/{link_id}/history")
def link_history(link_id: int, user: User = Depends(current_user), db: DB = Depends(get_db)):
    link, _ = item_in_project(db, Link, link_id, user)
    return versioning.history(db, link)


@router.post("/links/{link_id}/restore")
def restore_link(link_id: int, body: schemas.Restore,
                 user: User = Depends(current_user), db: DB = Depends(get_db)):
    link, _ = item_in_project(db, Link, link_id, user)
    membership(db, link.project_id, user, *PLANNERS)
    return versioning.save(db, link, versioning.old_values(db, link, body.version),
                           body.base_version, user, f"Restored version {body.version}")
