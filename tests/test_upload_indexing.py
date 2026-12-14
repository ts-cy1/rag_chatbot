import tempfile

from pathlib import Path

import vector_store

from ingestion import (
    load_uploaded_document,
    split_documents
)

from indexing import (
    index_uploaded_document,
    load_index
)

from retriever import create_retriever


def run_tests():

    original_db_path = vector_store.DB_PATH

    try:

        with tempfile.TemporaryDirectory(
            ignore_cleanup_errors=True
        ) as temp_dir:

            vector_store.DB_PATH = (
                Path(temp_dir) / "chroma_test"
            )

            file_path = (
                Path(temp_dir) / "sample.txt"
            )

            file_path.write_text(
                (
                    "Machine learning enables computers "
                    "to learn from data. "
                    "Supervised learning uses labelled data. "
                    "Unsupervised learning identifies "
                    "hidden patterns in data. "
                ) * 100,
                encoding="utf-8"
            )

            job = {
                "document_id": "DOC-TEST001",
                "file_name": "machine_learning.txt",
                "file_path": str(file_path),
                "created_at": "2026-12-11T10:00:00+00:00",
                "user_id": "USER001"
            }

            documents = load_uploaded_document(
                job,
                owner="rahul"
            )

            nodes = split_documents(
                documents,
                deterministic=True
            )

            collection = vector_store.get_collection()

            # 1. Initial collection is empty

            assert collection.count() == 0

            print("PASS: Isolated test collection initialized")

            # 2. Index uploaded document

            count = index_uploaded_document(nodes)

            assert count == len(nodes)

            assert collection.count() == len(nodes)

            print("PASS: Uploaded document indexed")

            # 3. Verify stored metadata

            stored = collection.get(
                where={
                    "catalog_document_id": "DOC-TEST001"
                },
                include=["metadatas"]
            )

            assert len(stored["ids"]) == len(nodes)

            for metadata in stored["metadatas"]:

                assert metadata["owner"] == "rahul"

                assert (
                    metadata["file_name"]
                    == "machine_learning.txt"
                )

            print("PASS: Document metadata preserved")

            # 4. Retry indexing

            index_uploaded_document(nodes)

            assert collection.count() == len(nodes)

            print("PASS: Retry creates no duplicate vectors")

            # 5. Simulate interrupted indexing

            collection.delete(
                ids=[nodes[0].node_id]
            )

            assert collection.count() == len(nodes) - 1

            index_uploaded_document(nodes)

            assert collection.count() == len(nodes)

            print("PASS: Missing vectors recovered on retry")

            # 6. Index another document

            another_job = {
                **job,
                "document_id": "DOC-TEST002",
                "file_name": "second_document.txt"
            }

            another_documents = load_uploaded_document(
                another_job,
                owner="amit"
            )

            another_nodes = split_documents(
                another_documents,
                deterministic=True
            )

            index_uploaded_document(another_nodes)

            assert collection.count() == (
                len(nodes) + len(another_nodes)
            )

            print("PASS: Incremental indexing preserves existing vectors")

            # 7. Verify LlamaIndex compatibility

            index = load_index()

            retriever = create_retriever(
                index,
                top_k=3,
                document_ids=["DOC-TEST001"]
            )

            results = retriever.retrieve(
                "What is supervised learning?"
            )

            assert results

            print("PASS: Uploaded document is retrievable")

            # 8. Verify retrieval scope

            for result in results:

                assert (
                    result.node.metadata[
                        "catalog_document_id"
                    ] == "DOC-TEST001"
                )

            print("PASS: Retrieval respects document scope")

            # 9. Verify empty nodes rejected

            try:

                index_uploaded_document([])

            except ValueError:
                pass

            else:

                raise AssertionError(
                    "Empty nodes were accepted"
                )

            print("PASS: Empty node list rejected")

            # 10. Verify mixed documents rejected

            try:

                index_uploaded_document(
                    nodes + another_nodes
                )

            except ValueError:
                pass

            else:

                raise AssertionError(
                    "Mixed documents were accepted"
                )

            print("PASS: Mixed document nodes rejected")

            print(
                "\nALL 10 UPLOAD INDEXING TESTS PASSED"
            )

    finally:

        vector_store.DB_PATH = original_db_path


if __name__ == "__main__":

    run_tests()