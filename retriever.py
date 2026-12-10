
from indexing import load_index
from postprocessor import get_similarity_postprocessor

from llama_index.core.vector_stores import (
    MetadataFilter,
    MetadataFilters,
    FilterOperator
)

from retrieval_config import (
    SIMILARITY_TOP_K,
    RETRIEVAL_SIMILARITY_CUTOFF
)


def create_retriever(
    index,
    top_k=SIMILARITY_TOP_K,
    document_ids=None
):

    if document_ids is None:
        return index.as_retriever(
            similarity_top_k=top_k
        )

    if not document_ids:
        raise ValueError(
            "No matching document IDs provided."
        )

    filters = MetadataFilters(
        filters=[
            MetadataFilter(
                key="catalog_document_id",
                value=document_ids,
                operator=FilterOperator.IN
            )
        ]
    )

    return index.as_retriever(
        similarity_top_k=top_k,
        filters=filters
    )


def retrieve_documents(retriever, query):

    nodes = retriever.retrieve(query)

    print("Nodes before filtering:", len(nodes))

    postprocessor = get_similarity_postprocessor(
    cutoff=RETRIEVAL_SIMILARITY_CUTOFF
)

    filtered_nodes = postprocessor.postprocess_nodes(
        nodes
    )

    print("Nodes after filtering:", len(filtered_nodes))

    return filtered_nodes


def main():

    index = load_index()

    retriever = create_retriever(
        index,
        top_k=3
    )

    print("\n===== RETRIEVAL TESTING =====")
    print("Type 'exit' to quit.")

    while True:

        query = input("\nQuery: ").strip()

        if query.lower() == "exit":
            break

        if not query:
            continue

        nodes = retrieve_documents(
            retriever,
            query
        )

        print(f"\nRetrieved nodes: {len(nodes)}")

        for rank, node in enumerate(nodes, start=1):

            print(f"\n--- RESULT {rank} ---")

            print(
                "File:",
                node.node.metadata.get(
                    "file_name", "Unknown"
                )
            )

            print("Score:", node.score)

            print("Content:")
            print(node.node.get_content())


if __name__ == "__main__":
    main()
