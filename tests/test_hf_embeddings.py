import time

from embeddings import get_embedding_model


def main():

    start_time = time.perf_counter()

    model = get_embedding_model()

    print("Embedding model initialized.")

    initialization_time = time.perf_counter() - start_time

    text = "Cloud computing provides on-demand resources."

    start_time = time.perf_counter()

    embedding = model.get_text_embedding(text)

    execution_time = time.perf_counter() - start_time

    print("Embedding dimensions:", len(embedding))

    print("First 5 values:", embedding[:5])

    print(f"Initialization time: {initialization_time:.2f}s")

    print(f"Embedding generation time: {execution_time:.2f}s")

    assert len(embedding) == 384

    print("Embedding test passed.")


if __name__ == "__main__":
    main()