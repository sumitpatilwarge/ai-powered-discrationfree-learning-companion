
import os
from langchain_chroma import Chroma
from langchain_core.documents import Document

from backend.embeddings import embedding_model


# Create vector database
# Read config from env with defaults
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "500"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "50"))

vector_store = Chroma(
    collection_name="study_materials",
    embedding_function=embedding_model,
    persist_directory="vector_store"
)


# -----------------------------
# STORE PDF DOCUMENTS
# -----------------------------
def store_documents(
    chunks: list[str],
    filename: str,
    conversation_id: str,
    user_id: str
):

    documents = []

    for index, chunk in enumerate(chunks):

        document = Document(
            page_content=chunk,
            metadata={
                "source": filename,
                "chunk_id": index,
                "conversation_id": conversation_id,
                "user_id": user_id  # Store user_id for isolation
            }

        )

        documents.append(document)

    vector_store.add_documents(documents)

    return len(documents)


# -----------------------------
# CHECK WHETHER PDFS EXIST
# -----------------------------
def has_documents(conversation_id: str) -> bool:

    results = vector_store.get(
        where={
            "conversation_id": conversation_id,
            "user_id": conversation_id
        },
        limit=1
    )

    return len(results["ids"]) > 0


# -----------------------------
# SEARCH PDF DOCUMENTS
# -----------------------------
def search_documents(
    query: str,
    conversation_id: str,
    k: int | None = None,
    distance_threshold: float | None = None
):

    # Use config from env if not specified
    if k is None:
        k = int(os.getenv("RAG_K", "3"))
    if distance_threshold is None:
        distance_threshold = float(os.getenv("DISTANCE_THRESHOLD", "1.0"))

    results = vector_store.similarity_search_with_score(
        query,
        k=k,
        filter={
            "conversation_id": conversation_id,
            "user_id": conversation_id
        }
    )

    print("\n========== RAW VECTOR SCORES ==========")

    for document, distance in results:
        print(
            "Distance:", distance,
            "| Source:", document.metadata.get("source")
        )

    print("=======================================")

    # Lower distance means a closer match
    relevant_documents = [
        document
        for document, distance in results
        if distance <= distance_threshold
    ]

    return relevant_documents
