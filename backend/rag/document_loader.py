import os
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

KNOWLEDGE_BASE_DIR = "knowledge_base"


def load_and_chunk_policies(chunk_size: int = 500, chunk_overlap: int = 100):
    """Loads all policy PDFs and splits them into overlapping chunks with source metadata."""
    documents = []

    if not os.path.exists(KNOWLEDGE_BASE_DIR):
        raise FileNotFoundError(f"Directory not found: {KNOWLEDGE_BASE_DIR}")

    for filename in sorted(os.listdir(KNOWLEDGE_BASE_DIR)):
        if filename.endswith(".pdf"):
            filepath = os.path.join(KNOWLEDGE_BASE_DIR, filename)
            loader = PyPDFLoader(filepath)
            docs = loader.load()
            for doc in docs:
                doc.metadata["source_file"] = filename
            documents.extend(docs)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(documents)
    print(f"Loaded {len(documents)} PDF pages -> split into {len(chunks)} chunks.")
    return chunks
