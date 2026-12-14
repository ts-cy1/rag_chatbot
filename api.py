import logging
import json
import asyncio
import sqlite3
import time

from openai import RateLimitError

from fastapi import (
    FastAPI,
    HTTPException,
    Response,
    Depends,
    Request,
    UploadFile,
    File,
    Header
)

from fastapi.responses import StreamingResponse
from contextlib import asynccontextmanager
from workflows.errors import WorkflowTimeoutError

from authorization import initialize_authorization_db
from chat_service import ChatService

from schemas import (
    ChatRequest,
    ChatResponse,
    LoginRequest,
    LoginResponse,
    UploadResponse,
    UploadStatusResponse
)

from auth import (
    authenticate_user,
    create_access_token,
    revoke_access_token,
    get_current_user,
    ACCESS_TOKEN_COOKIE_NAME,
    ACCESS_TOKEN_DURATION
)

from upload_service import (
    store_and_enqueue,
    UploadValidationError,
    FileTooLargeError
)

from upload_queue import (
    get_upload_job,
    IdempotencyConflictError
)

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

from worker import UploadWorker

from document_processor import (
    process_document,
    is_document_processing_complete
)


logger = logging.getLogger(__name__)


# ==========================================
# APPLICATION LIFESPAN
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    await asyncio.to_thread(
        initialize_authorization_db
    )

    print("[API] Initializing ChatService...")

    app.state.chat_service = ChatService()

    print("[API] ChatService initialized.")

    app.state.upload_worker = UploadWorker(
    processor=process_document,
    completion_checker=is_document_processing_complete
)

    await app.state.upload_worker.start()

    print("[API] Upload worker initialized.")

    try:

        yield

    finally:

        print("[API] Shutting down...")

        await app.state.upload_worker.stop()

        print("[API] Upload worker stopped.")


app = FastAPI(
    title="Multi-Agent RAG Chatbot",
    version="1.2.0",
    lifespan=lifespan
)


# ==========================================
# HOME ENDPOINT
# ==========================================

@app.get("/")
def home():

    return {
        "message": "RAG Chatbot API is running"
    }


# ==========================================
# HEALTH ENDPOINT
# ==========================================

@app.get("/health")
def health_check():

    upload_worker = getattr(
        app.state,
        "upload_worker",
        None
    )

    if upload_worker is None or not upload_worker.is_running:

        raise HTTPException(
            status_code=503,
            detail="Upload worker is unavailable."
        )

    return {
        "status": "healthy",
        "upload_worker": "running"
    }


# ==========================================
# LOGIN ENDPOINT
# ==========================================

@app.post("/login", response_model=LoginResponse)
async def login(
    request: LoginRequest,
    response: Response
):

    user = await asyncio.to_thread(
        authenticate_user,
        request.username,
        request.password
    )

    if user is None:

        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    access_token = create_access_token(user)

    response.set_cookie(
        key=ACCESS_TOKEN_COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=ACCESS_TOKEN_DURATION,
        path="/"
    )

    return LoginResponse(
        message="Login successful",
        user_id=user["user_id"],
        username=user["username"]
    )


# ==========================================
# CURRENT USER ENDPOINT
# ==========================================

@app.get("/me")
async def me(
    current_user: dict = Depends(get_current_user)
):

    return current_user


# ==========================================
# LOGOUT ENDPOINT
# ==========================================

@app.post("/logout")
async def logout(
    request: Request,
    response: Response
):

    token = request.cookies.get(
        ACCESS_TOKEN_COOKIE_NAME
    )

    if token:

        revoke_access_token(token)

    response.delete_cookie(
        key=ACCESS_TOKEN_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=False,
        samesite="lax"
    )

    return {
        "message": "Logout successful"
    }


# ==========================================
# DOCUMENT UPLOAD ENDPOINT
# ==========================================

