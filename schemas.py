from typing import Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):

    question: str = Field(min_length=1)


class ChatResponse(BaseModel):

    answer: str
    execution_time: float
    finder_executed: bool
    reader_executed: bool
    discovery_method: str | None = None
    document_ids: list[str] | None = None
    retrieved_chunks: int


class LoginRequest(BaseModel):

    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class LoginResponse(BaseModel):

    message: str
    user_id: str
    username: str


UploadStatus = Literal[
    "PENDING",
    "PROCESSING",
    "COMPLETED",
    "FAILED"
]


class UploadResponse(BaseModel):

    job_id: str
    document_id: str
    file_name: str
    status: UploadStatus
    created: bool


class UploadStatusResponse(BaseModel):

    job_id: str
    document_id: str
    file_name: str
    status: UploadStatus
    attempts: int
    error_message: str | None = None
    created_at: str
    updated_at: str