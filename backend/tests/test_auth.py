from fastapi.testclient import TestClient

from app.main import app


def test_sign_in_is_required_and_writes_need_header(make_client):
    anonymous = TestClient(app)
    assert anonymous.get("/api/portal").status_code == 401
    assert anonymous.post("/api/auth/login", json={"email": "a@b.co", "password": "x"}).status_code == 403


def test_wrong_password_then_lockout(make_client):
    client = make_client("a@example.com")
    bad = {"email": "a@example.com", "password": "nope"}
    assert [client.post("/api/auth/login", json=bad).status_code for _ in range(6)] == [401] * 5 + [429]


def test_only_admin_creates_accounts_and_disabling_ends_sessions(make_client):
    admin, engineer = make_client("admin@example.com", "admin"), make_client("e@example.com")
    new = {"email": "N@Example.com", "name": "New", "password": "long-enough-pw"}
    assert engineer.post("/api/users", json=new).status_code == 403
    assert admin.post("/api/users", json=new).json()["email"] == "n@example.com"
    assert admin.patch(f"/api/users/{engineer.user_id}", json={"active": False}).status_code == 200
    assert engineer.get("/api/auth/me").status_code == 401
    assert admin.patch(f"/api/users/{admin.user_id}", json={"active": False}).status_code == 400


def test_sign_out(make_client):
    client = make_client("a@example.com")
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401
