"""Read documents from a location and split them into chunks."""

from pathlib import Path

from langchain_community.document_loaders import (
    DirectoryLoader,
    TextLoader,
)
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

import config

# Fixed folder structure — not configurable.
SOURCE_DIR = "docs"


class Ingestor:
    """Load documents from a directory and split them into chunks."""

    def __init__(
        self,
        glob_pattern: str = config.GLOB_PATTERN,
        chunk_size: int = config.CHUNK_SIZE,
        chunk_overlap: int = config.CHUNK_OVERLAP,
    ) -> None:
        self.source_dir = SOURCE_DIR
        self.glob_pattern = glob_pattern
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

    def load(self) -> list[Document]:
        """Read raw documents from the source directory."""
        if not Path(self.source_dir).exists():
            raise FileNotFoundError(f"Source directory not found: {self.source_dir}")

        loader = DirectoryLoader(
            self.source_dir,
            glob=self.glob_pattern,
            loader_cls=TextLoader,
            loader_kwargs={"encoding": "utf-8"},
            show_progress=True,
        )
        return loader.load()

    def split(self, documents: list[Document]) -> list[Document]:
        """Split documents into overlapping chunks."""
        return self.splitter.split_documents(documents)

    def ingest(self) -> list[Document]:
        """Load and split in one step; returns chunked documents."""
        return self.split(self.load())
