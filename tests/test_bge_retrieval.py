
from indexing import load_index
from retriever import create_retriever

from authorization import (
    initialize_authorization_db,
    get_authorized_document_ids
)


def main():

    initialize_authorization_db()

    index = load_index()

    test_users = {
        "Rahul": "USER001",
        "Amit": "USER002"
    }

    queries = [
        "What is cloud computing?",
        "Explain supervised learning.",
        "What are vector databases?",
        "How can Terraform automate infrastructure?",
        "Who won the cricket world cup?",
        "How do I prepare chocolate cake?"
    ]

    for username, user_id in test_users.items():

        authorized_ids = get_authorized_document_ids(
            user_id
        )

        retriever = create_retriever(
            index,
            top_k=5,
            document_ids=authorized_ids
        )

        print(f"\n===== USER: {username} =====")
        print("Authorized IDs:", authorized_ids)

        for query in queries:

            print("\n" + "=" * 60)
            print("QUERY:", query)

            nodes = retriever.retrieve(query)

            for rank, node in enumerate(nodes, start=1):

                metadata = node.node.metadata

                assert metadata.get(
                    "catalog_document_id"
                ) in authorized_ids

                print(
                    f"\nRank {rank}:",
                    metadata.get("file_name")
                )

                print(f"Score: {node.score:.4f}")

                print(
                    "Content:",
                    node.node.get_content()[:150]
                )

    print("\nBGE retrieval authorization tests passed.")


if __name__ == "__main__":
    main()
