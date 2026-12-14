import os
import hashlib
import uuid
import asyncio
from pathlib import Path

from fastapi import UploadFile

from authorization import AUTH_DB_PATH
from upload_queue import (
    create_upload_job,
    IdempotencyConflictError
)


UPLOAD_DIR = Path(
    os.getenv(
        "UPLOAD_DIR",
        str(AUTH_DB_PATH.parent / "uploads")
    )
)

ALLOWED_EXTENSIONS = {".pdf", ".txt"}

MAX_FILE_SIZE = 10 * 1024 * 1024

CHUNK_SIZE = 1024 * 1024

class UploadValidationError(Exception):
    pass


class FileTooLargeError(UploadValidationError):
    pass

def validate_upload(
    file_name: str,
    idempotency_key: str
):

    if not file_name:
        raise UploadValidationError(
            "Filename is required"
        )

    if (
        "/" in file_name
        or "\\" in file_name
        or "\x00" in file_name
        or ":" in file_name
        or len(file_name) > 255
    ):
        raise UploadValidationError(
            "Invalid filename"
        )

    extension = Path(file_name).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise UploadValidationError(
            "Only PDF and TXT files are supported"
        )

    if (
        not idempotency_key
        or not idempotency_key.strip()
        or len(idempotency_key) > 128
    ):
        raise UploadValidationError(
            "Invalid idempotency key"
        )

    return extension

def save_uploaded_file(
    file,
    destination: Path,
    extension: str
):

    file_hash = hashlib.sha256()

    total_size = 0

    first_chunk = True

    with destination.open("xb") as output:

        while True:

            chunk = file.read(CHUNK_SIZE)

            if not chunk:
                break

            total_size += len(chunk)

            if total_size > MAX_FILE_SIZE:
                raise FileTooLargeError(
                    "File exceeds the 10 MB limit"
                )

            if first_chunk:

                if (
                    extension == ".pdf"
                    and not chunk.startswith(b"%PDF-")
                ):
                    raise UploadValidationError(
                        "Invalid PDF file"
                    )

                first_chunk = False

            file_hash.update(chunk)

            output.write(chunk)

        if total_size == 0:
            raise UploadValidationError(
                "Empty files are not allowed"
            )

        output.flush()

        os.fsync(output.fileno())

    return file_hash.hexdigest()

def store_and_enqueue(
    file,
    file_name: str,
    user_id: str,
    idempotency_key: str
):

    if not user_id:

        raise PermissionError(
            "Authenticated user required"
        )

    extension = validate_upload(
        file_name,
        idempotency_key
    )

    UPLOAD_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    destination = (
        UPLOAD_DIR / f"{uuid.uuid4().hex}{extension}"
    )

    try:

        file_hash = save_uploaded_file(
            file,
            destination,
            extension
        )

    except Exception:

        destination.unlink(missing_ok=True)

        raise

    try:

        job, created = create_upload_job(
            user_id=user_id,
            idempotency_key=idempotency_key,
            file_name=file_name,
            file_path=str(destination.resolve()),
            file_hash=file_hash
        )

    except IdempotencyConflictError:

        destination.unlink(missing_ok=True)

        raise

    if not created:

        destination.unlink(missing_ok=True)

    return job, created


async def process_upload(
    file: UploadFile,
    user_id: str,
    idempotency_key: str
):

    return await asyncio.to_thread(
        store_and_enqueue,
        file.file,
        file.filename,
        user_id,
        idempotency_key
    )