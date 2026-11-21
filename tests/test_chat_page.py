from fastapi.testclient import TestClient


def test_chat_page_is_served(client: TestClient) -> None:
    response = client.get("/assistant/")

    assert response.status_code == 200
    assert "Assistant service client" in response.text
