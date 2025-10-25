def test_me_items_returns_only_current_user_items(
    client, create_user_and_token, auth_headers
):
    user_a_id, token_a = create_user_and_token(email="a@example.com")
    user_b_id, token_b = create_user_and_token(email="b@example.com")

    client.post(
        f"/users/{user_a_id}/items/",
        headers=auth_headers(token_a),
        json={"title": "A1", "description": "first"},
    )
    client.post(
        f"/users/{user_a_id}/items/",
        headers=auth_headers(token_a),
        json={"title": "A2", "description": "second"},
    )

    client.post(
        f"/users/{user_b_id}/items/",
        headers=auth_headers(token_b),
        json={"title": "B1", "description": "other"},
    )

    response_a = client.get("/me/items", headers=auth_headers(token_a))
    assert response_a.status_code == 200
    titles_a = {item["title"] for item in response_a.json()}
    assert titles_a == {"A1", "A2"}

    response_b = client.get("/me/items", headers=auth_headers(token_b))
    assert response_b.status_code == 200
    titles_b = {item["title"] for item in response_b.json()}
    assert titles_b == {"B1"}


def test_me_items_requires_auth(client):
    response = client.get("/me/items")
    assert response.status_code == 401


def test_create_item_requires_auth_and_succeeds_with_valid_token(
    client, create_user_and_token, auth_headers
):
    user_id, token = create_user_and_token(email="items@example.com")

    unauthorized_response = client.post(
        f"/users/{user_id}/items/",
        json={"title": "NoAuth", "description": "fail"},
    )
    assert unauthorized_response.status_code == 401

    authorized_response = client.post(
        f"/users/{user_id}/items/",
        headers=auth_headers(token),
        json={"title": "WithAuth", "description": "ok"},
    )
    assert authorized_response.status_code == 200
    payload = authorized_response.json()
    assert payload["owner_id"] == user_id
    assert payload["title"] == "WithAuth"
    assert payload["description"] == "ok"


def test_health_check_open_without_auth(client):
    response = client.get("/health-check")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
