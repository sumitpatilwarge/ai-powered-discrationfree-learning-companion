
from langchain_chroma import Chroma
from langchain_core.documents import Document

from backend.embeddings import embedding_model


# Create vector database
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
    conversation_id: str
):

    documents = []

    for index, chunk in enumerate(chunks):

        document = Document(
            page_content=chunk,
            metadata={
                "source": filename,
                "chunk_id": index,
                "conversation_id": conversation_id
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
            "conversation_id": conversation_id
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
    k: int = 3,
    distance_threshold: float = 0.85
):

    results = vector_store.similarity_search_with_score(
        query,
        k=k,
        filter={
            "conversation_id": conversation_id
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

