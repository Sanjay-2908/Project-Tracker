def test_personal_work_is_private(team, make_client):
    eng, admin = team["eng"], make_client("admin@example.com", "admin")
    item = eng.post("/api/personal", json={"title": "Study notes"}).json()
    for other in (team["pm"], admin):
        assert other.get(f"/api/personal/{item['id']}/history").status_code == 404
        assert other.patch(f"/api/personal/{item['id']}",
                           json={"base_version": 1, "title": "x"}).status_code == 404
        assert other.get("/api/portal").json()["personal"] == []
    assert eng.get("/api/portal").json()["personal"][0]["title"] == "Study notes"


def test_links_accept_only_web_addresses(team):
    url = f"/api/projects/{team['pid']}/links"
    for bad in ("javascript:alert(1)", "data:text/html,x", "file:///c:/x", "not a url"):
        assert team["eng"].post(url, json={"title": "x", "url": bad}).status_code == 422
    link = team["eng"].post(url, json={"title": "Repo", "url": "https://github.com/a/b"}).json()
    assert team["eng"].patch(f"/api/links/{link['id']}",
                             json={"base_version": 1, "url": "javascript:x"}).status_code == 422
    assert team["out"].get(url).status_code == 404


def test_portal_lists_own_tasks_and_overdue(team):
    base = f"/api/projects/{team['pid']}/activities"
    team["pm"].post(base, json={"title": "Mine", "owner_id": team["eng"].user_id, "due_date": "2000-01-01"})
    team["pm"].post(base, json={"title": "Not mine"})
    portal = team["eng"].get("/api/portal").json()
    assert [t["title"] for t in portal["tasks"]] == ["Mine"]
    assert portal["overdue"] == 1 and portal["projects"][0]["role"] == "engineer"
