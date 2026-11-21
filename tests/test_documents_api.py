from uuid import uuid4

from fastapi.testclient import TestClient

PAYLOAD = {"title": "Politique de retour", "category": "returns", "content": "30 jours."}


def create_document(client: TestClient) -> dict:
    response = client.post("/documents", json=PAYLOAD)
    assert response.status_code == 201
    return response.json()


def test_create_document(client: TestClient) -> None:
    document = create_document(client)
    assert document["title"] == "Politique de retour"
    assert document["status"] == "draft"
    assert document["is_searchable"] is False


def test_duplicate_title_returns_409(client: TestClient) -> None:
    create_document(client)
    response = client.post("/documents", json={**PAYLOAD, "title": "POLITIQUE DE RETOUR"})
    assert response.status_code == 409


def test_invalid_category_returns_422(client: TestClient) -> None:
    response = client.post("/documents", json={**PAYLOAD, "category": "nope"})
    assert response.status_code == 422


def test_unknown_document_returns_404(client: TestClient) -> None:
    assert client.get(f"/documents/{uuid4()}").status_code == 404


def test_publish_makes_document_searchable(client: TestClient) -> None:
    document = create_document(client)
    response = client.post(f"/documents/{document['id']}/publish")
    assert response.status_code == 200
    assert response.json()["is_searchable"] is True


def test_archived_document_cannot_be_updated(client: TestClient) -> None:
    document = create_document(client)
    client.post(f"/documents/{document['id']}/archive")
    response = client.put(f"/documents/{document['id']}/content", json={"content": "Nouveau"})
    assert response.status_code == 409


def test_list_filters_by_status(client: TestClient) -> None:
    document = create_document(client)
    assert client.get("/documents", params={"status": "published"}).json() == []
    client.post(f"/documents/{document['id']}/publish")
    published = client.get("/documents", params={"status": "published"}).json()
    assert [d["id"] for d in published] == [document["id"]]
