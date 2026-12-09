from tools.metadata_tools import find_documents


def main():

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

    for title, filters in test_cases:

        print(f"\n===== {title} =====")

        results = find_documents(**filters)

        print(f"Documents found: {len(results)}")

        for document in results:
            print(
                document["document_id"],
                document["file_name"],
                document["owner"],
                document["document_date"]
            )


if __name__ == "__main__":
    main()