import asyncio
import logging

from collections.abc import Callable

from upload_queue import (
    initialize_upload_queue,
    recover_interrupted_jobs,
    claim_next_job,
    complete_job,
    fail_job,
    get_interrupted_jobs
)

logger = logging.getLogger(__name__)

POLL_INTERVAL = 2
ERROR_RETRY_INTERVAL = 5


class RetryableProcessingError(Exception):
    pass



logger = logging.getLogger(__name__)

POLL_INTERVAL = 2
ERROR_RETRY_INTERVAL = 5


class RetryableProcessingError(Exception):
    pass


class UploadWorker:

    def __init__(
        self,
        processor: Callable,
        completion_checker: Callable | None = None
    ):
        self.processor = processor
        self.completion_checker = completion_checker
        self.task = None
        self.stop_event = asyncio.Event()

    @property
    def is_running(self):
        return self.task is not None and not self.task.done()

    async def reconcile_interrupted_jobs(self):

        if self.completion_checker is None:
            return 0

        jobs = await asyncio.to_thread(
            get_interrupted_jobs
        )

        reconciled = 0

        for job in jobs:

            completed = await asyncio.to_thread(
                self.completion_checker,
                job
            )

            if completed:

                updated = await asyncio.to_thread(
                    complete_job,
                    job["job_id"]
                )

                if updated:
                    reconciled += 1

                    logger.info(
                        "Reconciled completed job %s",
                        job["job_id"]
                    )

        return reconciled

    async def start(self):

        if self.is_running:
            return

        await asyncio.to_thread(
            initialize_upload_queue
        )

        reconciled = await self.reconcile_interrupted_jobs()

        logger.info(
            "Reconciled %s completed jobs",
            reconciled
        )

        recovered = await asyncio.to_thread(
            recover_interrupted_jobs
        )

        logger.info(
            "Recovered %s interrupted upload jobs",
            recovered
        )

        self.stop_event.clear()

        self.task = asyncio.create_task(
            self.run(),
            name="document-upload-worker"
        )

        logger.info("Upload worker started")

    async def wait(self, seconds):

        try:

            await asyncio.wait_for(
                self.stop_event.wait(),
                timeout=seconds
            )

        except asyncio.TimeoutError:
            pass

    async def run(self):

        while not self.stop_event.is_set():

            try:

                job = await asyncio.to_thread(
                    claim_next_job
                )

                if job is None:

                    await self.wait(POLL_INTERVAL)

                    continue

                await self.process_job(job)

            except Exception:

                logger.exception(
                    "Upload worker encountered an error"
                )

                await self.wait(ERROR_RETRY_INTERVAL)

    async def process_job(self, job):

        job_id = job["job_id"]

        logger.info(
            "Processing job %s, attempt %s",
            job_id,
            job["attempts"]
        )

        try:

            await asyncio.to_thread(
                self.processor,
                job
            )

        except RetryableProcessingError as error:

            logger.exception(
                "Temporary failure for job %s",
                job_id
            )

            await asyncio.to_thread(
                fail_job,
                job_id,
                str(error),
                True
            )

            await self.wait(ERROR_RETRY_INTERVAL)

        except Exception as error:

            logger.exception(
                "Processing failed for job %s",
                job_id
            )

            await asyncio.to_thread(
                fail_job,
                job_id,
                str(error),
                False
            )

        else:

            completed = await asyncio.to_thread(
                complete_job,
                job_id
            )

            if not completed:

                raise RuntimeError(
                    f"Could not complete job {job_id}"
                )

            logger.info(
                "Job %s completed",
                job_id
            )

    async def stop(self):

        self.stop_event.set()

        if self.task is not None:

            await self.task

            self.task = None

        logger.info("Upload worker stopped")