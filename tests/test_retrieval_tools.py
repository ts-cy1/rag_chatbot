from tools.retrieval_tools import retrieve_content


def main():

    test_cases = [
        (
            "Unrestricted retrieval",
            "What is machine learning?",
            None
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
            None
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

            if document_ids is not None:
                assert result["document_id"] in document_ids

            assert result["similarity_score"] >= 0.45

        if document_ids == []:
            assert not results

    print("\nRetrieval tool tests completed.")


if __name__ == "__main__":
    main()