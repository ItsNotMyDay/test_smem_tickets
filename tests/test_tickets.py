import uuid

import pytest


def create_ticket(api, base_url, headers, subject="Тестовая заявка", files=None, key=None):
    request_headers = headers.copy()

    if key:
        request_headers["Idempotency-Key"] = key

    response = api.post(
        f"{base_url}/api/tickets",
        headers=request_headers,
        data={
            "subject": subject,
            "description": "Описание тестовой заявки",
        },
        files=files,
    )

    assert response.status_code == 201, response.text
    return response.json()


@pytest.mark.parametrize(
    "subject, description",
    [
        (" ", "Описание проблемы"),
        ("Тема заявки", " "),
    ],
)
def test_ticket_requires_subject_and_description(api, base_url, employee, subject, description):
    response = api.post(
        f"{base_url}/api/tickets",
        headers=employee["headers"],
        data={"subject": subject, "description": description},
    )

    assert response.status_code == 422


def test_employee_can_create_ticket(api, base_url, employee):
    ticket = create_ticket(api, base_url, employee["headers"])

    response = api.get(
        f"{base_url}/api/tickets/{ticket['id']}",
        headers=employee["headers"],
    )

    assert response.status_code == 200
    assert response.json()["subject"] == "Тестовая заявка"
    assert response.json()["requester"]["email"] == employee["email"]


def test_employee_sees_only_own_tickets(api, base_url, employee, other_employee):
    ticket = create_ticket(api, base_url, employee["headers"])

    own_list = api.get(
        f"{base_url}/api/tickets",
        headers=employee["headers"],
    )
    other_list = api.get(
        f"{base_url}/api/tickets",
        headers=other_employee["headers"],
    )

    assert own_list.status_code == 200
    assert other_list.status_code == 200
    assert ticket["id"] in [item["id"] for item in own_list.json()]
    assert ticket["id"] not in [item["id"] for item in other_list.json()]


def test_employee_cannot_open_another_users_ticket(api, base_url, employee, other_employee):
    ticket = create_ticket(api, base_url, employee["headers"])

    response = api.get(
        f"{base_url}/api/tickets/{ticket['id']}",
        headers=other_employee["headers"],
    )

    assert response.status_code == 403


def test_idempotency_key_does_not_create_duplicate(api, base_url, employee):
    key = uuid.uuid4().hex

    first_ticket = create_ticket(
        api, base_url, employee["headers"], key=key
    )
    second_response = api.post(
        f"{base_url}/api/tickets",
        headers={
            **employee["headers"],
            "Idempotency-Key": key,
        },
        data={
            "subject": "Повторная заявка",
            "description": "Повторный запрос с тем же ключом",
        },
    )

    assert second_response.status_code == 201
    assert second_response.json()["id"] == first_ticket["id"]


def test_idempotency_key_cannot_be_used_by_another_user(
    api, base_url, employee, other_employee
):
    key = uuid.uuid4().hex
    create_ticket(api, base_url, employee["headers"], key=key)

    response = api.post(
        f"{base_url}/api/tickets",
        headers={
            **other_employee["headers"],
            "Idempotency-Key": key,
        },
        data={
            "subject": "Другая заявка",
            "description": "Запрос другого пользователя",
        },
    )

    assert response.status_code == 409


def test_employee_cannot_change_ticket_status(api, base_url, employee):
    ticket = create_ticket(api, base_url, employee["headers"])

    response = api.patch(
        f"{base_url}/api/tickets/{ticket['id']}/status",
        headers=employee["headers"],
        json={"status": "IN_PROGRESS"},
    )

    assert response.status_code == 403


def test_invalid_ticket_status_transition(api, base_url, employee, admin_headers):
    ticket = create_ticket(api, base_url, employee["headers"])

    response = api.patch(
        f"{base_url}/api/tickets/{ticket['id']}/status",
        headers=admin_headers,
        json={"status": "CLOSED"},
    )

    assert response.status_code == 409


def test_ticket_lifecycle_and_notifications(
    api, base_url, employee, admin_headers
):
    ticket = create_ticket(api, base_url, employee["headers"])
    ticket_url = f"{base_url}/api/tickets/{ticket['id']}"

    in_progress = api.patch(
        f"{ticket_url}/status",
        headers=admin_headers,
        json={"status": "IN_PROGRESS"},
    )
    assert in_progress.status_code == 200
    assert in_progress.json()["status"] == "IN_PROGRESS"

    resolved = api.patch(
        f"{ticket_url}/status",
        headers=admin_headers,
        json={
            "status": "RESOLVED",
            "resolution": "Проблема устранена",
        },
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "RESOLVED"

    feedback = api.post(
        f"{ticket_url}/feedback",
        headers=employee["headers"],
        json={"decision": "confirm", "comment": "Решение подтверждаю"},
    )
    assert feedback.status_code == 200
    assert feedback.json()["status"] == "CLOSED"

    notifications = api.get(
        f"{base_url}/api/notifications",
        headers=employee["headers"],
    )
    assert notifications.status_code == 200

    ticket_notifications = [
        item for item in notifications.json()
        if item["ticket_id"] == ticket["id"]
    ]
    assert ticket_notifications

    notification_id = ticket_notifications[0]["id"]
    mark_read = api.patch(
        f"{base_url}/api/notifications/{notification_id}/read",
        headers=employee["headers"],
    )
    assert mark_read.status_code == 200
    assert mark_read.json()["ok"] is True

    updated_notifications = api.get(
        f"{base_url}/api/notifications",
        headers=employee["headers"],
    )
    assert any(
        item["id"] == notification_id and item["is_read"]
        for item in updated_notifications.json()
    )

    message = api.post(
        f"{ticket_url}/messages",
        headers=employee["headers"],
        json={"content": "Сообщение после закрытия"},
    )
    assert message.status_code == 409


def test_employee_can_add_message(api, base_url, employee):
    ticket = create_ticket(api, base_url, employee["headers"])

    response = api.post(
        f"{base_url}/api/tickets/{ticket['id']}/messages",
        headers=employee["headers"],
        json={"content": "Дополнительная информация"},
    )

    assert response.status_code == 200

    details = api.get(
        f"{base_url}/api/tickets/{ticket['id']}",
        headers=employee["headers"],
    )
    assert details.status_code == 200
    assert any(
        item["content"] == "Дополнительная информация"
        for item in details.json()["messages"]
    )


def test_attachment_download_and_access(api, base_url, employee, other_employee):
    file_data = ("test.txt", b"test attachment", "text/plain")
    ticket = create_ticket(
        api,
        base_url,
        employee["headers"],
        files=[("files", file_data)],
    )

    details = api.get(
        f"{base_url}/api/tickets/{ticket['id']}",
        headers=employee["headers"],
    )
    assert details.status_code == 200
    assert len(details.json()["attachments"]) == 1

    attachment_id = details.json()["attachments"][0]["id"]
    attachment_url = f"{base_url}/api/attachments/{attachment_id}"

    download = api.get(attachment_url, headers=employee["headers"])
    forbidden = api.get(attachment_url, headers=other_employee["headers"])

    assert download.status_code == 200
    assert download.content == b"test attachment"
    assert forbidden.status_code == 403
