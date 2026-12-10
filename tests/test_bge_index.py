from vector_store import get_collection


def main():

    collection = get_collection()

    count = collection.count()

    print("Collection:", collection.name)
    print("Total stored nodes:", count)

    assert count > 0, "Collection is empty."

    result = collection.get(
        limit=1,
        include=[
            "embeddings",
            "metadatas",
            "documents"
        ]
    )

    embedding = result["embeddings"][0]

    print("Embedding dimensions:", len(embedding))

    print("\nMetadata:")
    print(result["metadatas"][0])

    print("\nDocument content:")
    print(result["documents"][0][:300])

    assert len(embedding) == 384

    print("\nIndex validation passed.")


if __name__ == "__main__":
    main()