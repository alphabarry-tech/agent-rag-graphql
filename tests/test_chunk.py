from app.adapter.langchain.text_chunker import LangChainTextChunker
from app.domain.document_chunk import TextChunk

MARKDOWN = """# Politique de retour

## Délai

Vous disposez de 30 jours pour retourner un article.

## Remboursement

Le remboursement est effectué sous 14 jours.
"""


def test_split_keeps_markdown_headings() -> None:
    chunks = LangChainTextChunker().split(MARKDOWN)

    assert chunks == [
        TextChunk(
            text="Vous disposez de 30 jours pour retourner un article.",
            headings=("Politique de retour", "Délai"),
        ),
        TextChunk(
            text="Le remboursement est effectué sous 14 jours.",
            headings=("Politique de retour", "Remboursement"),
        ),
    ]


def test_long_section_is_split_and_keeps_its_headings() -> None:
    sentence = "Le remboursement est effectué sous 14 jours après réception. "
    markdown = "# Retours\n\n## Remboursement\n\n" + sentence * 5

    chunks = LangChainTextChunker(chunk_size=120, chunk_overlap=0).split(markdown)

    assert len(chunks) > 1
    assert all(len(chunk.text) <= 120 for chunk in chunks)
    assert all(chunk.headings == ("Retours", "Remboursement") for chunk in chunks)


def test_blank_text_produces_no_chunk() -> None:
    assert LangChainTextChunker().split("   ") == []
