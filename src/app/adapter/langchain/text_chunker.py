from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

from app.application.ports.text_chunker import TextChunker
from app.domain.document_chunk import TextChunk

HEADERS = [("#", "h1"), ("##", "h2"), ("###", "h3")]


class LangChainTextChunker(TextChunker):
    def __init__(self, chunk_size: int = 800, chunk_overlap: int = 100) -> None:
        self._header_splitter = MarkdownHeaderTextSplitter(headers_to_split_on=HEADERS)
        self._text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
            keep_separator="end",
        )

    def split(self, markdown: str) -> list[TextChunk]:
        chunks: list[TextChunk] = []

        for section in self._header_splitter.split_text(markdown):
            headings = tuple(
                section.metadata[level] for _, level in HEADERS if level in section.metadata
            )
            for text in self._text_splitter.split_text(section.page_content):
                chunks.append(TextChunk(text=text, headings=headings))

        return chunks
