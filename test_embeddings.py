from ingestion import load_documents, split_documents
from embeddings import get_embedding_model


def main():

    documents = load_documents()

    nodes = split_documents(documents)

    embedding_model = get_embedding_model()

    for node in nodes:

        vector = embedding_model.get_text_embedding(
            node.get_content()
        )

        node.embedding = vector

        print("\n--- EMBEDDING INFORMATION ---")

        print("Node ID:", node.node_id)

        print("Vector dimensions:", len(vector))

        print("First 10 values:", vector[:10])


if __name__ == "__main__":
    main()