@app.post(
    "/upload",
    response_model=UploadResponse,
    status_code=202
)
def upload_document(
    file: UploadFile = File(...),
    idempotency_key: str = Header(
        ...,
        alias="Idempotency-Key",
        min_length=1,
        max_length=128
    ),
    current_user: dict = Depends(get_current_user)
):

    try:

        job, created = store_and_enqueue(
            file=file.file,
            file_name=file.filename,
            user_id=current_user["user_id"],
            idempotency_key=idempotency_key
        )

       

        return UploadResponse(
            job_id=job["job_id"],
            document_id=job["document_id"],
            file_name=job["file_name"],
            status=job["status"],
            created=created
        )

    except FileTooLargeError as error:

        raise HTTPException(
            status_code=413,
            detail=str(error)
        )

    except UploadValidationError as error:

        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except IdempotencyConflictError:

        raise HTTPException(
            status_code=409,
            detail=(
                "Idempotency key already used "
                "for a different upload."
            )
        )

    except PermissionError:

        raise HTTPException(
            status_code=403,
            detail="Document upload is not permitted."
        )

    except sqlite3.OperationalError:

        logger.exception(
            "Upload database operation failed."
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Upload service temporarily unavailable. "
                "Retry using the same idempotency key."
            )
        )

    except Exception:

        logger.exception(
            "Document upload failed."
        )

        raise HTTPException(
            status_code=500,
            detail="An internal upload error occurred."
        )


# ==========================================
# UPLOAD STATUS ENDPOINT
# ==========================================

@app.get(
    "/upload/{job_id}",
    response_model=UploadStatusResponse
)
def upload_status(
    job_id: str,
    current_user: dict = Depends(get_current_user)
):

    try:

        job = get_upload_job(
            job_id=job_id,
            user_id=current_user["user_id"]
        )

    except sqlite3.OperationalError:

        logger.exception(
            "Upload status lookup failed."
        )

        raise HTTPException(
            status_code=503,
            detail="Upload status temporarily unavailable."
        )

    if job is None:

        raise HTTPException(
            status_code=404,
            detail="Upload job not found."
        )

    error_message = None

    if job["status"] == "FAILED":

        error_message = (
            "Document processing failed. "
            "Contact support if the issue persists."
        )

    return UploadStatusResponse(
        job_id=job["job_id"],
        document_id=job["document_id"],
        file_name=job["file_name"],
        status=job["status"],
        attempts=job["attempts"],
        error_message=error_message,
        created_at=job["created_at"],
        updated_at=job["updated_at"]
    )


# ==========================================
# NORMAL CHAT ENDPOINT
# ==========================================

@app.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    current_user: dict = Depends(get_current_user)
):

    question = request.question.strip()

    if not question:

        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty."
        )

    try:

        service = app.state.chat_service

        result = await service.chat(
            question=question,
            user_id=current_user["user_id"]
        )

        return ChatResponse(**result)

    except RateLimitError:

        logger.warning(
            "LLM provider rate limit reached."
        )

        raise HTTPException(
            status_code=429,
            detail="AI service is temporarily rate limited. "
                   "Please try again shortly."
        )

    except WorkflowTimeoutError:

        logger.exception(
            "Workflow execution timed out."
        )

        raise HTTPException(
            status_code=504,
            detail="Chatbot execution timed out."
        )

    except Exception:

        logger.exception(
            "Chatbot execution failed."
        )

        raise HTTPException(
            status_code=500,
            detail="An internal chatbot error occurred."
        )


# ==========================================
# STREAMING CHAT ENDPOINT
# ==========================================

@app.post("/chat/stream")
async def stream_chat(
    request: ChatRequest,
    current_user: dict = Depends(get_current_user)
):

    question = request.question.strip()

    if not question:

        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty."
        )

    service = app.state.chat_service

    async def event_generator():

        try:

            async for event in service.stream_chat(
                question=question,
                user_id=current_user["user_id"]
            ):

                yield json.dumps(event) + "\n"

        except RateLimitError:

            logger.warning(
                "Streaming LLM rate limit reached."
            )

            yield json.dumps({
                "type": "error",
                "code": 429,
                "message": (
                    "AI service is temporarily rate limited. "
                    "Please try again shortly."
                )
            }) + "\n"

        except WorkflowTimeoutError:

            logger.exception(
                "Streaming workflow timed out."
            )

            yield json.dumps({
                "type": "error",
                "code": 504,
                "message": "Chatbot execution timed out."
            }) + "\n"

        except Exception:

            logger.exception(
                "Streaming workflow failed."
            )

            yield json.dumps({
                "type": "error",
                "code": 500,
                "message": (
                    "An internal chatbot error occurred."
                )
            }) + "\n"

    return StreamingResponse(
        event_generator(),
        media_type="application/x-ndjson",
        headers={
            "Cache-Control": "no-cache"
        }
    )