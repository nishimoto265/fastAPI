def test_created_token_authenticates_subsequent_requests(
    client, create_user_and_token, auth_headers
):
    user_id, token = create_user_and_token(email="logan@example.com")

    response = client.get("/users/", headers=auth_headers(token))
    assert response.status_code == 200, response.text
    users = response.json()
    assert any(user["id"] == user_id for user in users)


def test_protected_endpoints_require_token(client, create_user_and_token):
    user_id, _ = create_user_and_token(email="storm@example.com")

    def assert_unauthorized(method, path, **kwargs):
        response = getattr(client, method)(path, **kwargs)
        assert response.status_code == 401, f"{method.upper()} {path} should require auth"

    assert_unauthorized("get", "/users/")
    assert_unauthorized("get", f"/users/{user_id}")
    assert_unauthorized("get", "/items/")
    assert_unauthorized("get", "/me/items")
    assert_unauthorized(
        "post",
        f"/users/{user_id}/items/",
        json={"title": "alpha", "description": "test"},
    )


def test_invalid_token_rejected(client, create_user_and_token):
    create_user_and_token(email="rogue@example.com")
    response = client.get("/users/", headers={"X-API-TOKEN": "totally-invalid-token"})
    assert response.status_code == 401


def test_inactive_user_token_rejected(client, create_user_and_token, auth_headers):
    create_user_and_token(email="keeper@example.com")
    target_id, target_token = create_user_and_token(email="inactive@example.com")

    delete_response = client.delete(
        f"/users/{target_id}", headers=auth_headers(target_token)
    )
    assert delete_response.status_code == 204

    response = client.get("/users/", headers=auth_headers(target_token))
    assert response.status_code == 401
