"""Crée et publie les documents de test de data/documents via l'API REST.

L'API doit être lancée :  uv run uvicorn app.main:app --reload
Puis :                    uv run python scripts/seed_documents.py

Le script peut être relancé : un document déjà publié est ignoré.
La publication calcule les embeddings, donc appelle réellement Voyage.
"""

import argparse
from pathlib import Path

import httpx

DOCUMENTS_DIRECTORY = Path(__file__).resolve().parent.parent / "data" / "documents"

CATEGORIES = {
    "retours": "returns",
    "livraison": "shipping",
    "paiement": "payment",
    "garantie": "warranty",
    "faq": "faq",
}


def read_title(markdown: str, path: Path) -> str:
    for line in markdown.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    raise ValueError(f"{path.name} : aucun titre « # » trouvé")


def find_document(client: httpx.Client, title: str) -> dict:
    response = client.get("/documents", params={"title_contains": title, "limit": 100})
    response.raise_for_status()
    for document in response.json():
        if document["title"].casefold() == title.casefold():
            return document
    raise LookupError(f"Document « {title} » introuvable")


def seed_document(client: httpx.Client, path: Path) -> str:
    content = path.read_text(encoding="utf-8")
    title = read_title(content, path)

    response = client.post(
        "/documents",
        json={"title": title, "category": CATEGORIES[path.stem], "content": content},
    )
    if response.status_code == 409:
        document = find_document(client, title)
    else:
        response.raise_for_status()
        document = response.json()

    if document["status"] == "published":
        return f"déjà publié   {title}"
    if document["status"] == "archived":
        return f"archivé       {title} (ignoré)"

    response = client.post(f"/documents/{document['id']}/publish")
    response.raise_for_status()
    return f"publié        {title}"


def seed(client: httpx.Client, directory: Path = DOCUMENTS_DIRECTORY) -> list[str]:
    return [seed_document(client, path) for path in sorted(directory.glob("*.md"))]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    arguments = parser.parse_args()

    # La publication appelle Voyage : on laisse un délai confortable.
    with httpx.Client(base_url=arguments.base_url, timeout=60) as client:
        for line in seed(client):
            print(line)


if __name__ == "__main__":
    main()
