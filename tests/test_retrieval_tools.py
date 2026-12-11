
from tools.retrieval_tools import retrieve_content

from retrieval_config import (
    RETRIEVAL_SIMILARITY_CUTOFF
)

from authorization import (
    initialize_authorization_db,
    get_authorized_document_ids
)


def main():

    initialize_authorization_db()

    rahul_ids = get_authorized_document_ids(
        "USER001"
    )

    amit_ids = get_authorized_document_ids(
        "USER002"
    )

    test_cases = [
        (
            "Rahul authorized retrieval",
            "What is machine learning?",
            rahul_ids
        ),
        (
            "Amit authorized retrieval",
            "What are vector databases?",
            amit_ids
        ),
        (
            "Restricted retrieval",
            "What is machine learning?",
            ["DOC001", "DOC002"]
        ),
        (
            "Single document retrieval",
            "What are the cloud service models?",
            ["DOC001"]
        ),
        (
            "Wrong document selection",
            "What is machine learning?",
            ["DOC001"]
        ),
        (
            "Empty document selection",
            "What is machine learning?",
            []
        ),
        (
            "Unrelated question",
            "Who won the 2011 Cricket World Cup?",
            rahul_ids
        ),
        (
            "Rahul searches Amit's content",
            "Explain Terraform infrastructure automation.",
            rahul_ids
        ),
        (
            "Amit searches Rahul's content",
            "Explain supervised machine learning.",
            amit_ids
        )
    ]

    for title, query, document_ids in test_cases:

        print(f"\n===== {title} =====")

        results = retrieve_content(
            query=query,
            document_ids=document_ids
        )

        print("Documents allowed:", document_ids)
        print("Results found:", len(results))

        for result in results:

            print("\nDocument ID:", result["document_id"])
            print("File:", result["file_name"])
            print("Owner:", result["owner"])
            print("Score:", result["similarity_score"])
            print("Content:", result["content"])

            assert result["document_id"] in document_ids

            assert (
                result["similarity_score"]
                >= RETRIEVAL_SIMILARITY_CUTOFF
            )

        if not document_ids:
            assert results == []

        if title in {
            "Rahul authorized retrieval",
            "Amit authorized retrieval"
        }:
            assert results, "Expected accessible content."

        print("PASSED")

    print("\nAll retrieval tool tests passed.")


if __name__ == "__main__":
    main()
