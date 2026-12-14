import io
import tempfile

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import upload_queue as queue
import upload_service as service


def upload(
    key,
    content=b"Machine learning sample document.",
    filename="sample.txt",
    user_id="USER001"
):

    return service.store_and_enqueue(
        file=io.BytesIO(content),
        file_name=filename,
        user_id=user_id,
        idempotency_key=key
    )


def run_tests():

    # 1. Valid upload

    job, created = upload("request-001")

    assert created is True
    assert job["status"] == "PENDING"
    assert Path(job["file_path"]).exists()

    print("PASS: Valid document uploaded")

    # 2. Duplicate request

    duplicate, created = upload("request-001")

    assert created is False
    assert duplicate["job_id"] == job["job_id"]
    assert len(list(service.UPLOAD_DIR.iterdir())) == 1

    print("PASS: Duplicate upload creates no additional file or job")

    # 3. Same key with different content

    try:
        upload(
            "request-001",
            content=b"Different document"
        )
    except queue.IdempotencyConflictError:
        pass
    else:
        raise AssertionError("Conflict was not rejected")

    assert len(list(service.UPLOAD_DIR.iterdir())) == 1

    print("PASS: Conflicting upload rejected")

    # 4. Unsupported file format

    try:
        upload(
            "request-002",
            filename="sample.exe"
        )
    except service.UploadValidationError:
        pass
    else:
        raise AssertionError("Invalid format accepted")

    print("PASS: Unsupported file format rejected")

    # 5. Empty document

    try:
        upload("request-003", content=b"")
    except service.UploadValidationError:
        pass
    else:
        raise AssertionError("Empty document accepted")

    print("PASS: Empty document rejected")

    # 6. Oversized document

    try:
        upload(
            "request-004",
            content=b"x" * (service.MAX_FILE_SIZE + 1)
        )
    except service.FileTooLargeError:
        pass
    else:
        raise AssertionError("Oversized document accepted")

    print("PASS: Oversized document rejected")

    # 7. Invalid PDF

    try:
        upload(
            "request-005",
            filename="sample.pdf",
            content=b"This is not a PDF"
        )
    except service.UploadValidationError:
        pass
    else:
        raise AssertionError("Invalid PDF accepted")

    print("PASS: Invalid PDF rejected")

    # 8. Path traversal

    try:
        upload(
            "request-006",
            filename="../../sample.txt"
        )
    except service.UploadValidationError:
        pass
    else:
        raise AssertionError("Unsafe filename accepted")

    print("PASS: Path traversal rejected")

    # 9. Failed uploads leave no redundant files

    assert len(list(service.UPLOAD_DIR.iterdir())) == 1

    print("PASS: Failed uploads cleaned up")

    # 10. Concurrent duplicate requests

    with ThreadPoolExecutor(max_workers=10) as executor:

        results = list(
            executor.map(
                lambda _: upload("concurrent-upload"),
                range(10)
            )
        )

    job_ids = {
        result[0]["job_id"]
        for result in results
    }

    created_count = sum(
        result[1] for result in results
    )

    assert len(job_ids) == 1
    assert created_count == 1

    assert len(list(service.UPLOAD_DIR.iterdir())) == 2

    print("PASS: Concurrent uploads create one job and one file")

    # 11. User isolation

    other_job, created = upload(
        "request-001",
        user_id="USER002"
    )

    assert created is True
    assert other_job["job_id"] != job["job_id"]

    assert queue.get_upload_job(
        other_job["job_id"],
        "USER001"
    ) is None

    print("PASS: Upload jobs isolated by user")

    print("\nALL 11 UPLOAD SERVICE TESTS PASSED")


if __name__ == "__main__":

    original_db = queue.QUEUE_DB_PATH
    original_dir = service.UPLOAD_DIR

    try:

        with tempfile.TemporaryDirectory() as temp_dir:

            queue.QUEUE_DB_PATH = (
                Path(temp_dir) / "test_queue.db"
            )

            service.UPLOAD_DIR = (
                Path(temp_dir) / "uploads"
            )

            queue.initialize_upload_queue()

            run_tests()

    finally:

        queue.QUEUE_DB_PATH = original_db
        service.UPLOAD_DIR = original_dir