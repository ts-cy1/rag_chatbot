
from tools.metadata_tools import find_documents

from authorization import (
    initialize_authorization_db,
    get_authorized_document_ids
)


def main():

    initialize_authorization_db()

    test_users = {
        "Rahul": "USER001",
        "Amit": "USER002"
    }

    test_cases = [
        ("Search by owner", {"owner": "Rahul"}),
        ("Search by name", {"file_name": "machine"}),
        ("Search by date", {"document_date": "2026-12-09"}),
        (
            "Combined search",
            {
                "owner": "Rahul",
                "document_date": "2026-12-08"
            }
        ),
        ("Unknown owner", {"owner": "John"}),
        ("List all documents", {})
    ]

    for username, user_id in test_users.items():

        authorized_ids = get_authorized_document_ids(
            user_id
        )

        print(f"\n===== USER: {username} =====")
        print("Authorized IDs:", authorized_ids)

        for title, filters in test_cases:

            print(f"\n===== {title} =====")

            results = find_documents(
                **filters,
                authorized_document_ids=authorized_ids
            )

            print(f"Documents found: {len(results)}")

            for document in results:

                assert document["document_id"] in authorized_ids

                print(
                    document["document_id"],
                    document["file_name"],
                    document["owner"],
                    document["document_date"]
                )

            if not filters:

                actual_ids = {
                    document["document_id"]
                    for document in results
                }

                assert actual_ids == set(authorized_ids)
                assert len(results) == 3

    results = find_documents(
        authorized_document_ids=[]
    )

    assert results == []

    print("\nAll metadata authorization tests passed.")


if __name__ == "__main__":
    main()
