from indexing import load_index
from retriever import(
    create_retriever,
    retrieve_documents
)
from vector_store import get_collection

import asyncio
from llama_index.core.workflow import Context

from authorization import get_authorized_scope

_index = None


def get_index():

    global _index

    if _index is None:
        _index = load_index()

    return _index


def retrieve_content(
    query: str,
    document_ids: list[str]
) -> list[dict]:
    """
    Retrieve relevant content from permitted documents.
    An empty document scope returns no results.
    """

    query = query.strip()

    if not query:
        raise ValueError("Query cannot be empty.")

    if not document_ids:
        return []

    allowed_ids = set(document_ids)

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

        document_id = metadata.get(
            "catalog_document_id"
        )

        if document_id not in allowed_ids:
            continue

        results.append({
            "document_id": document_id,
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
    Retrieve relevant content within the authenticated
    user's authorized document scope.
    """

    state = await ctx.store.get("state")

    finder_executed = state["finder_executed"]

    if finder_executed:

        selected_ids = state["document_ids"]

        if selected_ids is None:
            raise ValueError("Invalid Finder state.")

        document_ids = await get_authorized_scope(
            ctx,
            requested_ids=selected_ids
        )

    else:

        document_ids = await get_authorized_scope(ctx)

    print("\n[AUTHORIZED READER RETRIEVAL]")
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
    Read all indexed chunks within the permitted
    document scope.
    """

    if not document_ids:
        return []

    allowed_ids = set(document_ids)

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

        if not metadata:
            continue

        document_id = metadata.get(
            "catalog_document_id"
        )

        if document_id not in allowed_ids:
            continue

        results.append({
            "document_id": document_id,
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
    Read complete indexed content from documents
    selected by Finder and authorized for the user.
    """

    state = await ctx.store.get("state")

    if not state["finder_executed"]:
        raise ValueError(
            "Document discovery must be completed first."
        )

    selected_ids = state["document_ids"]

    if selected_ids is None:
        raise ValueError("Invalid document selection.")

    document_ids = await get_authorized_scope(
        ctx,
        requested_ids=selected_ids
    )

    results = await asyncio.to_thread(
        read_documents,
        document_ids
    )

    state["reader_executed"] = True
    state["retrieved_content"] = results

    await ctx.store.set("state", state)

    print("\n[AUTHORIZED FULL DOCUMENT READING]")
    print("Document IDs:", document_ids)
    print("Chunks retrieved:", len(results))

    return results
