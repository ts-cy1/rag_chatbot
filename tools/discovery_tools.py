from vector_store import get_collection
from tools.metadata_tools import find_documents
from retrieval_config import DISCOVERY_SIMILARITY_CUTOFF
from tools.retrieval_tools import get_index
from retriever import create_retriever

import asyncio

from llama_index.core.workflow import Context
from tools.metadata_tools import update_discovery_state
from authorization import get_authorized_scope

def find_documents_by_keyword(
    keyword: str,
    file_name: str = "",
    owner: str = "",
    document_date: str = "",
    *,
    authorized_document_ids: list[str]
) -> list[dict]:
    """
    Find documents containing a specific word or phrase.

    Search is case-insensitive and supports optional
    metadata restrictions.

    Args:
        keyword: Word or phrase to search inside documents.
        file_name: Optional full or partial filename.
        owner: Optional exact document owner.
        document_date: Optional date in YYYY-MM-DD format.

    Returns:
        Unique matching document metadata records.
    """

    keyword = " ".join(keyword.casefold().split())

    if not keyword:
        raise ValueError("Keyword cannot be empty.")

    candidates = find_documents(
        file_name=file_name,
        owner=owner,
        document_date=document_date,
        authorized_document_ids=authorized_document_ids
    )

    if not candidates:
        return []

    document_ids = [
        document["document_id"]
        for document in candidates
    ]

    collection = get_collection()

    records = collection.get(
        where={
            "catalog_document_id": {
                "$in": document_ids
            }
        },
        include=["documents", "metadatas"]
    )

    matched_ids = set()

    for content, metadata in zip(
        records["documents"],
        records["metadatas"]
    ):

        if not content or not metadata:
            continue

        normalized_content = " ".join(
            content.casefold().split()
        )

        if keyword in normalized_content:

            matched_ids.add(
                metadata["catalog_document_id"]
            )

    results = [
        document
        for document in candidates
        if document["document_id"] in matched_ids
    ]

    return results

def find_documents_by_semantics(
    query: str,
    file_name: str = "",
    owner: str = "",
    document_date: str = "",
    *,
    authorized_document_ids: list[str]
) -> list[dict]:
    """
    Find documents semantically related to a query.

    Supports optional metadata restrictions.

    Args:
        query: Topic or concept to search for.
        file_name: Optional full or partial filename.
        owner: Optional exact document owner.
        document_date: Optional date in YYYY-MM-DD format.

    Returns:
        Unique matching documents ranked by their
        highest chunk similarity score.
    """

    query = query.strip()

    if not query:
        raise ValueError("Query cannot be empty.")

    candidates = find_documents(
        file_name=file_name,
        owner=owner,
        document_date=document_date,
        authorized_document_ids=authorized_document_ids
    )

    if not candidates:
        return []

    document_ids = [
        document["document_id"]
        for document in candidates
    ]

    collection = get_collection()

    records = collection.get(
        where={
            "catalog_document_id": {
                "$in": document_ids
            }
        },
        include=[]
    )

    candidate_count = len(records["ids"])

    if candidate_count == 0:
        return []

    index = get_index()

    retriever = create_retriever(
        index=index,
        top_k=min(candidate_count, 50),
        document_ids=document_ids
    )

    nodes = retriever.retrieve(query)

    matched_scores = {}

    for node in nodes:

        if node.score is None or node.score < DISCOVERY_SIMILARITY_CUTOFF:
            continue

        document_id = node.node.metadata.get(
            "catalog_document_id"
        )

        if document_id not in document_ids:
            continue

        previous_score = matched_scores.get(
            document_id, 0.0
        )

        matched_scores[document_id] = max(
            previous_score,
            node.score
        )

    results = []

    for document in candidates:

        document_id = document["document_id"]

        if document_id in matched_scores:

            results.append({
                **document,
                "similarity_score": matched_scores[
                    document_id
                ]
            })

    results.sort(
        key=lambda document: document["similarity_score"],
        reverse=True
    )

    return results

async def find_documents_by_keyword_with_state(
    ctx: Context,
    keyword: str,
    file_name: str = "",
    owner: str = "",
    document_date: str = ""
) -> list[dict]:
    """
    Find accessible documents containing a specific word
    or phrase using optional metadata filters.
    """

    authorized_ids = await get_authorized_scope(ctx)

    documents = await asyncio.to_thread(
        find_documents_by_keyword,
        keyword=keyword,
        file_name=file_name,
        owner=owner,
        document_date=document_date,
        authorized_document_ids=authorized_ids
    )

    await update_discovery_state(
        ctx,
        documents,
        "keyword"
    )

    return documents

async def find_documents_by_semantics_with_state(
    ctx: Context,
    query: str,
    file_name: str = "",
    owner: str = "",
    document_date: str = ""
) -> list[dict]:
    """
    Find accessible documents conceptually related
    to a query using optional metadata filters.
    """

    authorized_ids = await get_authorized_scope(ctx)

    documents = await asyncio.to_thread(
        find_documents_by_semantics,
        query=query,
        file_name=file_name,
        owner=owner,
        document_date=document_date,
        authorized_document_ids=authorized_ids
    )

    await update_discovery_state(
        ctx,
        documents,
        "semantic"
    )

    return documents