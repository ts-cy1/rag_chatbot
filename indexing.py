
from llama_index.core import VectorStoreIndex

from ingestion import load_documents, split_documents
from embeddings import get_embedding_model

from vector_store import (
    get_storage_context,
    get_vector_store,
    get_collection,
    reset_collection
)


def build_index(rebuild=False):

    documents = load_documents()

    if not documents:
        raise ValueError("No documents found.")

    nodes = split_documents(documents)

    if not nodes:
        raise ValueError("No nodes generated.")

    collection = get_collection()

    if collection.count() > 0 and not rebuild:

        print("Index already exists.")
        return load_index()

    embedding_model = get_embedding_model()

    if rebuild:
        reset_collection()

    storage_context = get_storage_context()

    index = VectorStoreIndex(
        nodes=nodes,
        storage_context=storage_context,
        embed_model=embedding_model,
        show_progress=True
    )

    print("\nIndex created successfully.")

    print(
        "Total stored nodes:",
        get_collection().count()
    )

    return index


def load_index():

    index = VectorStoreIndex.from_vector_store(
        vector_store=get_vector_store(),
        embed_model=get_embedding_model()
    )

    print("Existing index loaded successfully.")

    return index


def rebuild_index():

    print("Rebuilding vector index...")

    return build_index(rebuild=True)


if __name__ == "__main__":

    rebuild_index()
