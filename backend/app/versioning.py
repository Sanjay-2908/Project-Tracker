"""Every save of a versioned item adds an immutable snapshot."""
from datetime import date

from fastapi import HTTPException
from sqlalchemy import update
from sqlalchemy.orm import Session as DB

from .models import Activity, Link, PersonalItem, Project, User, Version

FIELDS = {
    Project: ("name", "description", "status"),
    Activity: ("title", "description", "owner_id", "start_date", "due_date",
               "status", "percent", "priority", "archived"),
    Link: ("title", "url", "note", "archived"),
    PersonalItem: ("title", "notes", "status", "due_date", "archived"),
}
NULLABLE = {"owner_id", "start_date", "due_date"}


def snapshot(item) -> dict:
    values = {f: getattr(item, f) for f in FIELDS[type(item)]}
    return {k: v.isoformat() if isinstance(v, date) else v for k, v in values.items()}


def public(item) -> dict:
    return {"id": item.id, "version": item.version, **snapshot(item),
            **({"code": item.code} if isinstance(item, Project) else {}),
            **({"project_id": item.project_id} if hasattr(item, "project_id") else {})}


def record(db: DB, item, user: User, note: str = "") -> None:
    db.add(Version(kind=type(item).__tablename__[:12], entity_id=item.id, number=item.version,
                   snapshot=snapshot(item), changed_by=user.id, note=note))


def create(db: DB, item, user: User):
    db.add(item)
    db.flush()
    record(db, item, user, "Created")
    db.commit()
    return public(item)


def save(db: DB, item, changes: dict, base_version: int, user: User, note: str = ""):
    """Apply changes only if nobody saved since base_version."""
    changes = {k: v for k, v in changes.items() if v is not None or k in NULLABLE}
    model = type(item)
    claimed = db.execute(
        update(model).where(model.id == item.id, model.version == base_version)
        .values(version=base_version + 1).execution_options(synchronize_session=False)
    ).rowcount
    if not claimed:
        db.rollback()
        db.refresh(item)
        raise HTTPException(409, {"message": "Someone else saved this first", "current": public(item)})
    for key, value in changes.items():
        setattr(item, key, value)
    item.version = base_version + 1
    record(db, item, user, note)
    db.commit()
    return public(item)


def history(db: DB, item) -> list[dict]:
    rows = (db.query(Version, User.name).join(User, User.id == Version.changed_by)
            .filter(Version.kind == type(item).__tablename__[:12], Version.entity_id == item.id)
            .order_by(Version.number.desc()).all())
    return [{"version": v.number, "snapshot": v.snapshot, "changed_by": name,
             "changed_at": v.changed_at.isoformat() + "Z", "note": v.note} for v, name in rows]


def old_values(db: DB, item, number: int) -> dict:
    row = db.query(Version).filter_by(
        kind=type(item).__tablename__[:12], entity_id=item.id, number=number).one_or_none()
    if not row:
        raise HTTPException(404, "No such version")
    values = dict(row.snapshot)
    for key in ("start_date", "due_date"):
        if values.get(key):
            values[key] = date.fromisoformat(values[key])
    return values
