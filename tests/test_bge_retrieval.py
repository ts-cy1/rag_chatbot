from indexing import load_index
from retriever import create_retriever


def main():

    index = load_index()

    retriever = create_retriever(
        index,
        top_k=5
    )

    queries = [
        "What is cloud computing?",
        "Explain supervised learning.",
        "What are vector databases?",
        "How can Terraform automate infrastructure?",
        "Who won the cricket world cup?",
        "How do I prepare chocolate cake?"
    ]

    for query in queries:

        print("\n" + "=" * 60)

        print("QUERY:", query)

        nodes = retriever.retrieve(query)

        for rank, node in enumerate(nodes, start=1):

            print(
                f"\nRank {rank}:",
                node.node.metadata.get("file_name")
            )

            print(f"Score: {node.score:.4f}")

            print(
                "Content:",
                node.node.get_content()[:150]
            )


if __name__ == "__main__":
    main()