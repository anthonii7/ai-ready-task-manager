def register_and_login(client, username):
    """helper: make a user, log in, return the auth header"""
    response = client.post("/auth/register", json={
        "username": username,
        "email": f"{username}@example.com",
        "password": "password123",
    })
    assert response.status_code == 201, response.text
    response = client.post("/auth/token", data={"username": username, "password": "password123"})
    assert response.status_code == 200, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def test_create_task(client):
    headers = register_and_login(client, "alice")

    response = client.post("/tasks/", json={"title": "Write tests", "description": "pytest"}, headers=headers)

    assert response.status_code == 201, response.text
    task = response.json()
    assert task["title"] == "Write tests"
    assert task["description"] == "pytest"
    assert task["completed"] is False
    assert "id" in task and "owner_id" in task


def test_list_and_get_tasks(client):
    headers = register_and_login(client, "alice")
    first = client.post("/tasks/", json={"title": "Task one"}, headers=headers).json()
    client.post("/tasks/", json={"title": "Task two"}, headers=headers)

    listed = client.get("/tasks/", headers=headers)
    assert listed.status_code == 200
    assert [t["title"] for t in listed.json()] == ["Task one", "Task two"]

    one = client.get(f"/tasks/{first['id']}", headers=headers)
    assert one.status_code == 200
    assert one.json()["title"] == "Task one"


def test_missing_task_returns_404_in_our_error_format(client):
    headers = register_and_login(client, "alice")

    response = client.get("/tasks/9999", headers=headers)

    assert response.status_code == 404
    assert response.json() == {
        "error": "NotFoundError",
        "message": "Task 9999 not found",
        "status_code": 404,
    }


def test_patch_changes_only_sent_fields(client):
    headers = register_and_login(client, "alice")
    task = client.post("/tasks/", json={"title": "Study", "description": "Module 5"}, headers=headers).json()

    response = client.patch(f"/tasks/{task['id']}", json={"completed": True}, headers=headers)
    assert response.status_code == 200
    assert response.json()["completed"] is True
    assert response.json()["title"] == "Study"
    assert response.json()["description"] == "Module 5"

    # description can be cleared with null...
    response = client.patch(f"/tasks/{task['id']}", json={"description": None}, headers=headers)
    assert response.status_code == 200
    assert response.json()["description"] is None

    # ...but title and completed can't be null
    assert client.patch(f"/tasks/{task['id']}", json={"title": None}, headers=headers).status_code == 422
    assert client.patch(f"/tasks/{task['id']}", json={"completed": None}, headers=headers).status_code == 422


def test_invalid_task_data_returns_422(client):
    headers = register_and_login(client, "alice")
    assert client.post("/tasks/", json={"title": ""}, headers=headers).status_code == 422
    assert client.post("/tasks/", json={"title": "x" * 201}, headers=headers).status_code == 422


def test_delete_task(client):
    headers = register_and_login(client, "alice")
    task = client.post("/tasks/", json={"title": "Delete me"}, headers=headers).json()

    response = client.delete(f"/tasks/{task['id']}", headers=headers)

    assert response.status_code == 200
    assert response.json() == {"message": f"Task {task['id']} deleted"}
    assert client.get(f"/tasks/{task['id']}", headers=headers).status_code == 404


def test_users_cannot_see_or_change_each_others_tasks(client):
    alice = register_and_login(client, "alice")
    task_id = client.post("/tasks/", json={"title": "Private"}, headers=alice).json()["id"]
    bob = register_and_login(client, "bobby")

    # alice can see it
    assert client.get(f"/tasks/{task_id}", headers=alice).status_code == 200

    # bob gets 404 for everything - same as if it didn't exist
    assert client.get("/tasks/", headers=bob).json() == []
    assert client.get(f"/tasks/{task_id}", headers=bob).status_code == 404
    assert client.patch(f"/tasks/{task_id}", json={"title": "Hacked"}, headers=bob).status_code == 404
    assert client.delete(f"/tasks/{task_id}", headers=bob).status_code == 404
    assert client.get(f"/tasks/{task_id}/suggest", headers=bob).status_code == 404

    # and alice's task wasn't touched
    assert client.get(f"/tasks/{task_id}", headers=alice).json()["title"] == "Private"


def test_suggest_returns_mock_ai(client):
    headers = register_and_login(client, "alice")
    task = client.post("/tasks/", json={"title": "Plan my week"}, headers=headers).json()

    response = client.get(f"/tasks/{task['id']}/suggest", headers=headers)

    assert response.status_code == 200
    data = response.json()
    assert data["task_id"] == task["id"]
    assert data["task_title"] == "Plan my week"
    assert data["source"] == "mock-ai"
    assert data["suggestion"] and data["note"]


def test_task_created_notification_runs(client, capsys):
    headers = register_and_login(client, "alice")

    response = client.post("/tasks/", json={"title": "Write tests"}, headers=headers)

    assert response.status_code == 201
    # TestClient waits for background tasks, so the print already happened
    output = capsys.readouterr().out
    assert f"Task {response.json()['id']} created: Write tests" in output
