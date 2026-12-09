
from pathlib import Path

import chromadb

from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.core import StorageContext


DB_PATH = Path(__file__).parent / "chroma_db"

COLLECTION_NAME = "rag_documents"


def get_client():

    return chromadb.PersistentClient(
        path=str(DB_PATH)
    )


def get_collection():

    client = get_client()

    return client.get_or_create_collection(
        name=COLLECTION_NAME
    )


def get_vector_store():

    collection = get_collection()

    return ChromaVectorStore(
        chroma_collection=collection
    )


def get_storage_context():

    return StorageContext.from_defaults(
        vector_store=get_vector_store()
    )


def reset_collection():

    client = get_client()

    collection = get_collection()

    print(f"Removing {collection.count()} existing nodes...")

    client.delete_collection(
        name=COLLECTION_NAME
    )

    client.create_collection(
        name=COLLECTION_NAME
    )

    print("Collection reset successfully.")
