
# Agentic RAG Chatbot — Docker Deployment

## 1. Overview

The application is a containerized, multi-agent Retrieval-Augmented
Generation chatbot built using LlamaIndex, FastAPI and Streamlit.

### Technology Stack

- Python 3.12
- LlamaIndex AgentWorkflow
- Groq LLM API
- BAAI/bge-small-en-v1.5 embeddings
- ChromaDB
- FastAPI
- Streamlit
- JWT Authentication
- Docker and Docker Compose

## 2. Architecture

The application consists of two Docker containers:

- Backend: FastAPI, agent orchestration, embeddings,
  document retrieval and JWT authentication.
- Frontend: Streamlit-based conversational interface.

Both containers communicate through an internal Docker
bridge network.

Persistent Docker volumes are used for ChromaDB storage
and the Hugging Face model cache.

## 3. Prerequisites

- Docker Engine or Docker Desktop
- Docker Compose
- Linux x86-64 container support
- Internet connectivity
- Valid Groq API credentials
- Sufficient disk space and available RAM

Python and application dependencies do not need to be
installed separately.

## 4. Delivery Package

rag-chatbot-delivery/
    rag-chatbot-images.tar
    compose.yaml
    .env.example
    data/
    DEPLOYMENT.md

## 5. Image Integrity Verification

Archive: rag-chatbot-images.tar

SHA256:
60B98156E1F9C02EB536F0C4F3259C482FA5F7B951A5A174F19C30FB96FDFE03

Windows PowerShell:

    Get-FileHash rag-chatbot-images.tar -Algorithm SHA256

Linux:

    sha256sum rag-chatbot-images.tar

Compare the generated checksum with the value above.

## 6. Load Docker Images

Open a terminal inside the delivery directory.

    docker load -i rag-chatbot-images.tar

The archive contains:

- rag-chatbot-backend:1.0
- rag-chatbot-frontend:1.0

## 7. Environment Configuration

Create a .env file from .env.example.

Windows PowerShell:

    Copy-Item .env.example .env

Linux:

    cp .env.example .env

Configure the following environment variables:

    GROQ_API_KEY=your_groq_api_key
    GROQ_MODEL=openai/gpt-oss-120b
    JWT_SECRET_KEY=your_generated_secret
    JWT_ALGORITHM=HS256
    ACCESS_TOKEN_EXPIRE_MINUTES=15
    JWT_ISSUER=rag-chatbot
    JWT_AUDIENCE=rag-chatbot-api

Generate a cryptographically secure JWT signing secret.

    docker run --rm --entrypoint python rag-chatbot-backend:1.0 -c "import secrets; print(secrets.token_hex(32))"

Do not share or commit the .env file.

## 8. Start the Application

Validate the configuration:

    docker compose config --quiet

Start the containers:

    docker compose up -d --no-build --pull never

Check container status:

    docker compose ps

The first startup may take several minutes because the
embedding model must be downloaded and the document
index must be initialized.

## 9. Access the Application

Frontend:
http://localhost:8501

Backend:
http://localhost:8000

Swagger API Documentation:
http://localhost:8000/docs

Health Check:
http://localhost:8000/health

The published ports are restricted to localhost.

## 10. Development Authentication

The current implementation includes two predefined
development user accounts.

Request the development credentials from the developer.

Authentication uses signed JWT access tokens with
a default expiration time of 15 minutes.

## 11. Supported Functionality

- Document discovery using metadata
- Keyword-based document discovery
- Semantic document discovery
- Content retrieval
- Multi-agent workflow orchestration
- Streaming chatbot responses
- JWT authentication
- User login and logout
- Persistent vector database storage

## 12. Persistent Storage

The application uses two named Docker volumes:

- chroma_data: stores document embeddings and vector index.
- model_cache: stores downloaded embedding model files.

The data directory is mounted as read-only.

Existing volumes are preserved when containers are
stopped or recreated.

Updating source documents does not automatically guarantee
that an existing vector index is refreshed. Reindexing
must be performed when the document corpus changes.

## 13. Container Management

View running containers:

    docker compose ps

View backend logs:

    docker compose logs -f backend

View frontend logs:

    docker compose logs -f frontend

Restart application:

    docker compose restart

Stop application:

    docker compose stop

Remove application containers and network:

    docker compose down

Do not use docker compose down -v unless deletion of
persistent application volumes is intentional.

## 14. Troubleshooting

Backend unhealthy:
Inspect backend logs and verify environment configuration,
internet access and document availability.

Frontend unavailable:
Verify backend health and host port availability.

Groq authentication failure:
Verify the configured API key and model access.

Slow first startup:
Allow sufficient time for embedding model downloads
and document indexing.

## 15. Current Limitations

- Groq inference requires internet connectivity.
- Authentication uses predefined development accounts.
- JWT revocation is maintained in memory and is lost
  when the backend process restarts.
- Refresh tokens are not currently implemented.
- Document-level access control is not implemented.
- The deployment is intended for local development
  and demonstration, not public production exposure.
- Images are built for Linux x86-64.
- Some Python dependencies are not strictly version-pinned.
- The image archive does not include persistent volumes.

Only approved documents should be processed through
the external LLM provider.

## 16. Developer

Taranjot Singh
AI/ML Intern — Cywarden


# Multi-Agent RAG Chatbot — v1.2 Deployment Guide

## 1. Prerequisites

- Docker Desktop or Docker Engine with Docker Compose.
- Internet connectivity for Groq API requests and initial embedding model downloads.
- Valid Groq API credentials.
- Available ports 8000 and 8501.

## 2. Verify Archive Integrity

```powershell
Get-FileHash .\rag-chatbot-images-v1.2.tar -Algorithm SHA256
```

Compare the generated hash with the value provided in SHA256.txt.

## 3. Load Docker Images

```powershell
docker load -i rag-chatbot-images-v1.2.tar
```

## 4. Configure Environment Variables

```powershell
Copy-Item .env.example .env
```

Configure the Groq API key, model and a secure JWT secret in the .env file.

Replace all placeholder credentials before starting the application.

## 5. Start Application

```powershell
docker compose up -d --wait --wait-timeout 300
```

## 6. Access Application

- Frontend: http://localhost:8501
- Backend API: http://localhost:8000
- API documentation: http://localhost:8000/docs
- Health endpoint: http://localhost:8000/health

## 7. Persistent Storage

The application uses Docker volumes to persist:

- User authentication and authorization records.
- Document upload queue.
- Uploaded documents.
- ChromaDB vector index.
- Embedding model cache.

Do not remove these volumes unless a complete data reset is intended.

The delivery archive contains application images, not existing runtime data.

## 8. Stop Application

```powershell
docker compose down
```

## 9. Release Features

- Multi-agent RAG orchestration.
- Metadata, keyword and semantic document discovery.
- JWT authentication.
- Document-level authorization.
- Streaming chatbot responses.
- Authenticated PDF and TXT uploads.
- Persistent upload queue.
- Background document processing.
- Idempotent request handling.
- Interrupted job recovery.
- Automatic upload status polling.

## 10. Validation

All 93 upload regression checks passed during local development.

Docker functional acceptance testing was reported successful.

## 11. Known Limitations

- Single backend worker deployment.
- Maximum upload size of 10 MB.
- PDF and TXT document formats only.
- No OCR support for scanned documents.
- Session-scoped frontend upload history and idempotency keys.
- No hard execution timeout for stuck processing threads.
- Default demonstration accounts must be secured before production use.
- Exactly-once execution across all failure scenarios is not guaranteed.