import os
import uuid

import pytest
import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("BASE_URL", "http://localhost:8080").rstrip("/")
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "15"))


@pytest.fixture(scope="session")
def api():
    client = requests.Session()

    try:
        response = client.get(
            f"{BASE_URL}/api/health",
            timeout=REQUEST_TIMEOUT,
        )
        assert response.status_code == 200, response.text
    except requests.RequestException as error:
        pytest.fail(f"API недоступен по адресу {BASE_URL}: {error}")

    yield client
    client.close()


@pytest.fixture(scope="session")
def admin_headers(api):
    email = os.getenv("ADMIN_EMAIL")
    password = os.getenv("ADMIN_PASSWORD")

    if not email or not password or password == "CHANGE_ME":
        pytest.fail("Укажите ADMIN_EMAIL и ADMIN_PASSWORD в .env")

    response = api.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": email, "password": password},
        timeout=REQUEST_TIMEOUT,
    )
    assert response.status_code == 200, response.text

    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def create_user(api, admin_headers):
    created_user_ids = []

    def _create(role):
        email = f"qa-{role}-{uuid.uuid4().hex[:8]}@test.local"
        password = "InternTest123!"

        response = api.post(
            f"{BASE_URL}/api/admin/users",
            headers=admin_headers,
            json={
                "name": f"Тестовый пользователь {role}",
                "email": email,
                "password": password,
                "department": "QA",
                "roles": [role],
            },
            timeout=REQUEST_TIMEOUT,
        )
        assert response.status_code == 201, response.text

        login_response = api.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": email, "password": password},
            timeout=REQUEST_TIMEOUT,
        )
        assert login_response.status_code == 200, login_response.text

        token = login_response.json()["access_token"]
        user_id = response.json()["id"]
        created_user_ids.append(user_id)

        return {
            "id": user_id,
            "email": email,
            "password": password,
            "headers": {"Authorization": f"Bearer {token}"},
        }

    yield _create

    for user_id in created_user_ids:
        api.patch(
            f"{BASE_URL}/api/admin/users/{user_id}",
            headers=admin_headers,
            json={"is_active": False},
            timeout=REQUEST_TIMEOUT,
        )


@pytest.fixture(scope="session")
def employee(create_user):
    return create_user("employee")


@pytest.fixture(scope="session")
def other_employee(create_user):
    return create_user("employee")


@pytest.fixture(scope="session")
def specialist(create_user):
    return create_user("specialist")


@pytest.fixture(scope="session")
def category(api, employee):
    response = api.get(
        f"{BASE_URL}/api/catalog/categories",
        headers=employee["headers"],
        timeout=REQUEST_TIMEOUT,
    )
    assert response.status_code == 200, response.text

    categories = response.json()
    assert categories
    return categories[0]


@pytest.fixture(scope="session")
def base_url():
    return BASE_URL
