"""Persistent Chroma vector store: create if missing, and clear."""

from pathlib import Path

from langchain_chroma import Chroma

# Fixed folder structure and collection — not configurable.
PERSIST_DIR = "chromastore"
COLLECTION_NAME = "rag"


class VectorStore:
    """Manage the lifecycle of a persistent Chroma collection."""

    def __init__(
        self,
        embedding_function,
    ) -> None:
        self.persist_dir = PERSIST_DIR
        self.collection_name = COLLECTION_NAME
        self.embedding_function = embedding_function

    def create_store(self) -> Chroma:
        """Load the store, creating it on disk if it does not exist."""
        Path(self.persist_dir).mkdir(parents=True, exist_ok=True)
        return Chroma(
            collection_name=self.collection_name,
            embedding_function=self.embedding_function,
            persist_directory=self.persist_dir,
        )

    def clear(self) -> None:
        """Delete all embeddings from the collection."""
        self.create_store().reset_collection()
