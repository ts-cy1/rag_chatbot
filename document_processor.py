import hashlib
import logging
import sqlite3

from pathlib import Path

from authorization import (
    get_user_by_id,
    get_uploaded_document,
    register_uploaded_document,
    is_document_authorized
)

from ingestion import (
    load_uploaded_document,
    split_documents
)

from indexing import index_uploaded_document

from vector_store import get_collection

from worker import RetryableProcessingError


logger = logging.getLogger(__name__)


def verify_file_integrity(job: dict):

    file_path = Path(job["file_path"])

    if not file_path.is_file():

        raise FileNotFoundError(
            "Uploaded document not found."
        )

    file_hash = hashlib.sha256()

    with file_path.open("rb") as file:

        while chunk := file.read(1024 * 1024):

            file_hash.update(chunk)

    if file_hash.hexdigest() != job["file_hash"]:

        raise ValueError(
            "Uploaded document integrity check failed."
        )


def process_document(job: dict):

    try:

        return ingest_document(job)

    except sqlite3.OperationalError as error:

        raise RetryableProcessingError(
            "Temporary database operation failure."
        ) from error


def ingest_document(job: dict):

    document_id = job["document_id"]

    user_id = job["user_id"]

    logger.info(
        "Starting ingestion for document %s",
        document_id
    )

    # 1. Verify authenticated uploader

    user = get_user_by_id(user_id)

    if user is None:

        raise PermissionError(
            "Document uploader does not exist."
        )

    # 2. Check whether document was already registered

    existing = get_uploaded_document(document_id)

    if existing is not None:

        for key in (
            "user_id",
            "file_name",
            "file_hash",
            "file_path"
        ):

            if existing[key] != job[key]:

                raise ValueError(
                    "Conflicting document registration."
                )

        stored = get_collection().get(
            where={
                "catalog_document_id": document_id
            },
            include=[]
        )

        if len(stored["ids"]) != existing["node_count"]:

            raise RuntimeError(
                "Registered document index is inconsistent."
            )

        if not is_document_authorized(
            user_id,
            document_id
        ):

            raise PermissionError(
                "Registered document permission is missing."
            )

        logger.info(
            "Document %s already processed",
            document_id
        )

        return existing["node_count"]

    # 3. Verify stored file integrity

    verify_file_integrity(job)

    # 4. Load uploaded document

    documents = load_uploaded_document(
        job,
        owner=user["username"]
    )

    # 5. Generate deterministic chunks

    nodes = split_documents(
        documents,
        deterministic=True
    )

    if not nodes:

        raise ValueError(
            "No document chunks generated."
        )

    # 6. Generate embeddings and index document

    node_count = index_uploaded_document(nodes)

    # 7. Register metadata and grant permissions

    register_uploaded_document(
        job,
        node_count=node_count
    )

    logger.info(
        "Document %s successfully ingested with %s nodes",
        document_id,
        node_count
    )

    return node_count

def is_document_processing_complete(job):

    document_id = job["document_id"]

    existing = get_uploaded_document(document_id)

    if existing is None:
        return False

    for key in (
        "user_id",
        "file_name",
        "file_hash",
        "file_path"
    ):

        if existing[key] != job[key]:
            return False

    stored = get_collection().get(
        where={
            "catalog_document_id": document_id
        },
        include=[]
    )

    if len(stored["ids"]) != existing["node_count"]:
        return False

    if not is_document_authorized(
        job["user_id"],
        document_id
    ):
        return False

    return True