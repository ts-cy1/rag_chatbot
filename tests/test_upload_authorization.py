import tempfile

from pathlib import Path

import authorization as auth

from tools.metadata_tools import (
    load_metadata,
    load_static_metadata,
    find_documents
)


def run_tests():

    auth.initialize_authorization_db()

    # 1. Existing permissions preserved

    assert set(
        auth.get_authorized_document_ids("USER001")
    ) == {"DOC001", "DOC002", "DOC004"}

    assert set(
        auth.get_authorized_document_ids("USER002")
    ) == {"DOC003", "DOC005", "DOC006"}

    print("PASS: Original document permissions preserved")

    # 2. User lookup

    user = auth.get_user_by_id("USER001")

    assert user["username"] == "rahul"

    assert auth.get_user_by_id("UNKNOWN") is None

    print("PASS: User lookup works")

    job = {
        "document_id": "DOC-UPLOAD001",
        "user_id": "USER001",
        "file_name": "machine_learning.txt",
        "file_path": "uploads/test.txt",
        "file_hash": "test-hash",
        "created_at": "2026-12-11T10:00:00+00:00"
    }

    # 3. Document inaccessible before registration

    assert not auth.is_document_authorized(
        "USER001",
        job["document_id"]
    )

    assert auth.get_uploaded_document(
        job["document_id"]
    ) is None

    print("PASS: Unregistered document inaccessible")

    # 4. Register uploaded document

    auth.register_uploaded_document(
        job,
        node_count=5
    )

    document = auth.get_uploaded_document(
        job["document_id"]
    )

    assert document is not None

    assert document["owner"] == "rahul"

    assert document["node_count"] == 5

    print("PASS: Uploaded document registered")

    # 5. Uploader receives permission

    assert auth.is_document_authorized(
        "USER001",
        job["document_id"]
    )

    print("PASS: Uploader granted document access")

    # 6. Other user denied

    assert not auth.is_document_authorized(
        "USER002",
        job["document_id"]
    )

    print("PASS: Other user denied document access")

    # 7. Combined metadata catalog

    static_documents = load_static_metadata()

    combined_documents = load_metadata()

    assert len(combined_documents) == (
        len(static_documents) + 1
    )

    print("PASS: Uploaded document included in catalog")

    # 8. Finder discovers uploaded document

    results = find_documents(
        file_name="machine_learning.txt",
        authorized_document_ids=(
            auth.get_authorized_document_ids("USER001")
        )
    )

    result_ids = {
        document["document_id"]
        for document in results
    }

    assert "DOC002" in result_ids

    assert job["document_id"] in result_ids

    print("PASS: Finder discovers authorized upload")

    # 9. Finder prevents cross-user discovery

    results = find_documents(
        file_name="machine_learning.txt",
        authorized_document_ids=(
            auth.get_authorized_document_ids("USER002")
        )
    )

    assert job["document_id"] not in {
        document["document_id"]
        for document in results
    }

    print("PASS: Finder prevents unauthorized discovery")

    # 10. Retry registration

    auth.register_uploaded_document(
        job,
        node_count=5
    )

    assert len(auth.get_uploaded_documents()) == 1

    print("PASS: Registration retry creates no duplicate")

    # 11. Conflicting ownership rejected

    conflicting_job = {
        **job,
        "user_id": "USER002"
    }

    try:

        auth.register_uploaded_document(
            conflicting_job,
            node_count=5
        )

    except ValueError:
        pass

    else:

        raise AssertionError(
            "Conflicting ownership was accepted"
        )

    assert not auth.is_document_authorized(
        "USER002",
        job["document_id"]
    )

    print("PASS: Conflicting ownership rejected")

    # 12. Restart authorization database

    auth.initialize_authorization_db()

    assert auth.is_document_authorized(
        "USER001",
        job["document_id"]
    )

    assert auth.get_uploaded_document(
        job["document_id"]
    ) is not None

    print("PASS: Uploaded permissions survive restart")

    # 13. Unknown uploader rejected

    unknown_job = {
        **job,
        "document_id": "DOC-UNKNOWN",
        "user_id": "UNKNOWN"
    }

    try:

        auth.register_uploaded_document(
            unknown_job,
            node_count=5
        )

    except PermissionError:
        pass

    else:

        raise AssertionError(
            "Unknown uploader was accepted"
        )

    assert auth.get_uploaded_document(
        "DOC-UNKNOWN"
    ) is None

    print("PASS: Unknown uploader rejected")

    # 14. Internal metadata not exposed

    for document in auth.get_uploaded_documents():

        assert "file_path" not in document

        assert "file_hash" not in document

        assert "user_id" not in document

    print("PASS: Internal metadata excluded from Finder")

    # 15. Empty index registration rejected

    empty_job = {
        **job,
        "document_id": "DOC-EMPTY"
    }

    try:

        auth.register_uploaded_document(
            empty_job,
            node_count=0
        )

    except ValueError:
        pass

    else:

        raise AssertionError(
            "Empty document registration accepted"
        )

    assert auth.get_uploaded_document(
        "DOC-EMPTY"
    ) is None

    print("PASS: Empty index registration rejected")

    print(
        "\nALL 15 UPLOAD AUTHORIZATION TESTS PASSED"
    )


if __name__ == "__main__":

    original_path = auth.AUTH_DB_PATH

    try:

        with tempfile.TemporaryDirectory() as temp_dir:

            auth.AUTH_DB_PATH = (
                Path(temp_dir) / "authorization_test.db"
            )

            run_tests()

    finally:

        auth.AUTH_DB_PATH = original_path