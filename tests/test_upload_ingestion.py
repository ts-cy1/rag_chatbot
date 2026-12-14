import tempfile

from pathlib import Path

from ingestion import (
    load_uploaded_document,
    split_documents
)


def run_tests():

    with tempfile.TemporaryDirectory() as temp_dir:

        file_path = Path(temp_dir) / "stored_document.txt"

        file_path.write_text(
            (
                "Machine learning allows computers "
                "to learn patterns from data. "
                "Supervised learning uses labelled data. "
                "Unsupervised learning identifies patterns. "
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

        # 1. Load uploaded document

        documents = load_uploaded_document(
            job,
            owner="rahul"
        )

        assert len(documents) == 1

        print("PASS: Uploaded document loaded")

        # 2. Validate metadata

        metadata = documents[0].metadata

        assert metadata["catalog_document_id"] == "DOC-TEST001"
        assert metadata["file_name"] == "machine_learning.txt"
        assert metadata["owner"] == "rahul"
        assert metadata["document_date"] == "2026-12-11"

        print("PASS: Upload metadata correctly assigned")

        # 3. Internal path not exposed

        assert "file_path" not in metadata

        print("PASS: Internal storage path excluded")

        # 4. Split document

        nodes = split_documents(
            documents,
            deterministic=True
        )

        assert len(nodes) > 1

        print("PASS: Uploaded document split into chunks")

        # 5. Metadata inherited by nodes

        for node in nodes:

            assert (
                node.metadata["catalog_document_id"]
                == "DOC-TEST001"
            )

        print("PASS: Chunk metadata preserved")

        # 6. Unique IDs within document

        first_ids = [
            node.node_id
            for node in nodes
        ]

        assert len(first_ids) == len(set(first_ids))

        print("PASS: Unique chunk IDs generated")

        # 7. Simulate retry

        reloaded = load_uploaded_document(
            job,
            owner="rahul"
        )

        retried_nodes = split_documents(
            reloaded,
            deterministic=True
        )

        second_ids = [
            node.node_id
            for node in retried_nodes
        ]

        assert first_ids == second_ids

        print("PASS: Retry generates identical chunk IDs")

        # 8. Different document ID

        another_job = {
            **job,
            "document_id": "DOC-TEST002"
        }

        another_documents = load_uploaded_document(
            another_job,
            owner="amit"
        )

        another_nodes = split_documents(
            another_documents,
            deterministic=True
        )

        another_ids = {
            node.node_id
            for node in another_nodes
        }

        assert not set(first_ids).intersection(
            another_ids
        )

        print("PASS: Different documents have different IDs")

        # 9. Missing file

        missing_job = {
            **job,
            "file_path": str(
                Path(temp_dir) / "missing.txt"
            )
        }

        try:

            load_uploaded_document(
                missing_job,
                owner="rahul"
            )

        except FileNotFoundError:
            pass

        else:
            raise AssertionError(
                "Missing file was accepted"
            )

        print("PASS: Missing file rejected")

        # 10. Empty document

        file_path.write_text(
            "   ",
            encoding="utf-8"
        )

        try:

            load_uploaded_document(
                job,
                owner="rahul"
            )

        except ValueError:
            pass

        else:
            raise AssertionError(
                "Empty document was accepted"
            )

        print("PASS: Empty document rejected")

    print("\nALL 10 UPLOAD INGESTION TESTS PASSED")


if __name__ == "__main__":

    run_tests()