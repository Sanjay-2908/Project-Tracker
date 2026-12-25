def make(team, **extra):
    body = {"title": "Loop check", "owner_id": team["eng"].user_id, **extra}
    response = team["pm"].post(f"/api/projects/{team['pid']}/activities", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def patch(client, activity, **body):
    return client.patch(f"/api/activities/{activity['id']}",
                        json={"base_version": activity["version"], **body})


def test_engineer_updates_only_progress_on_own_work(team):
    mine, other = make(team), make(team, owner_id=team["lead"].user_id)
    assert patch(team["eng"], mine, percent=40).status_code == 200
    assert patch(team["eng"], other, percent=40).status_code == 403
    assert patch(team["eng"], {**mine, "version": 2}, title="x").status_code == 403
    assert team["eng"].post(f"/api/projects/{team['pid']}/activities", json={"title": "x"}).status_code == 403


def test_history_and_restore(team):
    first = make(team, due_date="2027-01-10")
    patch(team["pm"], first, title="Renamed", change_note="scope change")
    url = f"/api/activities/{first['id']}"
    restored = team["pm"].post(f"{url}/restore", json={"version": 1, "base_version": 2}).json()
    assert (restored["title"], restored["version"], restored["due_date"]) == ("Loop check", 3, "2027-01-10")
    history = team["eng"].get(f"{url}/history").json()
    assert [h["version"] for h in history] == [3, 2, 1]
    assert history[1]["note"] == "scope change" and history[1]["changed_by"] == "pm"


def test_stale_save_is_refused_with_current_content(team):
    first = make(team)
    assert patch(team["pm"], first, title="A").status_code == 200
    stale = patch(team["lead"], first, title="B")
    assert stale.status_code == 409
    assert stale.json()["detail"]["current"]["title"] == "A"
    assert len(team["pm"].get(f"/api/activities/{first['id']}/history").json()) == 2


def test_validation_and_done_is_100(team):
    url = f"/api/projects/{team['pid']}/activities"
    assert team["pm"].post(url, json={"title": "x", "owner_id": team["out"].user_id}).status_code == 422
    assert team["pm"].post(url, json={"title": "x", "start_date": "2027-02-02",
                                      "due_date": "2027-02-01"}).status_code == 422
    assert team["pm"].post(url, json={"title": "   "}).status_code == 422
    done = patch(team["eng"], make(team), status="done").json()
    assert done["percent"] == 100
    assert patch(team["eng"], done, status="in_progress").json()["percent"] == 90


def test_progress_and_overdue(team):
    make(team, percent=50, due_date="2000-01-01")
    make(team, status="done", due_date="2000-01-01")
    summary = team["pm"].get(f"/api/projects/{team['pid']}").json()
    assert (summary["progress"], summary["overdue"]) == (75, 1)
