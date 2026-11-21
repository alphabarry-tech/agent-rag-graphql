from fastapi.testclient import TestClient


def test_admin_page_is_served(client: TestClient) -> None:
    response = client.get("/admin/")

    assert response.status_code == 200
    assert "Gestion des documents" in response.text
