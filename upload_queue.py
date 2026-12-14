import os
import sqlite3
import uuid

from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone

from authorization import AUTH_DB_PATH


QUEUE_DB_PATH = Path(
    os.getenv(
        "QUEUE_DB_PATH",
        str(AUTH_DB_PATH.parent / "upload_queue.db")
    )
)

MAX_ATTEMPTS = 3

@contextmanager
def get_queue_connection():

    QUEUE_DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(
        str(QUEUE_DB_PATH),
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def current_timestamp():
    return datetime.now(timezone.utc).isoformat()

def initialize_upload_queue():

    with get_queue_connection() as connection:

        connection.execute("PRAGMA journal_mode=WAL")

        connection.execute("""
            CREATE TABLE IF NOT EXISTS upload_jobs (

                job_id TEXT PRIMARY KEY,

                user_id TEXT NOT NULL,

                idempotency_key TEXT NOT NULL,

                document_id TEXT NOT NULL UNIQUE,

                file_name TEXT NOT NULL,

                file_path TEXT NOT NULL,

                file_hash TEXT NOT NULL,

                status TEXT NOT NULL DEFAULT 'PENDING'
                    CHECK (
                        status IN (
                            'PENDING',
                            'PROCESSING',
                            'COMPLETED',
                            'FAILED'
                        )
                    ),

                attempts INTEGER NOT NULL DEFAULT 0,

                error_message TEXT,

                created_at TEXT NOT NULL,

                updated_at TEXT NOT NULL,

                UNIQUE(user_id, idempotency_key)
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_upload_status
            ON upload_jobs(status, created_at)
        """)
class IdempotencyConflictError(Exception):
    pass


def create_upload_job(
    user_id: str,
    idempotency_key: str,
    file_name: str,
    file_path: str,
    file_hash: str
):

    if not user_id or not idempotency_key:
        raise ValueError(
            "User ID and idempotency key are required"
        )

    job_id = str(uuid.uuid4())

    document_id = f"DOC-{uuid.uuid4().hex}"

    timestamp = current_timestamp()

    with get_queue_connection() as connection:

        cursor = connection.execute("""
            INSERT INTO upload_jobs (
                job_id,
                user_id,
                idempotency_key,
                document_id,
                file_name,
                file_path,
                file_hash,
                status,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 'PENDING', ?, ?)

            ON CONFLICT(user_id, idempotency_key)
            DO NOTHING

        """, (
            job_id,
            user_id,
            idempotency_key,
            document_id,
            file_name,
            file_path,
            file_hash,
            timestamp,
            timestamp
        ))

        created = cursor.rowcount == 1

        job = connection.execute("""
            SELECT *
            FROM upload_jobs
            WHERE user_id = ?
            AND idempotency_key = ?
        """, (
            user_id,
            idempotency_key
        )).fetchone()

        if (
            job["file_hash"] != file_hash
            or job["file_name"] != file_name
        ):
            raise IdempotencyConflictError(
                "Idempotency key already used for a different upload"
            )

        return dict(job), created
def get_upload_job(
    job_id: str,
    user_id: str
):

    with get_queue_connection() as connection:

        job = connection.execute("""
            SELECT *
            FROM upload_jobs
            WHERE job_id = ?
            AND user_id = ?
        """, (
            job_id,
            user_id
        )).fetchone()

        return dict(job) if job else None

def claim_next_job():

    with get_queue_connection() as connection:

        connection.execute("BEGIN IMMEDIATE")

        job = connection.execute("""
            SELECT *
            FROM upload_jobs
            WHERE status = 'PENDING'
            AND attempts < ?
            ORDER BY created_at ASC
            LIMIT 1
        """, (MAX_ATTEMPTS,)).fetchone()

        if job is None:
            return None

        connection.execute("""
            UPDATE upload_jobs

            SET status = 'PROCESSING',
                attempts = attempts + 1,
                updated_at = ?,
                error_message = NULL

            WHERE job_id = ?
        """, (
            current_timestamp(),
            job["job_id"]
        ))

        updated_job = connection.execute("""
            SELECT *
            FROM upload_jobs
            WHERE job_id = ?
        """, (
            job["job_id"],
        )).fetchone()

        return dict(updated_job)

def complete_job(job_id: str):

    with get_queue_connection() as connection:

        cursor = connection.execute("""
            UPDATE upload_jobs

            SET status = 'COMPLETED',
                error_message = NULL,
                updated_at = ?

            WHERE job_id = ?
            AND status = 'PROCESSING'
        """, (
            current_timestamp(),
            job_id
        ))

        return cursor.rowcount == 1

def fail_job(
    job_id: str,
    error_message: str,
    retryable: bool = False
):

    with get_queue_connection() as connection:

        cursor = connection.execute("""
            UPDATE upload_jobs

            SET status = CASE
                    WHEN ? = 1 AND attempts < ?
                    THEN 'PENDING'
                    ELSE 'FAILED'
                END,

                error_message = ?,
                updated_at = ?

            WHERE job_id = ?
            AND status = 'PROCESSING'
        """, (
            int(retryable),
            MAX_ATTEMPTS,
            error_message[:1000],
            current_timestamp(),
            job_id
        ))

        return cursor.rowcount == 1
def recover_interrupted_jobs():

    with get_queue_connection() as connection:

        cursor = connection.execute("""
            UPDATE upload_jobs

            SET status = CASE
                    WHEN attempts < ?
                    THEN 'PENDING'
                    ELSE 'FAILED'
                END,

                error_message = 'Previous processing interrupted',

                updated_at = ?

            WHERE status = 'PROCESSING'
        """, (
            MAX_ATTEMPTS,
            current_timestamp()
        ))

        return cursor.rowcount

def get_interrupted_jobs():
    with get_queue_connection() as connection:
        jobs = connection.execute(
            """
            SELECT *
            FROM upload_jobs
            WHERE status = 'PROCESSING'
            ORDER BY created_at ASC
            """
        ).fetchall()

        return [dict(job) for job in jobs]
