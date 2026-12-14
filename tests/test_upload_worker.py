import asyncio
import tempfile
import threading

from pathlib import Path

import upload_queue as queue
import worker as worker_module

from worker import UploadWorker


def create_job(key):

    job, _ = queue.create_upload_job(
        user_id="USER001",
        idempotency_key=key,
        file_name="sample.txt",
        file_path="uploads/sample.txt",
        file_hash="test-hash"
    )

    return job


async def wait_for_status(job_id, expected_status):

    for _ in range(200):

        job = await asyncio.to_thread(
            queue.get_upload_job,
            job_id,
            "USER001"
        )

        if job["status"] == expected_status:
            return job

        await asyncio.sleep(0.05)

    raise AssertionError(
        f"Job did not reach {expected_status}"
    )


async def run_tests():

    processed_jobs = []

    processing_started = threading.Event()

    allow_completion = threading.Event()

    def mock_processor(job):

        processed_jobs.append(job["job_id"])

        if job["idempotency_key"] == "failure":

            raise ValueError("Invalid document")

        if job["idempotency_key"] == "retry":

            if job["attempts"] == 1:

                raise worker_module.RetryableProcessingError(
                    "Temporary failure"
                )

        if job["idempotency_key"] == "request-001":

            processing_started.set()

            if not allow_completion.wait(timeout=10):

                raise RuntimeError("Test timed out")

    job = create_job("request-001")

    upload_worker = UploadWorker(mock_processor)

    try:

        # 1. Start worker

        await upload_worker.start()

        assert upload_worker.is_running

        print("PASS: Worker started")

        # 2. Prevent duplicate worker startup

        original_task = upload_worker.task

        await upload_worker.start()

        assert upload_worker.task is original_task

        print("PASS: Duplicate worker startup prevented")

        # 3. Worker automatically claims job

        started = await asyncio.to_thread(
            processing_started.wait,
            5
        )

        assert started

        await wait_for_status(
            job["job_id"],
            "PROCESSING"
        )

        print("PASS: Worker automatically claimed pending job")

        # 4. Retry while processing

        duplicate = await asyncio.to_thread(
            create_job,
            "request-001"
        )

        assert duplicate["job_id"] == job["job_id"]

        assert duplicate["status"] == "PROCESSING"

        print("PASS: Request retry returns processing job")

        # 5. Complete original job

        allow_completion.set()

        await wait_for_status(
            job["job_id"],
            "COMPLETED"
        )

        assert processed_jobs.count(job["job_id"]) == 1

        print("PASS: Original job processed exactly once")

        # 6. Retry completed request

        duplicate = await asyncio.to_thread(
            create_job,
            "request-001"
        )

        assert duplicate["status"] == "COMPLETED"

        assert processed_jobs.count(job["job_id"]) == 1

        print("PASS: Completed request not processed again")

        # 7. Worker continuously reads queue

        second_job = await asyncio.to_thread(
            create_job,
            "request-002"
        )

        await wait_for_status(
            second_job["job_id"],
            "COMPLETED"
        )

        print("PASS: Worker continuously processes new jobs")

        # 8. Permanent processing failure

        failed_job = await asyncio.to_thread(
            create_job,
            "failure"
        )

        await wait_for_status(
            failed_job["job_id"],
            "FAILED"
        )

        print("PASS: Processing failure recorded")

        # 9. Retryable processing failure

        retry_job = await asyncio.to_thread(
            create_job,
            "retry"
        )

        completed = await wait_for_status(
            retry_job["job_id"],
            "COMPLETED"
        )

        assert completed["attempts"] == 2

        assert processed_jobs.count(
            retry_job["job_id"]
        ) == 2

        print("PASS: Temporary failure retries same job")

        # 10. Worker survives failed jobs

        final_job = await asyncio.to_thread(
            create_job,
            "request-003"
        )

        await wait_for_status(
            final_job["job_id"],
            "COMPLETED"
        )

        assert upload_worker.is_running

        print("PASS: Worker continues after processing failure")

    finally:

        allow_completion.set()

        await upload_worker.stop()

    # 11. Graceful shutdown

    assert not upload_worker.is_running

    print("PASS: Worker stopped gracefully")

    # 12. Recover interrupted job after restart

    interrupted = create_job("interrupted")

    claimed = queue.claim_next_job()

    assert claimed["job_id"] == interrupted["job_id"]

    await upload_worker.start()

    try:

        recovered = await wait_for_status(
            interrupted["job_id"],
            "COMPLETED"
        )

        assert recovered["attempts"] == 2

        print("PASS: Interrupted job recovered after restart")

    finally:

        await upload_worker.stop()

    print("\nALL 12 UPLOAD WORKER TESTS PASSED")


if __name__ == "__main__":

    original_path = queue.QUEUE_DB_PATH

    original_poll = worker_module.POLL_INTERVAL

    original_retry = worker_module.ERROR_RETRY_INTERVAL

    try:

        with tempfile.TemporaryDirectory() as temp_dir:

            queue.QUEUE_DB_PATH = (
                Path(temp_dir) / "worker_test.db"
            )

            worker_module.POLL_INTERVAL = 0.05

            worker_module.ERROR_RETRY_INTERVAL = 0.05

            queue.initialize_upload_queue()

            asyncio.run(run_tests())

    finally:

        queue.QUEUE_DB_PATH = original_path

        worker_module.POLL_INTERVAL = original_poll

        worker_module.ERROR_RETRY_INTERVAL = original_retry