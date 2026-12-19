"""Command-line app for the RAG store.

On start it creates (or loads) the vector DB. Then:
  load  - read docs, split, and embed them (logs each API call + file)
  exit  - quit
"""

from collections import defaultdict

from langchain_ollama import ChatOllama, OllamaEmbeddings

import config
from chat import run_ask
from ingestor import Ingestor
from logging_embeddings import LoggingEmbeddings
from vector_store import VectorStore


def run_load(store, embeddings: LoggingEmbeddings) -> None:
    """Load documents from the source folder and embed them per file."""
    ingestor = Ingestor()
    print(f"Reading documents from '{ingestor.source_dir}'...")
    documents = ingestor.load()

    if not documents:
        print("No documents found. Nothing to embed.")
        return

    print("Removing previous embeddings...")
    store.reset_collection()

    chunks = ingestor.split(documents)
    embed_and_report(store, chunks, embeddings)


def embed_and_report(store, chunks, embeddings: LoggingEmbeddings) -> None:
    """Embed chunks file by file, printing progress for each file."""
    # Group chunks by their source file so we can report per-file progress.
    by_file: dict[str, list] = defaultdict(list)
    for chunk in chunks:
        by_file[chunk.metadata.get("source", "unknown")].append(chunk)

    for path, file_chunks in by_file.items():
        print(f"\nEmbedding: {path} ({len(file_chunks)} chunk(s))")
        store.add_documents(file_chunks)
        print("   stored.")

    print(
        f"\nDone. Embedded {len(chunks)} chunk(s) from {len(by_file)} file(s) "
        f"in {embeddings.calls} API call(s)."
    )


def main() -> None:
    embeddings = LoggingEmbeddings(OllamaEmbeddings(model=config.EMBEDDING_MODEL))

    vector_store = VectorStore(embedding_function=embeddings)
    store = vector_store.create_store()
    llm = ChatOllama(model=config.LLM_MODEL)
    print(f"Vector DB ready (collection '{vector_store.collection_name}').")
    print("Commands: load | ask | exit")

    while True:
        try:
            command = input("\n> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if command == "load":
            run_load(store, embeddings)
        elif command == "ask":
            run_ask(store, llm)
        elif command in ("exit", "quit", "q"):
            break
        elif command == "":
            continue
        else:
            print(f"Unknown command: '{command}'. Try 'load', 'ask', or 'exit'.")

    print("Bye.")


if __name__ == "__main__":
    main()
