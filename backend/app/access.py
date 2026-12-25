from fastapi import HTTPException
from sqlalchemy.orm import Session as DB

from .models import Membership, Project, User


def membership(db: DB, project_id: int, user: User, *roles: str) -> Membership:
    """404 for non-members so project existence is not revealed."""
    row = db.query(Membership).filter_by(project_id=project_id, user_id=user.id).one_or_none()
    if not row or not db.get(Project, project_id):
        raise HTTPException(404, "Project not found")
    if roles and row.role not in roles:
        raise HTTPException(403, "Your project role does not allow this")
    return row


def item_in_project(db: DB, model, item_id: int, user: User):
    item = db.get(model, item_id)
    if not item:
        raise HTTPException(404, "Not found")
    return item, membership(db, item.project_id, user)
