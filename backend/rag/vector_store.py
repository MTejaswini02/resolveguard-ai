import os
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from backend.rag.document_loader import load_and_chunk_policies

CHROMA_PERSIST_DIR = "chroma_db"
COLLECTION_NAME = "resolveguard_policies"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"


def get_embeddings():
    return GoogleGenerativeAIEmbeddings(
        model="gemini-embedding-001",
        google_api_key=os.getenv("GEMINI_API_KEY"),
    )

def build_vector_store(force_rebuild: bool = False) -> Chroma:
    """Indexes policy PDF chunks into a persistent local ChromaDB collection."""
    embeddings = get_embeddings()

    if os.path.exists(CHROMA_PERSIST_DIR) and not force_rebuild:
        print(f"Loading existing ChromaDB from '{CHROMA_PERSIST_DIR}'...")
        return Chroma(
            collection_name=COLLECTION_NAME,
            embedding_function=embeddings,
            persist_directory=CHROMA_PERSIST_DIR,
        )

    chunks = load_and_chunk_policies()
    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=COLLECTION_NAME,
        persist_directory=CHROMA_PERSIST_DIR,
    )
    print(f"Indexed {len(chunks)} policy chunks into ChromaDB at '{CHROMA_PERSIST_DIR}'.")
    return vector_store


def get_retriever(k: int = 3):
    """Returns a LangChain retriever for policy QA."""
    vector_store = build_vector_store(force_rebuild=False)
    return vector_store.as_retriever(search_kwargs={"k": k})


if __name__ == "__main__":
    build_vector_store(force_rebuild=True)
    # Quick smoke test
    retriever = get_retriever(k=2)
    query = "What happens if my refund is more than Rs. 2,000?"
    results = retriever.invoke(query)
    print(f"\nQuery: {query}\n")
    for i, doc in enumerate(results, 1):
        print(f"--- Match {i} ({doc.metadata.get('source_file')}) ---")
        print(doc.page_content)
        print()