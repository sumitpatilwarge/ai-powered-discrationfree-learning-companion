"""
Enhanced Vector Store with:
- Multiple search strategies (similarity, MMR, document-wide)
- Page-aware metadata storage
- Configurable retrieval strategies
- Detailed logging
"""
import os
import logging
import numpy as np
from typing import Optional
from langchain_chroma import Chroma
from langchain_core.documents import Document

from backend.embeddings import embedding_model

logger = logging.getLogger(__name__)

# Create vector database
# Read config from env with defaults
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "500"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "50"))
RAG_K = int(os.getenv("RAG_K", "5"))  # Increased default
DISTANCE_THRESHOLD = float(os.getenv("DISTANCE_THRESHOLD", "1.0"))  # Cosine distance threshold (1.0 allows all results; similarity_search_with_score handles relevance)

vector_store = Chroma(
    collection_name="study_materials",
    embedding_function=embedding_model,
    persist_directory="vector_store"
)


# -----------------------------
# STORE PDF DOCUMENTS
# -----------------------------
def store_documents(
    chunks: list,
    filename: str,
    conversation_id: str,
    user_id: str,
    document_id: Optional[str] = None
) -> int:
    """
    Store chunks in ChromaDB with page-aware metadata.

    Args:
        chunks: List of strings OR list of dicts with 'text', 'page_num', 'chunk_id'
        filename: Original PDF filename
        conversation_id: Conversation identifier
        user_id: User identifier for isolation
        document_id: Unique document identifier (optional)

    Returns:
        Number of documents stored
    """
    documents = []

    # Handle both old format (list of strings) and new format (list of dicts)
    for index, chunk in enumerate(chunks):
        if isinstance(chunk, dict):
            # New format with page metadata
            page_num = chunk.get("page_num", 0)
            text = chunk.get("text", "")
            chunk_id = chunk.get("chunk_id", index)
        else:
            # Old format - just string
            text = chunk
            page_num = 0
            chunk_id = index

        if not text or not text.strip():
            continue

        metadata = {
            "source": filename,
            "chunk_id": chunk_id,
            "page_num": page_num,
            "conversation_id": conversation_id,
            "user_id": user_id
        }

        if document_id:
            metadata["document_id"] = document_id

        document = Document(
            page_content=text,
            metadata=metadata
        )
        documents.append(document)

    if not documents:
        logger.warning(f"No valid documents to store for {filename}")
        return 0

    vector_store.add_documents(documents)
    logger.info(f"Stored {len(documents)} chunks for {filename} "
                f"(conversation={conversation_id}, user={user_id})")

    return len(documents)


# -----------------------------
# CHECK WHETHER PDFS EXIST
# -----------------------------
def has_documents(conversation_id: str, user_id: str) -> bool:
    """Check if any documents exist for this conversation/user."""
    try:
        results = vector_store.get(
            where={
                "$and": [
                    {"conversation_id": conversation_id},
                    {"user_id": user_id}
                ]
            },
            limit=1
        )
        count = len(results.get("ids", []))
        logger.debug(f"has_documents: {count} docs for conv={conversation_id}, user={user_id}")
        return count > 0
    except Exception as e:
        logger.error(f"Error checking documents: {e}")
        return False


