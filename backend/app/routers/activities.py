from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session as DB

from .. import schemas, versioning
from ..access import item_in_project, membership
from ..auth import current_user
from ..db import get_db
from ..models import Activity, Membership, User

router = APIRouter(prefix="/api")
PLANNERS = ("manager", "lead")
OWNER_FIELDS = {"status", "percent", "description"}


def check(db: DB, project_id: int, values: dict) -> None:
    owner = values.get("owner_id")
    if owner is not None and not db.query(Membership).filter_by(
            project_id=project_id, user_id=owner).first():
        raise HTTPException(422, "The owner must be a member of the project")
    start, due = values.get("start_date"), values.get("due_date")
    if start and due and due < start:
        raise HTTPException(422, "Due date is before the start date")


def settle(values: dict, current_percent: int = 0) -> dict:
    if values.get("status") == "done":
        values["percent"] = 100
    elif values.get("status") and current_percent == 100 and values.get("percent") in (None, 100):
        values["percent"] = 90  # reopened work is not complete
    return values


@router.get("/projects/{project_id}/activities")
def list_activities(project_id: int, archived: bool = False,
                    user: User = Depends(current_user), db: DB = Depends(get_db)):
    membership(db, project_id, user)
    rows = (db.query(Activity).filter_by(project_id=project_id, archived=archived)
            .order_by(Activity.due_date.is_(None), Activity.due_date, Activity.id))
    return [versioning.public(a) for a in rows]


@router.post("/projects/{project_id}/activities", status_code=201)
def create_activity(project_id: int, body: schemas.ActivityIn,
                    user: User = Depends(current_user), db: DB = Depends(get_db)):
    membership(db, project_id, user, *PLANNERS)
    values = settle(body.model_dump())
    check(db, project_id, values)
    return versioning.create(db, Activity(project_id=project_id, **values), user)


def authorise(member: Membership, activity: Activity, user: User, fields: set) -> None:
    if member.role in PLANNERS:
        return
    if activity.owner_id != user.id or not fields <= OWNER_FIELDS:
        raise HTTPException(403, "You can only update progress on your own activities")


@router.patch("/activities/{activity_id}")
def edit_activity(activity_id: int, body: schemas.ActivityPatch,
                  user: User = Depends(current_user), db: DB = Depends(get_db)):
    activity, member = item_in_project(db, Activity, activity_id, user)
    changes = body.model_dump(exclude_unset=True, exclude={"base_version", "change_note"})
    authorise(member, activity, user, set(changes))
    check(db, activity.project_id, {**{"start_date": activity.start_date,
                                       "due_date": activity.due_date}, **changes})
    return versioning.save(db, activity, settle(changes, activity.percent),
                           body.base_version, user, body.change_note)


@router.get("/activities/{activity_id}/history")
def activity_history(activity_id: int, user: User = Depends(current_user), db: DB = Depends(get_db)):
    activity, _ = item_in_project(db, Activity, activity_id, user)
    return versioning.history(db, activity)


@router.post("/activities/{activity_id}/restore")
def restore_activity(activity_id: int, body: schemas.Restore,
                     user: User = Depends(current_user), db: DB = Depends(get_db)):
    activity, _ = item_in_project(db, Activity, activity_id, user)
    membership(db, activity.project_id, user, *PLANNERS)
    values = versioning.old_values(db, activity, body.version)
    owner = values.get("owner_id")
    if owner and not db.query(Membership).filter_by(
            project_id=activity.project_id, user_id=owner).first():
        values["owner_id"] = None  # that person has since left
    return versioning.save(db, activity, values, body.base_version, user,
                           f"Restored version {body.version}")
