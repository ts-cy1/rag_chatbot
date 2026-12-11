
from llama_index.core.workflow import Context

from authorization import get_authorized_scope


async def get_workflow_state(
    ctx: Context
) -> dict:
    """
    Inspect authorized document discovery results,
    selected document IDs and reading status.
    """

    state = await ctx.store.get("state")

    authorized_ids = set(
        await get_authorized_scope(ctx)
    )

    selected_ids = state["document_ids"]

    if selected_ids is not None:

        selected_ids = [
            document_id
            for document_id in selected_ids
            if document_id in authorized_ids
        ]

    matched_documents = [
        document
        for document in state["matched_documents"]
        if document["document_id"] in authorized_ids
    ]

    retrieved_content = [
        chunk
        for chunk in state["retrieved_content"]
        if chunk.get("document_id") in authorized_ids
    ]

    return {
        "finder_executed": state["finder_executed"],
        "document_ids": selected_ids,
        "matched_documents": matched_documents,
        "discovery_method": state["discovery_method"],
        "reader_executed": state["reader_executed"],
        "retrieved_chunk_count": len(retrieved_content)
    }
