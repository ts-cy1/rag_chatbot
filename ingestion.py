
import uuid

from pathlib import Path

from llama_index.core import SimpleDirectoryReader
from llama_index.core.node_parser import SentenceSplitter

from tools.metadata_tools import load_static_metadata


# 1. Define the document directory
DATA_DIR = Path(__file__).parent / "data"

def enrich_metadata(documents):
    """
    Attach catalog metadata to loaded documents.
    """

    metadata_records = load_static_metadata()

    metadata_lookup = {
        record["file_name"].casefold(): record
        for record in metadata_records
    }

    for document in documents:

        file_name = document.metadata.get(
            "file_name", ""
        ).casefold()

        record = metadata_lookup.get(file_name)

        if record is None:
            raise ValueError(
                f"Missing metadata for document: {file_name}"
            )

        document.metadata.update({
            "catalog_document_id": record["document_id"],
            "owner": record["owner"],
            "document_date": record["document_date"]
        })

        document.excluded_embed_metadata_keys.extend([
            "catalog_document_id",
            "owner",
            "document_date"
        ])

    return documents

def load_documents():

    reader = SimpleDirectoryReader(
        input_dir=str(DATA_DIR),
        recursive=True,
        required_exts=[".pdf", ".txt"]
    )

    documents = reader.load_data()

    documents = enrich_metadata(documents)

    print(f"\nDocuments loaded: {len(documents)}")

    for document in documents:

        print("\nFile:", document.metadata.get("file_name"))

        print("Document ID:",
            document.metadata.get("catalog_document_id"))
        
        print("Owner:",
              document.metadata.get("owner"))

        print("Document Date:",
              document.metadata.get("document_date"))

        print("Page:",
              document.metadata.get("page_label", "N/A"))

    return documents


def load_uploaded_document(job: dict, owner: str):
    """
    Load an individual uploaded document
    using metadata from its upload job.
    """

    file_path = Path(job["file_path"])

    if not file_path.is_file():
        raise FileNotFoundError(
            "Uploaded document not found."
        )

    reader = SimpleDirectoryReader(
        input_files=[str(file_path)],
        required_exts=[".pdf", ".txt"],
        raise_on_error=True
    )

    documents = reader.load_data()

    documents = [
        document
        for document in documents
        if document.text.strip()
    ]

    if not documents:
        raise ValueError(
            "No readable text found in uploaded document."
        )

    for position, document in enumerate(documents):

        page_label = document.metadata.get(
            "page_label", "N/A"
        )

        document.metadata = {
            "catalog_document_id": job["document_id"],
            "file_name": job["file_name"],
            "owner": owner,
            "document_date": job["created_at"][:10],
            "page_label": str(page_label)
        }

        document.id_ = str(
            uuid.uuid5(
                uuid.NAMESPACE_URL,
                f"{job['document_id']}:source:{position}"
            )
        )

        excluded_keys = [
            "catalog_document_id",
            "owner",
            "document_date"
        ]

        document.excluded_embed_metadata_keys = (
            excluded_keys.copy()
        )

        document.excluded_llm_metadata_keys = [
            "catalog_document_id"
        ]

    print(
        f"Uploaded document loaded: {job['file_name']}"
    )

    return documents

def split_documents(
    documents,
    deterministic=False
):
    """
    Split documents into smaller nodes.
    """

    splitter = SentenceSplitter(
        chunk_size=384,
        chunk_overlap=50
    )

    nodes = splitter.get_nodes_from_documents(
        documents
    )

    if deterministic:

        for position, node in enumerate(nodes):

            document_id = node.metadata[
                "catalog_document_id"
            ]

            node.id_ = str(
                uuid.uuid5(
                    uuid.NAMESPACE_URL,
                    f"{document_id}:chunk:{position}"
                )
            )

    print(f"Nodes generated: {len(nodes)}")

    return nodes


def main():

    # Stage 1: Load documents
    documents = load_documents()

    if not documents:
        print("No documents found in the data directory.")
        return

    # Stage 2: Split documents into nodes
    nodes = split_documents(documents)

    # Stage 3: Display sample output
    print("\n--- SAMPLE NODE ---")

    print(nodes[0].get_content())

    print("\n--- NODE METADATA ---")

    print(nodes[0].metadata)


if __name__ == "__main__":
    main()
