from tools.discovery_tools import (
    find_documents_by_keyword
)
from authorization import (
    initialize_authorization_db,
    get_authorized_document_ids
)


def main():
    initialize_authorization_db()

    authorized_ids = get_authorized_document_ids(
        "USER001"
    )
    test_cases = [
        (
            "Basic keyword search",
            {"keyword": "cloud computing"},
            {"DOC001"}
        ),
        (
            "Case-insensitive search",
            {"keyword": "CLOUD COMPUTING"},
            {"DOC001"}
        ),
        (
            "Whitespace normalization",
            {"keyword": "cloud   computing"},
            {"DOC001"}
        ),
        (
            "Combined metadata and keyword search",
            {
                "keyword": "cloud computing",
                "owner": "Rahul"
            },
            {"DOC001"}
        ),
        (
            "Incorrect owner",
            {
                "keyword": "cloud computing",
                "owner": "Amit"
            },
            set()
        ),
        (
            "Machine learning search",
            {"keyword": "supervised learning"},
            {"DOC002"}
        ),
        (
            "Unknown keyword",
            {"keyword": "quantum teleportation"},
            set()
        )
    ]

    for title, arguments, expected_ids in test_cases:

        print(f"\n===== {title} =====")

        results = find_documents_by_keyword(
            **arguments,
            authorized_document_ids=authorized_ids
        )

        actual_ids = {
            document["document_id"]
            for document in results
        }

        print("Arguments:", arguments)
        print("Expected:", expected_ids)
        print("Actual:", actual_ids)

        for document in results:
            print(document)

        assert actual_ids == expected_ids, (
            f"Test failed: {title}"
        )

        assert len(results) == len(actual_ids), (
            "Duplicate documents returned."
        )

        print("PASSED")

    print("\nAll keyword discovery tests passed.")


if __name__ == "__main__":
    main()