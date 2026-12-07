
from typing import Annotated

from langchain.tools import tool
from langgraph.prebuilt import InjectedState

from backend.vector_store import search_documents


@tool
def search_study_materials(
    query: str,
    conversation_id: Annotated[str, InjectedState("conversation_id")]
) -> str:
    """Search PDFs uploaded in the current conversation and retrieve relevant information."""

    results = search_documents(
        query=query,
        conversation_id=conversation_id,
        k=3
    )

    print("\n========== RAG SEARCH RESULTS ==========")

    if not results:
        print("No relevant information found.")
        return "No relevant information found in the uploaded PDFs."

    context = ""

    for index, doc in enumerate(results, start=1):

        print(f"\nRESULT {index}")
        print("SOURCE:", doc.metadata)
        print("CONTENT:", doc.page_content[:300])
        print("----------------------------------------")

        context += doc.page_content + "\n\n"

    print("========== END OF SEARCH RESULTS ==========\n")

    return context
