
from llama_index.core import VectorStoreIndex

from ingestion import load_documents, split_documents
from embeddings import get_embedding_model

from vector_store import (
    get_storage_context,
    get_vector_store,
    get_collection,
    reset_collection
)

from llama_index.core.schema import MetadataMode
from llama_index.core.vector_stores.utils import (
    node_to_metadata_dict
)


def build_index(rebuild=False):

    if rebuild:

        uploaded_nodes = get_collection().get(
            where={
                "catalog_document_id": {
                    "$nin": [
                        "DOC001",
                        "DOC002",
                        "DOC003",
                        "DOC004",
                        "DOC005",
                        "DOC006"
                    ]
                }
            },
            limit=1,
            include=[]
        )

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


def index_uploaded_document(nodes):

    if not nodes:
        raise ValueError(
            "No nodes generated from uploaded document."
        )

    document_ids = {
        node.metadata["catalog_document_id"]
        for node in nodes
    }

    if len(document_ids) != 1:
        raise ValueError(
            "Expected nodes from a single document."
        )

    document_id = next(iter(document_ids))

    node_ids = [
        node.node_id
        for node in nodes
    ]

    if len(node_ids) != len(set(node_ids)):
        raise ValueError(
            "Duplicate node IDs detected."
        )

    embedding_model = get_embedding_model()

    collection = get_collection()

    batch_size = 32

    for start in range(0, len(nodes), batch_size):

        batch = nodes[start:start + batch_size]

        texts = [
            node.get_content(
                metadata_mode=MetadataMode.EMBED
            )
            for node in batch
        ]

        embeddings = (
            embedding_model.get_text_embedding_batch(
                texts
            )
        )

        metadatas = [
            node_to_metadata_dict(
                node,
                remove_text=True,
                flat_metadata=True
            )
            for node in batch
        ]

        documents = [
            node.get_content(
                metadata_mode=MetadataMode.NONE
            )
            for node in batch
        ]

        collection.upsert(
            ids=[
                node.node_id
                for node in batch
            ],
            embeddings=embeddings,
            metadatas=metadatas,
            documents=documents
        )

    stored = collection.get(
        where={
            "catalog_document_id": document_id
        },
        include=[]
    )

    if set(stored["ids"]) != set(node_ids):
        raise RuntimeError(
            "Stored document nodes do not match expected nodes."
        )

    print(
        f"Document indexed: {document_id}"
    )

    print(
        f"Stored document nodes: {len(node_ids)}"
    )

    return len(node_ids)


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
