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


def test_change_password_signs_out_other_sessions(make_client):
    first = make_client("a@example.com")
    second = TestClient(app, headers={"X-Requested-With": "tracker"})
    old = {"email": "a@example.com", "password": "correct-horse-battery"}
    assert second.post("/api/auth/login", json=old).status_code == 200
    assert first.post("/api/auth/password", json={"current": "bad", "new": "another-long-one"}).status_code == 400
    assert first.post("/api/auth/password", json={"current": old["password"], "new": "another-long-one"}).status_code == 204
    assert second.get("/api/auth/me").status_code == 401 and first.get("/api/auth/me").status_code == 200


def test_company_sign_in(make_client, monkeypatch):
    import hashlib
    import hmac
    import time

    from app import config
    secret = "s" * 32
    client = TestClient(app, headers={"X-Requested-With": "tracker"})

    def assertion(email, expires=None, key=secret):
        expires = expires or int(time.time()) + 30
        signature = hmac.new(key.encode(), f"{email}\nAsha\n{expires}".encode(), hashlib.sha256).hexdigest()
        return {"email": email, "name": "Asha", "expires": expires, "signature": signature}

    assert client.post("/api/auth/sso", json=assertion("a@example.com")).status_code == 401  # switched off
    monkeypatch.setattr(config, "SSO_SHARED_SECRET", secret)
    assert client.post("/api/auth/sso", json=assertion("a@example.com", key="x" * 32)).status_code == 401
    assert client.post("/api/auth/sso", json=assertion("a@example.com", expires=1)).status_code == 401
    good = client.post("/api/auth/sso", json=assertion("Asha@Example.com"))
    assert good.json()["email"] == "asha@example.com" and good.json()["account_type"] == "engineer"
    assert client.get("/api/auth/me").status_code == 200
