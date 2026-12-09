from fastapi import FastAPI
from schemas import ChatRequest, ChatResponse
app = FastAPI(
    title="Multi-Agent RAG Chatbot",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "RAG Chatbot API is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):

    return ChatResponse(
        answer=f"You asked: {request.question}"
    )