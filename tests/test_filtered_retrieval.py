
from indexing import load_index
from retriever import create_retriever
from tools.metadata_tools import find_documents

from authorization import (
    initialize_authorization_db,
    get_authorized_document_ids
)


def main():

    initialize_authorization_db()

    authorized_ids = get_authorized_document_ids(
        "USER001"
    )

    index = load_index()

    question = "What is machine learning?"

    documents = find_documents(
        owner="Rahul",
        authorized_document_ids=authorized_ids
    )

    document_ids = [
        document["document_id"]
        for document in documents
    ]

    print("\n===== FINDER RESULTS =====")
    print("Document IDs:", document_ids)

    assert set(document_ids) == {
        "DOC001",
        "DOC002"
    }

    retriever = create_retriever(
        index,
        top_k=3,
        document_ids=document_ids
    )

    nodes = retriever.retrieve(question)

    print("\n===== FILTERED RETRIEVAL =====")

    for i, node in enumerate(nodes, start=1):

        metadata = node.node.metadata

        print(f"\nResult {i}")
        print("Document ID:", metadata.get("catalog_document_id"))
        print("File:", metadata.get("file_name"))
        print("Owner:", metadata.get("owner"))
        print("Score:", node.score)

        assert metadata.get(
            "catalog_document_id"
        ) in document_ids

        assert metadata.get("owner") == "Rahul"

    assert nodes, "No nodes were retrieved."

    amit_ids = get_authorized_document_ids(
        "USER002"
    )

    unauthorized_results = find_documents(
        owner="Rahul",
        authorized_document_ids=amit_ids
    )

    assert unauthorized_results == []

    print("\nFiltered retrieval test passed.")
    print("Cross-user metadata restriction passed.")


if __name__ == "__main__":
    main()
