
import asyncio

from authorization import (
    initialize_authorization_db,
    get_authorized_document_ids,
    is_document_authorized,
    get_authorized_scope
)

from chat_service import ChatService

from workflow import get_initial_state

from tools.metadata_tools import (
    find_documents_with_state
)

from tools.discovery_tools import (
    find_documents_by_keyword_with_state,
    find_documents_by_semantics_with_state
)

from tools.retrieval_tools import (
    retrieve_content_with_state,
    read_documents_with_state
)

from tools.workflow_tools import get_workflow_state


RAHUL_IDS = {"DOC001", "DOC002", "DOC004"}

AMIT_IDS = {"DOC003", "DOC005", "DOC006"}


def passed(message):
    print(f"[PASS] {message}", flush=True)


def extract_ids(results):
    return {
        result["document_id"]
        for result in results
    }


async def create_test_context(service, user_id):

    ctx = await service.create_context(user_id)

    await ctx.store.set(
        "state",
        get_initial_state()
    )

    return ctx


async def main():

    initialize_authorization_db()

    # ==========================================
    # 1. DATABASE PERMISSIONS
    # ==========================================

    assert set(
        get_authorized_document_ids("USER001")
    ) == RAHUL_IDS

    passed("Rahul has exactly three documents")

    assert set(
        get_authorized_document_ids("USER002")
    ) == AMIT_IDS

    passed("Amit has exactly three documents")

    assert not RAHUL_IDS.intersection(AMIT_IDS)

    passed("Document permissions do not overlap")

    assert get_authorized_document_ids(
        "UNKNOWN"
    ) == []

    passed("Unknown user has no permissions")

    assert not is_document_authorized(
        "USER001", "DOC006"
    )

    assert not is_document_authorized(
        "USER002", "DOC001"
    )

    passed("Cross-user permissions rejected")

    service = ChatService()

    rahul_ctx = await create_test_context(
        service, "USER001"
    )

    amit_ctx = await create_test_context(
        service, "USER002"
    )

    # ==========================================
    # 2. METADATA DISCOVERY
    # ==========================================

    rahul_docs = await find_documents_with_state(
        rahul_ctx
    )

    assert extract_ids(rahul_docs) == RAHUL_IDS

    passed("Rahul metadata discovery is isolated")

    amit_docs = await find_documents_with_state(
        amit_ctx
    )

    assert extract_ids(amit_docs) == AMIT_IDS

    passed("Amit metadata discovery is isolated")

    results = await find_documents_with_state(
        rahul_ctx,
        file_name="resume.txt"
    )

    assert results == []

    passed("Rahul cannot discover Amit's resume")

    results = await find_documents_with_state(
        amit_ctx,
        file_name="cloud_computing.txt"
    )

    assert results == []

    passed("Amit cannot discover Rahul's cloud file")

    # ==========================================
    # 3. KEYWORD DISCOVERY
    # ==========================================

    results = await find_documents_by_keyword_with_state(
        rahul_ctx,
        keyword="supervised learning"
    )

    assert "DOC002" in extract_ids(results)
    assert extract_ids(results) <= RAHUL_IDS

    passed("Rahul can search permitted content")

    results = await find_documents_by_keyword_with_state(
        amit_ctx,
        keyword="supervised learning"
    )

    assert extract_ids(results) <= AMIT_IDS
    assert "DOC002" not in extract_ids(results)

    passed("Amit cannot discover Rahul's ML file")

    # ==========================================
    # 4. SEMANTIC DISCOVERY
    # ==========================================

    results = await find_documents_by_semantics_with_state(
        rahul_ctx,
        query="Terraform infrastructure automation"
    )

    assert extract_ids(results) <= RAHUL_IDS

    passed("Rahul semantic search is restricted")

    results = await find_documents_by_semantics_with_state(
        amit_ctx,
        query="Supervised machine learning"
    )

    assert extract_ids(results) <= AMIT_IDS

    passed("Amit semantic search is restricted")

    # ==========================================
    # 5. READER WITHOUT FINDER
    # ==========================================

    await rahul_ctx.store.set(
        "state", get_initial_state()
    )

    results = await retrieve_content_with_state(
        rahul_ctx,
        query="What is cloud computing?"
    )

    assert results, "Expected accessible content"
    assert extract_ids(results) <= RAHUL_IDS

    passed("Rahul direct retrieval is restricted")

    await amit_ctx.store.set(
        "state", get_initial_state()
    )

    results = await retrieve_content_with_state(
        amit_ctx,
        query="What are vector databases?"
    )

    assert results, "Expected accessible content"
    assert extract_ids(results) <= AMIT_IDS

    passed("Amit direct retrieval is restricted")

    # ==========================================
    # 6. EMPTY FINDER SELECTION
    # ==========================================

    state = get_initial_state()

    state["finder_executed"] = True
    state["document_ids"] = []

    await rahul_ctx.store.set("state", state)

    results = await retrieve_content_with_state(
        rahul_ctx,
        query="What is machine learning?"
    )

    assert results == []

    passed("Empty Finder scope cannot expand retrieval")

    results = await read_documents_with_state(
        rahul_ctx
    )

    assert results == []

    passed("Empty Finder scope cannot read documents")

    # ==========================================
    # 7. INJECTED UNAUTHORIZED DOCUMENT IDS
    # ==========================================

    state = get_initial_state()

    state["finder_executed"] = True
    state["document_ids"] = ["DOC006"]

    await rahul_ctx.store.set("state", state)

    results = await retrieve_content_with_state(
        rahul_ctx,
        query="Summarize the resume"
    )

    assert results == []

    passed("Unauthorized retrieval ID rejected")

    results = await read_documents_with_state(
        rahul_ctx
    )

    assert results == []

    passed("Unauthorized full-document read rejected")

    # ==========================================
    # 8. MIXED DOCUMENT SCOPE
    # ==========================================

    state = get_initial_state()

    state["finder_executed"] = True

    state["document_ids"] = [
        "DOC001",
        "DOC006"
    ]

    await rahul_ctx.store.set("state", state)

    results = await read_documents_with_state(
        rahul_ctx
    )

    assert extract_ids(results) == {"DOC001"}

    passed("Mixed scope excludes unauthorized files")

    workflow_state = await get_workflow_state(
        rahul_ctx
    )

    assert workflow_state["document_ids"] == [
        "DOC001"
    ]

    passed("Workflow state hides unauthorized IDs")

    # ==========================================
    # 9. UNKNOWN USER CONTEXT
    # ==========================================

    unknown_ctx = await create_test_context(
        service, "UNKNOWN"
    )

    assert await get_authorized_scope(
        unknown_ctx
    ) == []

    results = await find_documents_with_state(
        unknown_ctx
    )

    assert results == []

    passed("Unknown user cannot discover documents")

    # ==========================================
    # 10. MISSING AUTHENTICATION
    # ==========================================

    from llama_index.core.workflow import Context

    unauthenticated_ctx = Context(
        service.workflow
    )

    await unauthenticated_ctx.store.set(
        "state",
        get_initial_state()
    )

    try:

        await find_documents_with_state(
            unauthenticated_ctx
        )

    except PermissionError:

        passed("Missing authentication rejected")

    else:

        raise AssertionError(
            "Unauthenticated discovery was allowed"
        )

    # ==========================================
    # 11. CONCURRENT USER ISOLATION
    # ==========================================

    rahul_results, amit_results = await asyncio.gather(
        find_documents_with_state(rahul_ctx),
        find_documents_with_state(amit_ctx)
    )

    assert extract_ids(rahul_results) == RAHUL_IDS

    assert extract_ids(amit_results) == AMIT_IDS

    passed("Concurrent user contexts remain isolated")

    rahul_state, amit_state = await asyncio.gather(
        get_workflow_state(rahul_ctx),
        get_workflow_state(amit_ctx)
    )

    assert set(
        rahul_state["document_ids"]
    ) == RAHUL_IDS

    assert set(
        amit_state["document_ids"]
    ) == AMIT_IDS

    passed("Concurrent workflow states remain isolated")

    print("\n" + "=" * 60)

    print("ALL AUTHORIZATION TOOL TESTS PASSED")

    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
