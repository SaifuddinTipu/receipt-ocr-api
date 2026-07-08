import io
import pytest
from unittest.mock import patch, MagicMock
from httpx import AsyncClient


def make_image_file(filename: str = "receipt.jpg", content: bytes = b"fake-image-data"):
    return ("file", (filename, io.BytesIO(content), "image/jpeg"))


@pytest.mark.asyncio
async def test_upload_receipt_success(client: AsyncClient, auth_headers: dict):
    mock_task = MagicMock()
    mock_task.id = "mock-task-id-123"

    with patch("app.routers.receipts.process_receipt") as mock_process:
        mock_process.delay.return_value = mock_task
        resp = await client.post(
            "/receipts/upload",
            files=[make_image_file()],
            headers=auth_headers,
        )

    assert resp.status_code == 202
    data = resp.json()
    assert data["status"] == "pending"
    assert data["job_id"] == "mock-task-id-123"
    assert "id" in data


@pytest.mark.asyncio
async def test_upload_requires_auth(client: AsyncClient):
    resp = await client.post(
        "/receipts/upload",
        files=[make_image_file()],
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_upload_invalid_extension(client: AsyncClient, auth_headers: dict):
    resp = await client.post(
        "/receipts/upload",
        files=[make_image_file("doc.exe", b"binary")],
        headers=auth_headers,
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_list_receipts_empty(client: AsyncClient):
    await client.post("/auth/register", json={
        "email": "empty_receipts@example.com",
        "password": "password123",
        "full_name": "Empty User",
    })
    resp = await client.post("/auth/login", data={
        "username": "empty_receipts@example.com",
        "password": "password123",
    })
    headers = {"Authorization": f"Bearer {resp.json()['access_token']}"}

    list_resp = await client.get("/receipts", headers=headers)
    assert list_resp.status_code == 200
    assert list_resp.json() == []


@pytest.mark.asyncio
async def test_get_receipt_not_found(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/receipts/nonexistent-id-0000", headers=auth_headers)
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_get_receipt_other_user_forbidden(client: AsyncClient, auth_headers: dict, second_user_headers: dict):
    mock_task = MagicMock()
    mock_task.id = "task-abc"

    with patch("app.routers.receipts.process_receipt") as mock_process:
        mock_process.delay.return_value = mock_task
        upload_resp = await client.post(
            "/receipts/upload",
            files=[make_image_file("receipt2.png")],
            headers=auth_headers,
        )

    receipt_id = upload_resp.json()["id"]

    resp = await client.get(f"/receipts/{receipt_id}", headers=second_user_headers)
    assert resp.status_code == 403
