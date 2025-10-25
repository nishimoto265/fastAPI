def test_create_user_returns_token_and_user_payload(test_db, client):
    response = client.post(
        "/users/",
        json={"email": "deadpool@example.com", "password": "chimichangas4life"},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert "user" in data and "api_token" in data
    user = data["user"]
    token = data["api_token"]
    assert user["email"] == "deadpool@example.com"
    assert "id" in user
    assert isinstance(token, str) and len(token) > 0
