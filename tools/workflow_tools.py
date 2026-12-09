from llama_index.core.workflow import Context


async def get_workflow_state(
    ctx: Context
) -> dict:
    """
    Inspect document discovery results,
    selected document IDs and reading status.
    """

    state = await ctx.store.get("state")

    return {
        "finder_executed": state["finder_executed"],
        "document_ids": state["document_ids"],
        "matched_documents": state["matched_documents"],
        "discovery_method": state["discovery_method"],
        "reader_executed": state["reader_executed"],
        "retrieved_chunk_count": len(
            state["retrieved_content"]
        )
    }