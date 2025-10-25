def test_delete_self_transfers_items_to_lowest_active_user(
    client, create_user_and_token, auth_headers
):
    uid1, token1 = create_user_and_token(email="one@example.com")
    uid2, token2 = create_user_and_token(email="two@example.com")
    uid3, token3 = create_user_and_token(email="three@example.com")

    for idx in range(3):
        client.post(
            f"/users/{uid3}/items/",
            headers=auth_headers(token3),
            json={"title": f"T{idx}", "description": "transfer"},
        )

    response = client.delete(f"/users/{uid3}", headers=auth_headers(token3))
    assert response.status_code == 204

    items_response = client.get("/items/", headers=auth_headers(token1))
    assert items_response.status_code == 200
    payload = items_response.json()
    assert payload
    assert all(item["owner_id"] == uid1 for item in payload)


def test_delete_self_conflict_when_no_other_active_user(client, create_user_and_token, auth_headers):
    uid, token = create_user_and_token(email="solo@example.com")
    response = client.delete(f"/users/{uid}", headers=auth_headers(token))
    assert response.status_code == 409


def test_delete_other_user_forbidden(client, create_user_and_token, auth_headers):
    uid1, token1 = create_user_and_token(email="alpha@example.com")
    uid2, token2 = create_user_and_token(email="bravo@example.com")

    response = client.delete(f"/users/{uid1}", headers=auth_headers(token2))
    assert response.status_code == 403


def test_delete_nonexistent_user_returns_404(client, create_user_and_token, auth_headers):
    uid, token = create_user_and_token(email="existent@example.com")
    response = client.delete("/users/999", headers=auth_headers(token))
    assert response.status_code == 404
