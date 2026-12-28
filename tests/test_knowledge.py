def create_knowledge(api, base_url, headers, category_id, status="DRAFT"):
    response = api.post(
        f"{base_url}/api/knowledge",
        headers=headers,
        json={
            "title": "Тестовая статья",
            "category_id": category_id,
            "problem": "Описание тестовой проблемы",
            "resolution": "Описание способа решения",
            "keywords": "тест, проверка",
            "steps": ["Первый шаг", "Второй шаг"],
            "status": status,
        },
    )
    return response


def test_employee_cannot_create_knowledge(api, base_url, employee, category):
    response = create_knowledge(
        api,
        base_url,
        employee["headers"],
        category["id"],
    )

    assert response.status_code == 403


def test_specialist_can_create_draft_and_employee_cannot_see_it(
    api, base_url, employee, specialist, category
):
    response = create_knowledge(
        api,
        base_url,
        specialist["headers"],
        category["id"],
    )

    assert response.status_code == 201
    entry_id = response.json()["id"]

    employee_entries = api.get(
        f"{base_url}/api/knowledge",
        headers=employee["headers"],
    )
    specialist_entries = api.get(
        f"{base_url}/api/knowledge",
        headers=specialist["headers"],
    )

    assert employee_entries.status_code == 200
    assert specialist_entries.status_code == 200
    assert entry_id not in [item["id"] for item in employee_entries.json()]
    assert entry_id in [item["id"] for item in specialist_entries.json()]


def test_admin_can_publish_knowledge(
    api, base_url, employee, specialist, category, admin_headers
):
    response = create_knowledge(
        api,
        base_url,
        specialist["headers"],
        category["id"],
    )
    assert response.status_code == 201
    entry_id = response.json()["id"]

    update = api.put(
        f"{base_url}/api/knowledge/{entry_id}",
        headers=admin_headers,
        json={
            "title": "Опубликованная тестовая статья",
            "category_id": category["id"],
            "problem": "Описание тестовой проблемы",
            "resolution": "Описание способа решения",
            "keywords": "тест",
            "steps": ["Шаг"],
            "status": "PUBLISHED",
        },
    )

    assert update.status_code == 200
    assert update.json()["status"] == "PUBLISHED"

    employee_entries = api.get(
        f"{base_url}/api/knowledge",
        headers=employee["headers"],
    )

    assert entry_id in [item["id"] for item in employee_entries.json()]
