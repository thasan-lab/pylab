"""Embeddings wrapper that logs each embedding API call."""

from langchain_core.embeddings import Embeddings


class LoggingEmbeddings(Embeddings):
    """Wraps an embeddings model and prints each embedding API call."""

    def __init__(self, inner: Embeddings) -> None:
        self._inner = inner
        self.calls = 0

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        self.calls += 1
        print(f"   -> API call #{self.calls}: embedding {len(texts)} chunk(s)")
        return self._inner.embed_documents(texts)

    def embed_query(self, text: str) -> list[float]:
        return self._inner.embed_query(text)
