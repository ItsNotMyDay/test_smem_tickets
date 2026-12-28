import pytest


def test_health(api, base_url):
    response = api.get(f"{base_url}/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_login_with_wrong_password(api, base_url, employee):
    response = api.post(
        f"{base_url}/api/auth/login",
        json={
            "email": employee["email"],
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401


def test_profile_requires_auth(api, base_url):
    response = api.get(f"{base_url}/api/auth/me")

    assert response.status_code == 401


def test_profile_returns_current_user(api, base_url, employee):
    response = api.get(
        f"{base_url}/api/auth/me",
        headers=employee["headers"],
    )

    assert response.status_code == 200
    assert response.json()["email"] == employee["email"]


def test_categories_require_auth(api, base_url, employee):
    response_without_token = api.get(f"{base_url}/api/catalog/categories")
    response_with_token = api.get(
        f"{base_url}/api/catalog/categories",
        headers=employee["headers"],
    )

    assert response_without_token.status_code == 401
    assert response_with_token.status_code == 200
    assert len(response_with_token.json()) > 0
