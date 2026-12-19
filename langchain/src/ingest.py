import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from pinecone import Pinecone, ServerlessSpec
from langchain_text_splitters import CharacterTextSplitter
from langchain_unstructured import UnstructuredLoader

DIM=3072
def create_pinecone_index():
    pinecone = Pinecone(api_key=os.environ["PINECONE_API_KEY"])
    index = os.environ["PINECONE_INDEX"]

    if pinecone.has_index(index):
        print(f"Index {index} found, deleting")
        pinecone.delete_index(index)

    pinecone.create_index(
        name=index,
        vector_type="dense",
        dimension=DIM,
        metric="cosine",
        spec=ServerlessSpec(cloud="aws", region="us-east-1"),
    )

    print(f"index {index} created")


def main():
    load_dotenv()
    create_pinecone_index()
    # load document
    loader = UnstructuredLoader(
        file_path=str(Path(__file__).resolve().parent.parent / "assets" / "vector-database-what-is-it-and-why-you-should-know-it.md"),
        chunking_strategy="basic",
        max_characters=10000000,
    )
    doc = loader.load()

    text_spliter = CharacterTextSplitter(chunk_size=1000, chunk_overlap=100)

    text = text_spliter.split_documents(doc)

    embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")

    print("ingesting...")

    PineconeVectorStore.from_documents(
        text, embeddings, index_name=os.environ["PINECONE_INDEX"]
    )

    print("ingesting...")


if __name__ == "__main__":
    main()
