def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_register_login_and_me(client):
    # register - 201, and no password or hash in the response
    response = client.post("/auth/register", json={
        "username": "anthony", "email": "anthony@example.com", "password": "password123",
    })
    assert response.status_code == 201, response.text
    user = response.json()
    assert user["username"] == "anthony"
    assert "password" not in user and "hashed_password" not in user

    # log in with form fields - 200 and a bearer token
    response = client.post("/auth/token", data={"username": "anthony", "password": "password123"})
    assert response.status_code == 200, response.text
    assert response.json()["token_type"] == "bearer"
    token = response.json()["access_token"]

    # use the token on /auth/me
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["email"] == "anthony@example.com"


def test_duplicate_username_and_email_return_409(client):
    client.post("/auth/register", json={
        "username": "anthony", "email": "anthony@example.com", "password": "password123",
    })

    same_username = client.post("/auth/register", json={
        "username": "anthony", "email": "other@example.com", "password": "password123",
    })
    assert same_username.status_code == 409
    assert same_username.json()["error"] == "DuplicateError"
    assert same_username.json()["status_code"] == 409

    same_email = client.post("/auth/register", json={
        "username": "someone", "email": "anthony@example.com", "password": "password123",
    })
    assert same_email.status_code == 409


def test_wrong_password_returns_401(client):
    client.post("/auth/register", json={
        "username": "anthony", "email": "anthony@example.com", "password": "password123",
    })
    response = client.post("/auth/token", data={"username": "anthony", "password": "wrongpass1"})
    assert response.status_code == 401


def test_password_rules_return_422(client):
    too_short = client.post("/auth/register", json={
        "username": "anthony", "email": "anthony@example.com", "password": "short",
    })
    assert too_short.status_code == 422

    # 73 bytes - over bcrypt's 72 byte limit, should be rejected, not cut off
    too_long = client.post("/auth/register", json={
        "username": "anthony", "email": "anthony@example.com", "password": "a" * 73,
    })
    assert too_long.status_code == 422


def test_protected_routes_need_a_valid_token(client):
    assert client.get("/auth/me").status_code == 401
    assert client.get("/tasks/").status_code == 401
    bad = {"Authorization": "Bearer not-a-real-token"}
    assert client.get("/tasks/", headers=bad).status_code == 401
