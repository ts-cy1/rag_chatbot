import asyncio
import io
import tempfile

from pathlib import Path

import authorization as auth
import upload_queue as queue
import upload_service as service
import vector_store
import worker as worker_module

from worker import UploadWorker

from document_processor import process_document

from tools.metadata_tools import find_documents


def create_upload(
    key,
    user_id="USER001",
    content=None
):

    if content is None:

        content = (
            "Quantum computing uses quantum bits "
            "called qubits to process information. "
            "Superposition allows quantum systems "
            "to represent combinations of states. "
        ).encode("utf-8") * 50

    return service.store_and_enqueue(
        file=io.BytesIO(content),
        file_name="quantum_computing.txt",
        user_id=user_id,
        idempotency_key=key
    )


async def wait_for_status(
    job_id,
    user_id,
    expected_status
):

    for _ in range(600):

        job = await asyncio.to_thread(
            queue.get_upload_job,
            job_id,
            user_id
        )

        if job["status"] == expected_status:

            return job

        if job["status"] == "FAILED":

            raise AssertionError(
                f"Unexpected job failure: "
                f"{job['error_message']}"
            )

        await asyncio.sleep(0.2)

    raise AssertionError(
        f"Job did not reach {expected_status}"
    )


async def run_tests():

    auth.initialize_authorization_db()

    queue.initialize_upload_queue()

    collection = vector_store.get_collection()

    # 1. Upload document

    job, created = create_upload(
        "processor-test-001"
    )

    assert created

    assert job["status"] == "PENDING"

    print("PASS: Document uploaded and queued")

    # 2. Verify inaccessible before processing

    assert not auth.is_document_authorized(
        "USER001",
        job["document_id"]
    )

    assert collection.count() == 0

    print("PASS: Pending document is inaccessible")

    # 3. Start actual worker

    upload_worker = UploadWorker(
        process_document
    )

    await upload_worker.start()

    try:

        completed = await wait_for_status(
            job["job_id"],
            "USER001",
            "COMPLETED"
        )

        assert completed["attempts"] == 1

        print("PASS: Actual worker completed ingestion")

        # 4. Verify vector storage

        stored = collection.get(
            where={
                "catalog_document_id":
                    job["document_id"]
            },
            include=[]
        )

        node_count = len(stored["ids"])

        assert node_count > 0

        print("PASS: Document vectors stored")

        # 5. Verify metadata registration

        document = auth.get_uploaded_document(
            job["document_id"]
        )

        assert document is not None

        assert document["node_count"] == node_count

        assert document["owner"] == "rahul"

        print("PASS: Document metadata registered")

        # 6. Verify uploader permission

        assert auth.is_document_authorized(
            "USER001",
            job["document_id"]
        )

        print("PASS: Uploader granted access")

        # 7. Verify cross-user isolation

        assert not auth.is_document_authorized(
            "USER002",
            job["document_id"]
        )

        print("PASS: Other user denied access")

        # 8. Verify Finder discovery

        results = find_documents(
            file_name="quantum_computing.txt",
            authorized_document_ids=(
                auth.get_authorized_document_ids(
                    "USER001"
                )
            )
        )

        assert job["document_id"] in {
            item["document_id"]
            for item in results
        }

        print("PASS: Finder discovers uploaded document")

        # 9. Verify unauthorized Finder discovery

        results = find_documents(
            file_name="quantum_computing.txt",
            authorized_document_ids=(
                auth.get_authorized_document_ids(
                    "USER002"
                )
            )
        )

        assert not results

        print("PASS: Finder prevents cross-user discovery")

        # 10. Retry completed upload

        duplicate, created = create_upload(
            "processor-test-001"
        )

        assert not created

        assert duplicate["job_id"] == job["job_id"]

        assert duplicate["status"] == "COMPLETED"

        assert collection.count() == node_count

        print("PASS: Duplicate request creates no new job")

        # 11. Simulate processing replay after publication

        replay_count = await asyncio.to_thread(
            process_document,
            job
        )

        assert replay_count == node_count

        assert collection.count() == node_count

        assert len(auth.get_uploaded_documents()) == 1

        print("PASS: Processor replay creates no duplicates")

        # 12. Upload corrupted document

        await upload_worker.stop()

        corrupted, _ = create_upload(
            "processor-test-002"
        )

        # Stop the worker before modifying the file
        # to avoid racing against ingestion.

        await upload_worker.stop()

        # Ensure this job has not already completed.

        current = queue.get_upload_job(
            corrupted["job_id"],
            "USER001"
        )

        assert current["status"] == "PENDING"

        Path(corrupted["file_path"]).write_text(
            "Modified document content",
            encoding="utf-8"
        )

        await upload_worker.start()

        for _ in range(200):

            failed = queue.get_upload_job(
                corrupted["job_id"],
                "USER001"
            )

            if failed["status"] == "FAILED":
                break

            await asyncio.sleep(0.05)

        assert failed["status"] == "FAILED"

        assert not auth.is_document_authorized(
            "USER001",
            corrupted["document_id"]
        )

        assert auth.get_uploaded_document(
            corrupted["document_id"]
        ) is None

        print("PASS: Corrupted document rejected")

    finally:

        await upload_worker.stop()

    # 13. Verify permission persistence

    auth.initialize_authorization_db()

    assert auth.is_document_authorized(
        "USER001",
        job["document_id"]
    )

    print("PASS: Document permissions survive restart")

    print("\nALL 13 DOCUMENT PROCESSOR TESTS PASSED")


if __name__ == "__main__":

    original_auth = auth.AUTH_DB_PATH
    original_queue = queue.QUEUE_DB_PATH
    original_uploads = service.UPLOAD_DIR
    original_chroma = vector_store.DB_PATH
    original_poll = worker_module.POLL_INTERVAL

    try:

        with tempfile.TemporaryDirectory(
            ignore_cleanup_errors=True
        ) as temp_dir:

            root = Path(temp_dir)

            auth.AUTH_DB_PATH = root / "auth.db"

            queue.QUEUE_DB_PATH = root / "queue.db"

            service.UPLOAD_DIR = root / "uploads"

            vector_store.DB_PATH = root / "chroma"

            worker_module.POLL_INTERVAL = 0.1

            asyncio.run(run_tests())

    finally:

        auth.AUTH_DB_PATH = original_auth

        queue.QUEUE_DB_PATH = original_queue

        service.UPLOAD_DIR = original_uploads

        vector_store.DB_PATH = original_chroma

        worker_module.POLL_INTERVAL = original_poll