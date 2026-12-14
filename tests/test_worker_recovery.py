import asyncio
import tempfile

from pathlib import Path

import upload_queue as queue
import worker as worker_module

from worker import UploadWorker


async def run_tests():

    with tempfile.TemporaryDirectory() as temp_dir:

        queue.QUEUE_DB_PATH = (
            Path(temp_dir) / "upload_queue.db"
        )

        worker_module.POLL_INTERVAL = 0.1

        queue.initialize_upload_queue()

        processed_jobs = []

        published_documents = set()

        def processor(job):
            processed_jobs.append(job["job_id"])

        def completion_checker(job):
            return job["document_id"] in published_documents

        def create_job(key):

            job, created = queue.create_upload_job(
                user_id="USER001",
                idempotency_key=key,
                file_name="test.txt",
                file_path=str(Path(temp_dir) / "test.txt"),
                file_hash="test-hash"
            )

            assert created is True

            return job

        async def wait_for_status(job_id, expected):

            for _ in range(100):

                job = queue.get_upload_job(
                    job_id,
                    "USER001"
                )

                if job["status"] == expected:
                    return job

                await asyncio.sleep(0.1)

            raise AssertionError(
                f"Job did not reach {expected}"
            )

        # TEST 1: Recover an interrupted job

        job1 = create_job("recovery-test-1")

        claimed = queue.claim_next_job()

        assert claimed["job_id"] == job1["job_id"]
        assert claimed["status"] == "PROCESSING"
        assert claimed["attempts"] == 1

        worker = UploadWorker(
            processor=processor,
            completion_checker=completion_checker
        )

        await worker.start()

        try:

            result = await wait_for_status(
                job1["job_id"],
                "COMPLETED"
            )

            assert result["attempts"] == 2

            assert processed_jobs.count(
                job1["job_id"]
            ) == 1

            print("PASS: Interrupted job recovered")

        finally:
            await worker.stop()

        # TEST 2: Reconcile an already published document

        job2 = create_job("recovery-test-2")

        queue.claim_next_job()

        published_documents.add(job2["document_id"])

        await worker.start()

        try:

            result = await wait_for_status(
                job2["job_id"],
                "COMPLETED"
            )

            assert result["attempts"] == 1

            assert job2["job_id"] not in processed_jobs

            print("PASS: Published document reconciled")

            print("PASS: Unnecessary reprocessing prevented")

        finally:
            await worker.stop()

        # TEST 3: Recover published document at retry limit

        job3 = create_job("recovery-test-3")

        for attempt in range(queue.MAX_ATTEMPTS):

            claimed = queue.claim_next_job()

            assert claimed["job_id"] == job3["job_id"]

            if attempt < queue.MAX_ATTEMPTS - 1:

                queue.fail_job(
                    job3["job_id"],
                    "Simulated temporary failure",
                    retryable=True
                )

        published_documents.add(job3["document_id"])

        await worker.start()

        try:

            result = await wait_for_status(
                job3["job_id"],
                "COMPLETED"
            )

            assert result["attempts"] == queue.MAX_ATTEMPTS

            assert job3["job_id"] not in processed_jobs

            print("PASS: Published job recovered at retry limit")

        finally:
            await worker.stop()

        # TEST 4: Exhausted unpublished job

        job4 = create_job("recovery-test-4")

        for attempt in range(queue.MAX_ATTEMPTS):

            claimed = queue.claim_next_job()

            assert claimed["job_id"] == job4["job_id"]

            if attempt < queue.MAX_ATTEMPTS - 1:

                queue.fail_job(
                    job4["job_id"],
                    "Simulated temporary failure",
                    retryable=True
                )

        await worker.start()

        try:

            result = await wait_for_status(
                job4["job_id"],
                "FAILED"
            )

            assert result["attempts"] == queue.MAX_ATTEMPTS

            assert job4["job_id"] not in processed_jobs

            print("PASS: Exhausted unpublished job marked failed")

        finally:
            await worker.stop()

        print("\nALL 5 WORKER RECOVERY CHECKS PASSED")


if __name__ == "__main__":
    asyncio.run(run_tests())