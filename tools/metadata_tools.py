import json

from pathlib import Path
from datetime import date

from llama_index.core.workflow import Context

from authorization import (
    get_authorized_scope,
    get_uploaded_documents
)


BASE_DIR = Path(__file__).parent.parent

METADATA_PATH = BASE_DIR / "data" / "metadata.json"


def load_static_metadata() -> list[dict]:
    """Load and validate the static document metadata catalog."""

    if not METADATA_PATH.is_file():

        raise FileNotFoundError(
            f"Metadata catalog not found: {METADATA_PATH}"
        )

    with METADATA_PATH.open(
        "r",
        encoding="utf-8"
    ) as file:

        documents = json.load(file)

    seen_ids = set()

    for document in documents:

        document_id = document["document_id"]

        if document_id in seen_ids:

            raise ValueError(
                f"Duplicate document ID: {document_id}"
            )

        seen_ids.add(document_id)

    return documents


def load_metadata() -> list[dict]:
    """Combine static and uploaded document metadata."""

    static_documents = load_static_metadata()

    uploaded_documents = get_uploaded_documents()

    documents = static_documents + uploaded_documents

    seen_ids = set()

    for document in documents:

        document_id = document["document_id"]

        if document_id in seen_ids:

            raise ValueError(
                f"Duplicate document ID: {document_id}"
            )

        seen_ids.add(document_id)

    return documents


def find_documents(
    file_name: str = "",
    owner: str = "",
    document_date: str = "",
    *,
    authorized_document_ids: list[str]
) -> list[dict]:
    """
    Find authorized documents using metadata filters.

    All supplied filters must match.
    Empty filters are ignored.
    """

    file_name = file_name.strip().casefold()

    owner = owner.strip().casefold()

    document_date = document_date.strip()

    if document_date:

        parsed_date = date.fromisoformat(
            document_date
        )

        if parsed_date.isoformat() != document_date:

            raise ValueError(
                "Document date must use YYYY-MM-DD format."
            )

    authorized_set = set(
        authorized_document_ids
    )

    if not authorized_set:
        return []

    documents = load_metadata()

    results = []

    for document in documents:

        if document["document_id"] not in authorized_set:
            continue

        if file_name and file_name not in document[
            "file_name"
        ].casefold():
            continue

        if owner and owner != document["owner"].casefold():
            continue

        if document_date and document_date != document[
            "document_date"
        ]:
            continue

        results.append(document)

    return results


async def find_documents_with_state(
    ctx: Context,
    file_name: str = "",
    owner: str = "",
    document_date: str = ""
) -> list[dict]:
    """
    Find accessible documents using filename,
    owner and date.

    All supplied metadata restrictions must match.
    """

    authorized_ids = await get_authorized_scope(ctx)

    documents = find_documents(
        file_name=file_name,
        owner=owner,
        document_date=document_date,
        authorized_document_ids=authorized_ids
    )

    await update_discovery_state(
        ctx,
        documents,
        "metadata"
    )

    return documents


async def update_discovery_state(
    ctx: Context,
    documents: list[dict],
    discovery_method: str
):

    authorized_ids = set(
        await get_authorized_scope(ctx)
    )

    documents = [
        document
        for document in documents
        if document["document_id"] in authorized_ids
    ]

    state = await ctx.store.get("state")

    state["finder_executed"] = True

    state["document_ids"] = [
        document["document_id"]
        for document in documents
    ]

    state["matched_documents"] = documents

    state["discovery_method"] = discovery_method

    # Invalidate evidence from an earlier search.

    state["reader_executed"] = False

    state["retrieved_content"] = []

    await ctx.store.set(
        "state",
        state
    )

    print("\n[WORKFLOW STATE UPDATED]")

    print(
        "Discovery method:",
        discovery_method
    )

    print(
        "Document IDs:",
        state["document_ids"]
    )