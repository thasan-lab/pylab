"""Interactive retrieval-augmented Q&A over the vector store."""

import config

PROMPT_TEMPLATE = """Answer the question using only the context below.
If the answer is not in the context, say you don't know.

Context:
{context}

Question: {question}

Answer:"""


def list_sources(store) -> list[str]:
    """Return the distinct source files currently stored in the collection."""
    data = store.get(include=["metadatas"])
    return sorted({m.get("source", "unknown") for m in data["metadatas"]})


def run_ask(store, llm) -> None:
    """Enter a Q&A loop: retrieve relevant chunks and answer until the user exits."""
    sources = list_sources(store)
    if not sources:
        print("The store is empty. Run 'load' first.")
        return

    print("\nI can answer from these documents:")
    for source in sources:
        print(f"  - {source}")
    print("\nAsk a question (type 'exit' to go back).")

    retriever = store.as_retriever(search_kwargs={"k": config.TOP_K})

    while True:
        try:
            question = input("\nask> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if question.lower() in ("exit", "quit", "q"):
            break
        if not question:
            continue

        docs = retriever.invoke(question)
        context = "\n\n".join(doc.page_content for doc in docs)
        answer = llm.invoke(PROMPT_TEMPLATE.format(context=context, question=question))

        print(f"\n{answer.content}")

        used = sorted({doc.metadata.get("source", "unknown") for doc in docs})
        print("\nSources:")
        for source in used:
            print(f"  - {source}")
