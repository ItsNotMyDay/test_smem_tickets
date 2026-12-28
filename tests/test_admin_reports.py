def test_employee_cannot_open_admin_users(api, base_url, employee):
    response = api.get(
        f"{base_url}/api/admin/users",
        headers=employee["headers"],
    )

    assert response.status_code == 403


def test_admin_can_open_users(api, base_url, admin_headers):
    response = api.get(
        f"{base_url}/api/admin/users",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_employee_can_read_report_summary(api, base_url, employee):
    response = api.get(
        f"{base_url}/api/reports/summary",
        headers=employee["headers"],
    )

    assert response.status_code == 200
    assert "total" in response.json()
    assert "statuses" in response.json()
    assert "priorities" in response.json()


def test_employee_cannot_export_report(api, base_url, employee):
    response = api.get(
        f"{base_url}/api/reports/export.csv",
        headers=employee["headers"],
    )

    assert response.status_code == 403


def test_admin_can_export_report(api, base_url, admin_headers):
    response = api.get(
        f"{base_url}/api/reports/export.csv",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert "text/csv" in response.headers["Content-Type"]
    assert "Номер" in response.text


def test_employee_cannot_read_admin_config(api, base_url, employee):
    response = api.get(
        f"{base_url}/api/admin/config",
        headers=employee["headers"],
    )

    assert response.status_code == 403


def test_admin_config_does_not_return_api_key(api, base_url, admin_headers):
    response = api.get(
        f"{base_url}/api/admin/config",
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert "api_key" not in response.json()
    assert "api_key_configured" in response.json()


def test_admin_can_read_sla(api, base_url, admin_headers):
    response = api.get(
        f"{base_url}/api/admin/sla",
        headers=admin_headers,
    )

    assert response.status_code == 200
    priorities = [item["priority"] for item in response.json()]
    assert priorities == ["P1", "P2", "P3", "P4"]
