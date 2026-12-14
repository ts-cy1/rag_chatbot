import tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import upload_queue as queue


def create_job(key, user_id="USER001", file_hash="hash123"):
    return queue.create_upload_job(
        user_id=user_id,
        idempotency_key=key,
        file_name="sample.txt",
        file_path="uploads/sample.txt",
        file_hash=file_hash
    )


def run_tests():

    # 1. Create a new job
    job, created = create_job("request-001")

    assert created is True
    assert job["status"] == "PENDING"
    assert job["attempts"] == 0

    job_id = job["job_id"]

    print("PASS: New upload job created")

    # 2. Retry the same request
    duplicate, created = create_job("request-001")

    assert created is False
    assert duplicate["job_id"] == job_id
    assert duplicate["document_id"] == job["document_id"]

    print("PASS: Duplicate request returns existing job")

    # 3. Reuse key with different content
    try:
        create_job("request-001", file_hash="different-hash")
    except queue.IdempotencyConflictError:
        print("PASS: Idempotency conflict rejected")
    else:
        raise AssertionError("Expected idempotency conflict")

    # 4. Job ownership
    assert queue.get_upload_job(job_id, "USER001") is not None
    assert queue.get_upload_job(job_id, "USER002") is None

    print("PASS: Job ownership enforced")

    # 5. Claim a job
    claimed = queue.claim_next_job()

    assert claimed["job_id"] == job_id
    assert claimed["status"] == "PROCESSING"
    assert claimed["attempts"] == 1

    print("PASS: Pending job claimed")

    # 6. Prevent duplicate processing
    assert queue.claim_next_job() is None

    print("PASS: Processing job cannot be claimed again")

    # 7. Simulate request timeout and retry
    duplicate, created = create_job("request-001")

    assert created is False
    assert duplicate["job_id"] == job_id
    assert duplicate["status"] == "PROCESSING"
    assert duplicate["attempts"] == 1

    print("PASS: Request retry does not initiate another task")

    # 8. Complete the job
    assert queue.complete_job(job_id)

    completed = queue.get_upload_job(job_id, "USER001")

    assert completed["status"] == "COMPLETED"

    print("PASS: Job completed successfully")

    # 9. Retry a completed request
    duplicate, created = create_job("request-001")

    assert created is False
    assert duplicate["status"] == "COMPLETED"
    assert queue.claim_next_job() is None

    print("PASS: Completed request is not processed again")

    # 10. Same key from a different user
    other_job, created = create_job(
        "request-001",
        user_id="USER002"
    )

    assert created is True
    assert other_job["job_id"] != job_id

    print("PASS: Idempotency keys isolated by user")

    # 11. Concurrent worker claiming
    with ThreadPoolExecutor(max_workers=5) as executor:
        results = list(
            executor.map(
                lambda _: queue.claim_next_job(),
                range(5)
            )
        )

    claimed_jobs = [
        result for result in results
        if result is not None
    ]

    assert len(claimed_jobs) == 1
    assert claimed_jobs[0]["job_id"] == other_job["job_id"]

    print("PASS: Concurrent claiming is atomic")

    # 12. Recover an interrupted job
    recovered = queue.recover_interrupted_jobs()

    assert recovered == 1

    recovered_job = queue.get_upload_job(
        other_job["job_id"],
        "USER002"
    )

    assert recovered_job["status"] == "PENDING"

    print("PASS: Interrupted job recovered")

    # 13. Retry using the same job
    retried = queue.claim_next_job()

    assert retried["job_id"] == other_job["job_id"]
    assert retried["attempts"] == 2

    print("PASS: Recovery reuses existing job")

    # 14. Handle retryable failure
    assert queue.fail_job(
        retried["job_id"],
        "Temporary processing error",
        retryable=True
    )

    retried_again = queue.claim_next_job()

    assert retried_again["job_id"] == other_job["job_id"]
    assert retried_again["attempts"] == 3

    print("PASS: Retryable failure reuses existing job")

    # 15. Maximum retry limit
    assert queue.fail_job(
        retried_again["job_id"],
        "Repeated processing error",
        retryable=True
    )

    failed = queue.get_upload_job(
        other_job["job_id"],
        "USER002"
    )

    assert failed["status"] == "FAILED"
    assert queue.claim_next_job() is None

    print("PASS: Maximum retry limit enforced")

    # 16. Concurrent duplicate upload requests
    with ThreadPoolExecutor(max_workers=10) as executor:
        results = list(
            executor.map(
                lambda _: create_job("concurrent-request"),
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

    print("PASS: Concurrent requests create only one job")

    # 17. Verify total job count
    with queue.get_queue_connection() as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM upload_jobs"
        ).fetchone()[0]

    assert count == 3

    print("PASS: No duplicate database records")

    print("\nALL 17 UPLOAD QUEUE TESTS PASSED")


if __name__ == "__main__":

    original_path = queue.QUEUE_DB_PATH

    try:
        with tempfile.TemporaryDirectory() as temp_dir:

            queue.QUEUE_DB_PATH = (
                Path(temp_dir) / "test_upload_queue.db"
            )

            queue.initialize_upload_queue()

            run_tests()

    finally:
        queue.QUEUE_DB_PATH = original_path