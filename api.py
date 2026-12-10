import logging
import json

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse

from workflows.errors import WorkflowTimeoutError

from schemas import ChatRequest, ChatResponse
from chat_service import ChatService


logger = logging.getLogger(__name__)


# ==========================================
# APPLICATION LIFESPAN
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):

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
# NORMAL CHAT ENDPOINT
# ==========================================

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):

    question = request.question.strip()

    if not question:

        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty."
        )

    try:

        service = app.state.chat_service

        result = await service.chat(question)

        return ChatResponse(**result)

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
async def stream_chat(request: ChatRequest):

    question = request.question.strip()

    if not question:

        raise HTTPException(
            status_code=422,
            detail="Question cannot be empty."
        )

    service = app.state.chat_service

    async def event_generator():

        try:

            async for event in service.stream_chat(question):

                yield json.dumps(event) + "\n"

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