from indexing import load_index
from retriever import(
    create_retriever,
    retrieve_documents
)
from vector_store import get_collection

import asyncio
from llama_index.core.workflow import Context

_index = None


def get_index():

    global _index

    if _index is None:
        _index = load_index()

    return _index

def retrieve_content(
    query: str,
    document_ids: list[str] | None = None
) -> list[dict]:
    """
    Retrieve relevant document content using semantic search.

    Args:
        query: Question about document content.
        document_ids: Optional list of catalog document IDs.
            None searches all documents.
            An empty list returns no results.

    Returns:
        Relevant document chunks with source metadata
        and similarity scores.
    """

    query = query.strip()

    if not query:
        raise ValueError("Query cannot be empty.")

    if document_ids == []:
        return []

    index = get_index()

    retriever = create_retriever(
        index,
        top_k=3,
        document_ids=document_ids
    )

    nodes = retrieve_documents(
        retriever,
        query
    )

    results = []

    for node in nodes:

        metadata = node.node.metadata

        results.append({
            "document_id": metadata.get(
                "catalog_document_id"
            ),
            "file_name": metadata.get("file_name"),
            "owner": metadata.get("owner"),
            "document_date": metadata.get(
                "document_date"
            ),
            "page": metadata.get("page_label", "N/A"),
            "content": node.node.get_content(),
            "similarity_score": node.score
        })

    return results
async def retrieve_content_with_state(
    ctx: Context,
    query: str
) -> list[dict]:
    """
    Retrieve relevant document content using the
    document scope stored in the workflow state.

    Args:
        query: Question about document content.

    Returns:
        Relevant document chunks and source metadata.
    """

    state = await ctx.store.get("state")

    finder_executed = state["finder_executed"]

    if finder_executed:
        document_ids = state["document_ids"]

        if document_ids is None:
            raise ValueError(
                "Invalid Finder state."
            )
    else:
        document_ids = None

    print("\n[READER RETRIEVAL]")
    print("Finder executed:", finder_executed)
    print("Allowed document IDs:", document_ids)

    results = await asyncio.to_thread(
        retrieve_content,
        query,
        document_ids
    )

    state["reader_executed"] = True
    state["retrieved_content"] = results

    await ctx.store.set("state", state)

    print("Retrieved chunks:", len(results))

    return results

def read_documents(
    document_ids: list[str]
) -> list[dict]:
    """
    Read all indexed chunks belonging to the
    selected documents.
    """

    if not document_ids:
        return []

    collection = get_collection()

    records = collection.get(
        where={
            "catalog_document_id": {
                "$in": document_ids
            }
        },
        include=["documents", "metadatas"]
    )

    results = []

    for content, metadata in zip(
        records["documents"],
        records["metadatas"]
    ):

        results.append({
            "document_id": metadata.get(
                "catalog_document_id"
            ),
            "file_name": metadata.get("file_name"),
            "owner": metadata.get("owner"),
            "document_date": metadata.get(
                "document_date"
            ),
            "page": metadata.get("page_label", "N/A"),
            "content": content
        })

    return results

async def read_documents_with_state(
    ctx: Context
) -> list[dict]:
    """
    Read all indexed content from documents
    selected by the Finder.

    Requires document discovery to be completed
    before invocation.
    """

    state = await ctx.store.get("state")

    if not state["finder_executed"]:
        raise ValueError(
            "Document discovery must be completed first."
        )

    document_ids = state["document_ids"]

    if document_ids is None:
        raise ValueError("Invalid document selection.")

    results = await asyncio.to_thread(
        read_documents,
        document_ids
    )

    state["reader_executed"] = True
    state["retrieved_content"] = results

    await ctx.store.set("state", state)

    print("\n[FULL DOCUMENT READING]")
    print("Document IDs:", document_ids)
    print("Chunks retrieved:", len(results))

    return results