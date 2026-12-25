from datetime import timedelta

from app.db import SessionLocal
from app.models import Invite, now


def invite(team, email, who="pm"):
    return team[who].post(f"/api/projects/{team['pid']}/invites", json={"email": email})


def test_only_manager_accounts_create_projects(make_client):
    assert make_client("e@example.com").post("/api/projects", json={"code": "X", "name": "X"}).status_code == 403


def test_only_project_manager_invites_and_outsiders_see_nothing(team):
    assert invite(team, "z@example.com", "lead").status_code == 403
    assert invite(team, "z@example.com", "eng").status_code == 403
    assert team["out"].get(f"/api/projects/{team['pid']}").status_code == 404
    assert team["out"].get("/api/projects").json() == []


def test_forwarded_link_is_useless_and_link_works_once(team, make_client):
    token = invite(team, "new@example.com").json()["token"]
    assert team["out"].post(f"/api/invites/{token}/accept").status_code == 404
    new = make_client("new@example.com")
    assert new.post(f"/api/invites/{token}/accept").status_code == 200
    team["pm"].delete(f"/api/projects/{team['pid']}/members/{new.user_id}")
    assert new.post(f"/api/invites/{token}/accept").status_code == 404


def test_expired_and_revoked_links_fail(team, make_client):
    new = make_client("new@example.com")
    token = invite(team, "new@example.com").json()["token"]
    with SessionLocal() as db:
        db.query(Invite).filter_by(email="new@example.com").update({"expires_at": now() - timedelta(seconds=1)})
        db.commit()
    assert new.post(f"/api/invites/{token}/accept").status_code == 404
    token = invite(team, "new@example.com").json()["token"]
    pending = team["pm"].get(f"/api/projects/{team['pid']}/invites").json()
    team["pm"].delete(f"/api/projects/{team['pid']}/invites/{pending[0]['id']}")
    assert new.post(f"/api/invites/{token}/accept").status_code == 404


def test_last_manager_stays_and_removed_member_loses_access(team):
    base = f"/api/projects/{team['pid']}"
    pm, eng = team["pm"], team["eng"]
    assert pm.delete(f"{base}/members/{pm.user_id}").status_code == 400
    assert pm.patch(f"{base}/members/{pm.user_id}", json={"role": "lead"}).status_code == 400
    activity = pm.post(f"{base}/activities", json={"title": "T", "owner_id": eng.user_id}).json()
    assert pm.delete(f"{base}/members/{eng.user_id}").status_code == 204
    assert eng.get(base).status_code == 404
    assert eng.get(f"/api/activities/{activity['id']}/history").status_code == 404
    assert pm.get(f"{base}/activities").json()[0]["owner_id"] is None
