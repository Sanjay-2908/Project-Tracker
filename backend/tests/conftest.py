import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"

import pytest
from fastapi.testclient import TestClient

from app import auth
from app.db import Base, SessionLocal, engine
from app.main import app
from app.models import User

PASSWORD = "correct-horse-battery"


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    auth._failures.clear()


@pytest.fixture
def make_client():
    def make(email: str, account_type: str = "engineer"):
        with SessionLocal() as db:
            user = User(email=email, name=email.split("@")[0], account_type=account_type,
                        password_hash=auth.hasher.hash(PASSWORD))
            db.add(user)
            db.commit()
        client = TestClient(app, headers={"X-Requested-With": "tracker"})
        assert client.post("/api/auth/login", json={"email": email, "password": PASSWORD}).status_code == 200
        client.user_id = user.id
        return client
    return make


@pytest.fixture
def team(make_client):
    """A project with a manager, a lead, an engineer and an outsider."""
    pm = make_client("pm@example.com", "manager")
    project = pm.post("/api/projects", json={"code": "P1", "name": "Plant upgrade"}).json()

    def join(email, role):
        client = make_client(email)
        token = pm.post(f"/api/projects/{project['id']}/invites",
                        json={"email": email, "role": role}).json()["token"]
        assert client.post(f"/api/invites/{token}/accept").status_code == 200
        return client

    return {"pm": pm, "lead": join("lead@example.com", "lead"),
            "eng": join("eng@example.com", "engineer"),
            "out": make_client("out@example.com"), "pid": project["id"]}
