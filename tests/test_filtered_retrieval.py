from indexing import load_index
from retriever import create_retriever
from tools.metadata_tools import find_documents


def main():

    index = load_index()

    question = "What is machine learning?"

    documents = find_documents(owner="Rahul")

    document_ids = [
        document["document_id"]
        for document in documents
    ]

    print("\n===== FINDER RESULTS =====")
    print("Document IDs:", document_ids)

    assert document_ids, "No matching documents found."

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

        assert metadata.get("catalog_document_id") in document_ids
        assert metadata.get("owner") == "Rahul"

    assert nodes, "No nodes were retrieved."

    print("\nFiltered retrieval test passed.")


if __name__ == "__main__":
    main()