# -----------------------------
# SEARCH PDF DOCUMENTS - Multiple Strategies
# -----------------------------
def search_documents(
    query: str,
    conversation_id: str,
    user_id: str,
    k: Optional[int] = None,
    distance_threshold: Optional[float] = None,
    strategy: str = "similarity"  # "similarity", "mmr", "document_wide"
) -> list[Document]:
    """
    Search documents with multiple retrieval strategies.

    Strategies:
    - "similarity": Standard similarity search (default)
    - "mmr": Maximal Marginal Relevance for diversity
    - "document_wide": Retrieve more chunks for document-wide understanding
    """
    # Use config from env if not specified
    if k is None:
        if strategy == "document_wide":
            k = int(os.getenv("RAG_K_DOCUMENT_WIDE", "15"))
        else:
            k = int(os.getenv("RAG_K", "5"))

    if distance_threshold is None:
        distance_threshold = DISTANCE_THRESHOLD

    filter_dict = {
        "$and": [
            {"conversation_id": conversation_id},
            {"user_id": user_id}
        ]
    }

    logger.info(f"Searching with strategy={strategy}, k={k}, threshold={distance_threshold}")
    logger.debug(f"Query: {query[:100]}...")

    # Normalize query: strip trailing punctuation that can cause
    # embedding tokenization mismatches in ChromaDB
    query = query.rstrip('?!.')

    try:
        if strategy == "mmr":
            # Maximal Marginal Relevance for diverse results
            results = vector_store.max_marginal_relevance_search(
                query,
                k=k,
                fetch_k=max(k * 3, 20),
                lambda_mult=0.7,
                filter=filter_dict
            )
            # MMR doesn't return scores; compute cosine distance once per query and filter
            relevant_documents = []
            # Compute query embedding once
            query_embedding = embedding_model.embed_query(query)
            query_vec = np.array(query_embedding)
            query_norm = np.linalg.norm(query_vec)
            if query_norm > 0:
                for doc in results:
                    try:
                        doc_embedding = embedding_model.embed_documents([doc.page_content])[0]
                        doc_vec = np.array(doc_embedding)
                        doc_norm = np.linalg.norm(doc_vec)
                        if doc_norm > 0:
                            cosine_sim = np.dot(query_vec, doc_vec) / (query_norm * doc_norm)
                            distance = 1.0 - cosine_sim
                            if distance <= distance_threshold:
                                relevant_documents.append(doc)
                        # Skip zero-norm document vectors
                    except Exception:
                        # Scoring failed: do not include document
                        pass
            # If query norm is zero, return empty (cannot compute similarity)

        elif strategy == "document_wide":
            # Retrieve top-k most relevant chunks for comprehensive summarization.
            # Do not apply distance threshold â€” summary queries are generic and may not match
            # specific chunks closely. Returning top-k gives the most relevant broad coverage
            # without dumping all conversation documents.
            results = vector_store.similarity_search_with_score(
                query,
                k=k,
                filter=filter_dict
            )

            relevant_documents = [doc for doc, _distance in results]
        else:
            # Standard similarity search
            results = vector_store.similarity_search_with_score(
                query,
                k=k,
                filter=filter_dict
            )

            relevant_documents = [
                doc for doc, distance in results
                if distance <= distance_threshold
            ]

            # Log raw scores
            logger.info("========== RAW VECTOR SCORES ==========")
            for doc, distance in results:
                logger.info(f"Distance: {distance:.4f} | Source: {doc.metadata.get('source')} | Page: {doc.metadata.get('page_num')}")
            logger.info("=======================================")

        logger.info(f"Retrieved {len(relevant_documents)} relevant documents "
                   f"(strategy={strategy}, threshold={distance_threshold})")

        return relevant_documents[:k]

    except Exception as e:
        logger.error(f"Search error: {e}")
        return []


def get_all_conversation_documents(conversation_id: str, user_id: str) -> list[Document]:
    """Get all documents for a conversation (for full document summaries)."""
    try:
        all_docs = vector_store.get(
            where={
                "$and": [
                    {"conversation_id": conversation_id},
                    {"user_id": user_id}
                ]
            },
            include=["documents", "metadatas"]
        )

        documents = []
        for doc_text, meta in zip(
            all_docs.get("documents", []),
            all_docs.get("metadatas", [])
        ):
            documents.append(Document(page_content=doc_text, metadata=meta))

        logger.info(f"Retrieved all {len(documents)} documents for "
                   f"conv={conversation_id}, user={user_id}")
        return documents
    except Exception as e:
        logger.error(f"Error getting all conversation documents: {e}")
        return []
