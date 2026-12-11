
import logging
import json
import asyncio
from openai import RateLimitError

from fastapi import FastAPI, HTTPException, Response, Depends, Request
from fastapi.responses import StreamingResponse
from contextlib import asynccontextmanager
from workflows.errors import WorkflowTimeoutError

from authorization import initialize_authorization_db
from chat_service import ChatService

from schemas import (
    ChatRequest,
    ChatResponse,
    LoginRequest,
    LoginResponse
)

from auth import (
    authenticate_user,
    create_access_token,
    revoke_access_token,
    get_current_user,
    ACCESS_TOKEN_COOKIE_NAME,
    ACCESS_TOKEN_DURATION
)

logger = logging.getLogger(__name__)


# ==========================================
# APPLICATION LIFESPAN
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    initialize_authorization_db()

    print("[API] Initializing ChatService...")

    app.state.chat_service = ChatService()

    print("[API] ChatService initialized.")

    yield

    print("[API] Shutting down...")


app = FastAPI(
    title="Multi-Agent RAG Chatbot",
    version="1.0.0",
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

    return {
        "status": "healthy"
    }


# ==========================================
# LOGIN ENDPOINT
# ==========================================

@app.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest, response: Response):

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
async def logout(request: Request, response: Response):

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

        logger.warning("LLM provider rate limit reached.")

        raise HTTPException(
            status_code=429,
            detail="AI service is temporarily rate limited. "
                   "Please try again shortly."
        )

    except WorkflowTimeoutError:

        logger.exception("Workflow execution timed out.")

        raise HTTPException(
            status_code=504,
            detail="Chatbot execution timed out."
        )

    except Exception:

        logger.exception("Chatbot execution failed.")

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

            logger.warning("Streaming LLM rate limit reached.")

            yield json.dumps({
                "type": "error",
                "code": 429,
                "message": (
                    "AI service is temporarily rate limited. "
                    "Please try again shortly."
                )
            }) + "\n"

        except WorkflowTimeoutError:

            logger.exception("Streaming workflow timed out.")

            yield json.dumps({
                "type": "error",
                "code": 504,
                "message": "Chatbot execution timed out."
            }) + "\n"

        except Exception:

            logger.exception("Streaming workflow failed.")

            yield json.dumps({
                "type": "error",
                "code": 500,
                "message": "An internal chatbot error occurred."
            }) + "\n"

    return StreamingResponse(
        event_generator(),
        media_type="application/x-ndjson",
        headers={
            "Cache-Control": "no-cache"
        }
    )
