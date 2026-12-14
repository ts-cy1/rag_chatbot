# Local Agentic RAG Chatbot

A locally hosted Retrieval-Augmented Generation (RAG) chatbot built using Python, LlamaIndex, Ollama, Qwen3 and ChromaDB.

The traditional RAG pipeline remains available. The three-agent implementation uses LlamaIndex AgentWorkflow with a FastAPI backend and Streamlit frontend. Normal HTTP chat and native incremental streaming have been demonstrated. Complete grounded combined-agent execution remains unverified.

**Last updated:** 10 December 2026

## 1. Project Objectives

- Build a fully local document-based AI chatbot.
- Support PDF and TXT document ingestion.
- Generate and store vector embeddings locally.
- Retrieve relevant document content using semantic search.
- Generate responses grounded in retrieved documents.
- Reduce hallucinations through context filtering and prompt engineering.
- Implement a multi-agent architecture using LlamaIndex AgentWorkflow.
- Support document discovery using name, date and owner metadata.
- Maintain separation between document discovery and content retrieval.
- Monitor agent execution, tool calls and handoffs.

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Primary programming language |
| LlamaIndex | RAG pipeline and agent orchestration |
| Ollama | Local model inference |
| Qwen3:8b | Response generation and agent reasoning |
| nomic-embed-text | Local embedding generation |
| ChromaDB | Persistent vector storage |
| PyPDF | PDF document extraction |
| JSON | Document metadata catalog |
| FastAPI | HTTP API endpoints |
| Uvicorn | ASGI server |
| Pydantic | Request and response validation |
| Streamlit | Browser chat interface |
| Requests | HTTP and NDJSON streaming client |
| Asyncio | Asynchronous agent execution |
| Git and GitHub | Version control |
| VS Code | Development environment |

## 3. Current Development Status

### Implemented and demonstrated

- [x] Traditional RAG, metadata enrichment and standalone filtered retrieval.
- [x] Router/Finder/Reader configuration and Router–Finder handoffs.
- [x] Metadata and keyword discovery; Router-to-Reader delegation observed.
- [x] FastAPI, Pydantic validation and reusable ChatService.
- [x] Streamlit integration: greeting and metadata discovery through normal HTTP chat.
- [x] Native Ollama/LlamaIndex streaming, AgentStream, asynchronous service generator and NDJSON transport.
- [x] Live Streamlit response rendering confirmed by developer.

### Verification pending

- [ ] Semantic discovery and complete grounded Reader/combined workflow execution.
- [ ] Multi-agent streaming, error-path tests and concurrent request isolation.
- [ ] Deterministic completion validation, strict final-answer isolation and latency optimization.
- [ ] Persistent conversational memory, incremental indexing and document upload.

## 4. Existing RAG Architecture

The currently operational RAG pipeline follows the architecture below.

```mermaid
flowchart TD
    A[PDF and TXT Documents] --> B[Document Ingestion]
    B --> C[Document Chunking]
    C --> D[Embedding Generation]
    D --> E[ChromaDB Vector Storage]
    F[User Query] --> G[Query Embedding]
    G --> H[Semantic Retrieval]
    E --> H
    H --> I[Similarity Filtering]
    I --> J{Relevant Context Available?}
    J -->|Yes| K[Qwen3 Response Generation]
    J -->|No| L[Insufficient Information Response]
    K --> M[Answer and Source Information]
```

## 5. Multi-Agent Architecture

The Router is the root agent and logical manager. Finder and Reader return control to Router; they do not directly delegate to each other.

```mermaid
flowchart TD
    U[User Query] --> R[Router]
    R -->|Discovery| F[Finder]
    F --> T[Metadata / Keyword / Semantic tools]
    T --> F
    F -->|Document IDs and metadata| R
    R -->|Content analysis| D[Reader]
    D --> V[Scoped retrieval / Full indexed reading]
    V --> D
    D -->|Evidence| R
    R --> A[Final Response]
```

### 5.1 Router Agent

Interprets requests, delegates discovery or content analysis, coordinates handoffs and produces the final response. It has a workflow-state inspection tool. Prompt instructions do not guarantee that it invokes all required tools.

### 5.2 Finder Agent

- Metadata search: case-insensitive partial filename, exact owner and date filters; supplied filters are combined with AND.
- Keyword search: normalized case and whitespace substring matching across eligible indexed chunks, deduplicated by document ID.
- Semantic discovery: embedding-based retrieval of up to 50 eligible chunks, provisional score cutoff of 0.45, grouped by document ID and ranked by maximum retrieved chunk score.

Finder returns metadata, not full document content. Semantic discovery is approximate; keyword matches can be missed across chunk boundaries.

### 5.3 Reader Agent

- `retrieve_content`: targeted semantic retrieval, top 3 with similarity filtering.
- `read_documents`: retrieve all indexed chunks for selected documents when comprehensive reading is required.
- Uses Finder's document IDs to restrict retrieval when discovery has occurred.

Standalone filtered retrieval has passed. Full multi-agent Reader execution has not yet been demonstrated successfully.

### 5.4 Intended execution paths

| Request | Intended path |
|---|---|
| Find documents owned by Rahul | Router → Finder → Router |
| Explain machine learning | Router → Reader → Router |
| Explain each document containing cloud computing | Router → Finder → Router → Reader → Router |

These are intended paths, not deterministic guarantees.

## 6. LlamaIndex AgentWorkflow

AgentWorkflow provides the orchestration mechanism through which specialized agents communicate and transfer control.

The current implementation uses:

- AgentWorkflow
- FunctionAgent
- FunctionTool
- root_agent
- can_handoff_to
- Workflow event streaming

All agents share the same locally hosted Qwen3 model.

Agents use separate LlamaIndex LLM client configurations targeting the same locally hosted model, not three independent model deployments.

### Manager-Worker Pattern

The Router acts as the manager, while the Finder and Reader act as specialized workers.

The root agent defines the starting point of the workflow.

The can_handoff_to parameter defines permitted handoff destinations.

Agent handoffs are LLM-driven and are not guaranteed solely by defining permitted destinations. System prompts guide agent behaviour, while additional programmatic constraints may be required for strict workflow enforcement.

### Shared workflow state

A fresh `Context(workflow)` is created per question. Tools update the state through `ctx.store`.

| Field | Purpose |
|---|---|
| finder_executed | Whether discovery ran |
| document_ids | Selected IDs; None means no selection, [] means no matches |
| matched_documents | Matching metadata |
| discovery_method | Metadata, keyword or semantic |
| reader_executed | Whether content retrieval ran |
| retrieved_content | Retrieved chunks |

An empty discovery result must never become unrestricted retrieval. Fresh contexts do not provide conversational memory. Workflow timeout is 600 seconds.

## 7. Document Ingestion

Documents are loaded from the data directory using LlamaIndex SimpleDirectoryReader.

Currently supported formats:

- PDF
- TXT

The ingestion pipeline supports recursive document discovery. Documents are matched to the metadata catalog by filename; duplicate catalog IDs are rejected. Each chunk inherits `catalog_document_id`, owner and document date. Use unique basenames and maintain catalog coverage.

PDF documents are loaded with page-level metadata where available.

## 8. Document Chunking

LlamaIndex SentenceSplitter is used to divide documents into smaller text chunks.

| Parameter | Value |
|---|---|
| Chunk size | 512 tokens |
| Chunk overlap | 50 tokens |

Chunking improves retrieval granularity and helps control the amount of context supplied to the language model.

## 9. Embedding Generation

Document chunks are converted into numerical vectors using the locally hosted embedding model:

```text
nomic-embed-text:latest
```

Embedding configuration:

| Parameter | Value |
|---|---|
| Provider | Ollama |
| Model | nomic-embed-text |
| Observed embedding dimensions | 768 |
| Inference | Local |

The same embedding model is used for document embeddings and query embeddings.

## 10. Vector Storage

ChromaDB is used for persistent vector storage.

The vector database stores:

- Document embeddings
- Document chunks
- Unique node identifiers
- Associated document metadata

Collection name:

```text
rag_documents
```

The database is accessed through LlamaIndex ChromaVectorStore.

Persistent storage allows the chatbot to reuse an existing index without regenerating embeddings every time the application starts.

## 11. Semantic Retrieval

The retrieval pipeline searches the vector database for document chunks relevant to the user query.

Current configuration:

| Parameter | Value |
|---|---|
| Retrieval method | Vector similarity search |
| Top K | 3 |
| Similarity cutoff | 0.45 |

SimilarityPostprocessor is used to remove retrieved nodes whose scores fall below the configured threshold.

The threshold is provisional and has not been optimized using a formal evaluation dataset.

Similarity scores should not be interpreted as calibrated confidence probabilities.

Scoped retrieval uses a metadata IN filter on `catalog_document_id`. A missing selection allows unrestricted retrieval; an empty selection returns no content.

## 12. Response Generation

Qwen3 is used to generate responses based on retrieved document content.

Current model configuration:

| Parameter | Value |
|---|---|
| Model | qwen3:8b |
| Provider | Ollama |
| Base URL | http://localhost:11434 |
| Configured context window | 8192 tokens |
| Observed Ollama context | 4096 tokens |
| Request timeout | 180 seconds |

The response generation prompt instructs the model to:

- Use only retrieved context.
- Avoid inventing information.
- Avoid relying on external knowledge.
- Return an insufficient-information response when evidence is unavailable.
- Treat retrieved content as reference data rather than executable instructions.

These instructions reduce hallucination risk but do not guarantee hallucination-free responses.

### Agent-specific thinking and performance

`get_llm(thinking: bool = False)` allows per-agent configuration. The latest confirmed selective configuration enabled thinking for Router and Reader and disabled it for Finder. Disabling dedicated thinking does not eliminate reasoning, and does not directly change embeddings or vector similarity.

Ollama reported 100% CPU inference, approximately 5.9 GB loaded model size and a 4096-token context despite the configured 8192. The discrepancy and inference bottlenecks require further investigation.

## 13. Document Metadata Management

A JSON-based metadata catalog supports structured document discovery.

Catalog location:

```text
data/metadata.json
```

Example metadata record:

```json
{
    "document_id": "DOC001",
    "file_name": "cloud_computing.txt",
    "owner": "Rahul",
    "document_date": "2026-12-08"
}
```

The example owner and date are synthetic development values.

### Metadata Attributes

| Attribute | Purpose |
|---|---|
| document_id | Unique identifier for a source document |
| file_name | Document name |
| owner | Assigned document owner |
| document_date | Assigned date associated with the document |

The document identifier connects metadata search results to the corresponding document chunks stored in ChromaDB.

All chunks belonging to the same source document share the same catalog document identifier while retaining independent node identifiers.

Metadata enrichment and filtered vector retrieval are implemented. The indexed field is `catalog_document_id` to avoid collision with LlamaIndex internal identifiers.

## 14. Project Structure

```text
rag_chatbot/
|-- agents/
|   |-- __init__.py
|   |-- router_agent.py
|   |-- finder_agent.py
|   `-- reader_agent.py
|-- tools/
|   |-- __init__.py
|   |-- metadata_tools.py
|   |-- discovery_tools.py
|   |-- retrieval_tools.py
|   `-- workflow_tools.py
|-- tests/
|   |-- test_function_agent.py
|   |-- test_agent_workflow.py
|   |-- test_discovery_tools.py
|   |-- test_filtered_retrieval.py
|   |-- test_metadata_tools.py
|   |-- test_reader_agent.py
|   |-- test_retrieval_tools.py
|   |-- test_chat_service.py
|   |-- test_llm_streaming.py
|   |-- test_agent_streaming.py
|   `-- test_stream_service.py
|-- data/
|   |-- metadata.json
|   |-- cloud_computing.txt
|   |-- machine_learning.txt
|   |-- sample.txt
|   |-- slides-style.pdf
|   |-- vector_database.txt
|   `-- resume.txt
|-- ingestion.py
|-- embeddings.py
|-- indexing.py
|-- vector_store.py
|-- retriever.py
|-- postprocessor.py
|-- prompts.py
|-- query_engine.py
|-- main.py
|-- agent_main.py
|-- workflow.py
|-- api.py
|-- schemas.py
|-- chat_service.py
|-- frontend.py
|-- check_ollama.py
|-- test_ollama.py
|-- test_embeddings.py
|-- test_vector_store.py
|-- test_function_agent.py
|-- requirements.txt
|-- README.md
`-- .gitignore
```

Six sample documents were committed for discovery and retrieval testing. Only authorized documents should be added. The existing duplicate root-level FunctionAgent test is retained pending consolidation.

## 15. Module Responsibilities

| Module | Responsibility |
|---|---|
| ingestion.py | Document loading and chunking |
| embeddings.py | Embedding model configuration |
| vector_store.py | ChromaDB connection and collection management |
| indexing.py | Vector index creation, loading and rebuilding |
| retriever.py | Semantic retrieval |
| postprocessor.py | Similarity-based filtering |
| prompts.py | Response generation instructions |
| query_engine.py | Retrieval and response synthesis |
| main.py | Traditional CLI and configurable LLM initialization |
| agent_main.py | Multi-agent CLI and event monitoring |
| workflow.py | Three-agent factory and initial state |
| api.py | FastAPI routes |
| schemas.py | Pydantic API contracts |
| chat_service.py | Reusable asynchronous workflow execution and event streaming |
| frontend.py | Streamlit chat interface and NDJSON client |
| agents/ | Specialized agent implementations |
| tools/ | Functions exposed to agents |
| tests/ | Agent and workflow testing |
| data/ | Local source documents and metadata |

## 16. Installation and Setup

### Prerequisites

- Python 3.12
- Ollama
- Git
- Sufficient RAM for local model inference

### Step 1: Clone the Repository

For authorized repository users:

```bash
git clone https://github.com/ts-cy1/rag_chatbot.git
cd rag_chatbot
git switch feature/agent-workflow
```

### Step 2: Create a Virtual Environment

Windows PowerShell:

```powershell
python -m venv "$env:USERPROFILE\venvs\rag_env"
```

Activate the environment:

```powershell
& "$env:USERPROFILE\venvs\rag_env\Scripts\Activate.ps1"
```

Keeping the virtual environment outside cloud-synchronized project directories is recommended.

### Step 3: Install Dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Step 4: Download Ollama Models

```bash
ollama pull qwen3:8b
ollama pull nomic-embed-text
```

Verify installed models:

```bash
ollama list
```

### Step 5: Start Ollama

Ensure the Ollama server is running.

```bash
ollama serve
```

This command is unnecessary if the Ollama server is already running.

### Step 6: Add Documents

Place authorized PDF and TXT documents inside the data directory and ensure their filenames and unique IDs match `data/metadata.json`. The current catalog references cloud_computing.txt, machine_learning.txt, sample.txt, slides-style.pdf, vector_database.txt and resume.txt. These sample fixtures were committed separately; verify their availability after cloning.

### Step 7: Build the Vector Index

```bash
python indexing.py
```

This command rebuilds the existing vector collection. Source documents are not deleted, but existing indexed records are replaced.

### Step 8: Start the Chatbot

```bash
python main.py
```

The existing chatbot operates through a command-line interface.

Enter exit to terminate the session.

### Step 9: Start the multi-agent CLI

```powershell
python -u agent_main.py
```

### Step 10: Start the API

```powershell
python -m uvicorn api:app --reload
```

Open http://127.0.0.1:8000/docs. Press Ctrl+C in the server terminal to stop it.

### Step 11: Start Streamlit in a second terminal

Activate the same environment and run from the project root:

```powershell
python -m streamlit run frontend.py
```

Open http://localhost:8501. Keep Ollama and FastAPI running. The frontend uses `/chat/stream`; `/chat` remains available for non-streaming clients.

## 17. Testing

### Document Ingestion

```bash
python ingestion.py
```

### Embedding Generation

```bash
python test_embeddings.py
```

### Vector Database

```bash
python test_vector_store.py
```

### Semantic Retrieval

```bash
python retriever.py
```

### Standalone FunctionAgent

```bash
python -u tests/test_function_agent.py
```

### AgentWorkflow Handoffs

```bash
python -u tests/test_agent_workflow.py
```

### Additional development tests

Run from the project root with the required local documents and index available:

```powershell
python -u -m tests.test_metadata_tools
python -u -m tests.test_filtered_retrieval
python -u -m tests.test_retrieval_tools
python -u -m tests.test_discovery_tools
python -u -m tests.test_reader_agent
python -u -m tests.test_chat_service
```

These are available development test entry points, not a claim that all have passed. Semantic discovery and full Reader tests remain unverified. The independent ChatService metadata test timed out, but subsequent normal HTTP metadata chat succeeded.

### Native streaming tests

```powershell
python -u -m tests.test_llm_streaming
python -u -m tests.test_agent_streaming
python -u -m tests.test_stream_service
```

With FastAPI running, test HTTP streaming in PowerShell:

```powershell
'{"question":"hi"}' | curl.exe -N -X POST "http://127.0.0.1:8000/chat/stream" -H "Content-Type: application/json" --data-binary "@-"
```

These are interactive diagnostic scripts, not a comprehensive automated regression suite.

## 18. Verified AgentWorkflow Results

Test query:

```text
Which documents are owned by Rahul?
```

Observed execution sequence:

```text
Router activated
Router calls handoff
Finder activated
Finder calls find_documents
Metadata tool returns matching documents
Finder calls handoff
Router activated
Router generates final response
```

Observed response:

```text
The documents owned by Rahul are:

1. Security Policy.pdf
2. Cloud Report.pdf
```

These document names are synthetic test records used to validate agent communication.

### Validated Capabilities

| Capability | Result |
|---|---|
| Local LLM connectivity | Passed |
| FunctionAgent execution | Passed |
| FunctionTool execution | Passed |
| Tool argument extraction | Passed |
| Router-to-Finder handoff | Passed |
| Finder-to-Router handoff | Passed |
| Manager-generated final response | Passed |
| Workflow event monitoring | Passed |
| Reader Agent integration | Implemented; full execution pending |
| Three-agent workflow | Configured; combined-query test unsuccessful |

An earlier workflow test demonstrated that the Finder could terminate the workflow directly without returning control to the Router.

The Finder system prompt was strengthened to explicitly require a handoff back to the Router. A subsequent execution trace confirmed the intended handoff sequence.

This validates the prototype for the tested query but does not establish deterministic handoff reliability across all queries.

### Day 2 observations

Keyword discovery for `cloud computing` identified DOC001 (cloud_computing.txt) and DOC006 (resume.txt). With thinking disabled for all agents, Router skipped Reader and generated unsupported document explanations, including deployment models absent from the source. With Router and Reader thinking enabled and Finder thinking disabled, the workflow reached Reader but timed out after 600 seconds before retrieval. A Router-on/Finder-off/Reader-off diagnostic was proposed but not confirmed. These results do not establish grounded end-to-end execution.

## 19. Workflow Event Monitoring

The AgentWorkflow prototype uses event streaming to monitor agent execution.

| Event | Purpose |
|---|---|
| AgentInput | Identifies the currently active agent |
| AgentStream | Incremental model text and agent identity |
| AgentOutput | Completed agent output event (not consumed by the current service) |
| ToolCall | Identifies tool invocation and arguments |
| ToolCallResult | Displays tool execution results |

Event monitoring helps identify:

- Incorrect agent routing
- Missing handoffs
- Repeated tool calls
- Premature workflow termination
- Potential handoff loops

Timing instrumentation uses `time.perf_counter()`. A streaming service greeting completed in 144.39 seconds. This is a single observation, not a performance benchmark.

## 20. Version Control

The project uses a branch-based development workflow.

| Branch | Purpose |
|---|---|
| main | Stable traditional RAG implementation |
| feature/agent-workflow | Multi-agent architecture development |

Switch to the development branch:

```bash
git switch feature/agent-workflow
```

Commit naming conventions:

```text
feat: introduce new functionality
fix: resolve an existing issue
docs: update documentation
test: add or modify tests
refactor: improve existing implementation
chore: maintenance and configuration
```

Changes should be tested before merging into the main branch.

## 21. Security and Privacy

The project uses locally hosted models for inference and embedding generation.

Security considerations:

- Environment files must not be committed.
- Virtual environments must not be committed.
- Generated vector databases must not be committed.
- Confidential source documents must not be uploaded without authorization.
- Sensitive tool arguments and document content should not be exposed through production logs.
- Retrieved document content must be treated as untrusted input.
- Repository access must follow organizational policies.

The environment file has been removed from the current tracked repository version. Historical commits may still contain it, so any previously exposed credentials must be rotated and historical cleanup coordinated where necessary.

## 22. Current Limitations

- Combined discovery and content analysis has not completed successfully with verified grounding. Router can skip Reader; deterministic completion validation is pending.
- CPU inference and repeated LLM calls can exceed the 600-second workflow timeout. Streaming improves perceived responsiveness, not inference speed.
- Router-only streaming is provisional: intermediate text can appear before reset. Strict final-answer isolation is not implemented.
- Concurrent requests, shared workflow safety and client-disconnection cancellation remain unverified. Some synchronous tool operations may still block the event loop.
- Semantic discovery is approximate; keyword matching is limited to indexed chunks. Similarity cutoff is provisional.
- Full document reading can exceed the model context window. New documents require manual, non-atomic index rebuilding.
- Streamlit history is display-only; fresh workflow contexts do not provide conversational memory.
- No authentication or production deployment validation. Health endpoint checks liveness only. Scanned PDFs may require OCR.
- Streaming exception handling is implemented but error paths have not been independently verified.

## 23. Development Roadmap

| Phase | Status |
|---|---|
| Traditional RAG | Operational for tested scenarios |
| AgentWorkflow and metadata management | Implemented; Router–Finder handoffs verified |
| Multi-agent integration | Combined grounding and latency unresolved |
| FastAPI and Streamlit | Normal chat integration demonstrated |
| Native streaming | End-to-end live rendering demonstrated |
| Evaluation and optimization | Pending multi-agent, concurrency and error-path tests |

## 24. Project Status

Active development on `feature/agent-workflow`. Day 3 application and streaming test commits were pushed successfully, with a clean working tree reported. The traditional CLI and normal API remain available. Review and further testing are required before merging into main.

## 25. FastAPI and Application Integration

```mermaid
flowchart TD
    S[Streamlit] -->|POST /chat/stream| A[FastAPI]
    A --> C[ChatService]
    C --> W[AgentWorkflow]
    W --> O[Ollama and ChromaDB tools]
    W -->|AgentStream and workflow events| C
    C -->|Event dictionaries| A
    A -->|NDJSON| S
```

| Method | Endpoint | Behavior |
|---|---|---|
| GET | `/` | API running message |
| GET | `/health` | Liveness status |
| POST | `/chat` | Complete workflow response as JSON |
| POST | `/chat/stream` | Incremental NDJSON events |
| GET | `/docs` | Generated Swagger UI |

The application lifespan initializes one reusable ChatService. Each request creates a fresh workflow Context. `ChatRequest` requires a nonempty string question; both routes strip whitespace and reject empty questions with HTTP 422.

Example request:

```json
{"question":"Find all documents owned by Rahul."}
```

`ChatResponse` includes `answer`, `execution_time` (seconds), `finder_executed`, `reader_executed`, `discovery_method`, `document_ids` and `retrieved_chunks`. The normal route returns HTTP 504 for workflow timeout and HTTP 500 for unexpected errors.

### Native streaming protocol

`ChatService.stream_chat()` is an asynchronous generator consuming `handler.stream_events()`. It yields Router text deltas, workflow status and reset events, then awaits the handler and yields the final answer with execution statistics. FastAPI serializes each event as JSON followed by a newline using `StreamingResponse` with media type `application/x-ndjson`.

| Event | Meaning |
|---|---|
| status | Active agent, tool invocation or completion |
| delta | Newly generated provisional Router text |
| reset | Clear provisional text when a tool is invoked |
| done | Authoritative final answer and execution statistics |
| error | Failure message and application error code |

Illustrative NDJSON stream:

```json
{"type":"status","agent":"Router"}
{"type":"delta","content":"Hello"}
{"type":"delta","content":"!"}
{"type":"done","answer":"Hello!","execution_time":144.39,"finder_executed":false,"reader_executed":false,"discovery_method":null,"document_ids":null,"retrieved_chunks":0}
```

The example combines illustrative chunk boundaries with the observed greeting duration; it is not a captured wire trace. After HTTP streaming starts, failures are reported as in-band error events (code 504 or 500), not a changed HTTP status.

### Streamlit frontend

The client uses synchronous `requests.post(stream=True, timeout=(5, 620))` and `iter_lines(chunk_size=1)` to consume NDJSON incrementally. Separate `st.empty()` placeholders display workflow status and accumulating text. Reset clears provisional text; done replaces it with the final answer and saves only that answer in session history. Errors and premature stream termination clear incomplete output. The small chunk size favors responsiveness over processing efficiency.

### Asynchronous execution

FastAPI routes, ChatService and workflow event consumption use asynchronous Python. Keyword/semantic discovery and Reader retrieval wrappers offload blocking operations using `asyncio.to_thread`. Streamlit and Requests remain synchronous. A fresh Context helps isolate request state, but shared workflow and Ollama concurrency have not been validated. Sequential agent dependencies remain sequential; asynchronous execution does not guarantee parallel inference.

### Added dependencies

```text
fastapi==0.166.0
pydantic==2.14.4
requests==2.34.2
streamlit==1.68.0
uvicorn==0.56.0
```

Versions reported by the development environment; use the committed requirements.txt as the installation source.

### Day 3 verification results

| Test | Result |
|---|---|
| Normal HTTP metadata discovery | DOC001 cloud_computing.txt and DOC002 machine_learning.txt returned for Rahul |
| Normal HTTP greeting | Successful |
| Native LLM incremental output | Confirmed |
| AgentWorkflow greeting streaming | Confirmed |
| Streaming ChatService greeting | Successful; 144.39 seconds |
| HTTP NDJSON streaming | Developer confirmed |
| Streamlit live rendering | Developer confirmed |
| Combined multi-agent streaming, error paths and concurrency | Pending |

The successful normal metadata trace reached the final Router at 392.92 seconds; total duration was not recorded. The earlier independent metadata service test timed out at 600 seconds. These observations motivate latency investigation, not claims of optimized performance.

### Next steps

1. Verify metadata, Reader and combined-query streaming, including grounding and empty discovery.
2. Measure time to first visible text and total latency; investigate CPU inference and thinking configuration.
3. Test error events, health responsiveness during inference and simultaneous requests.
4. Add deterministic completion checks, strict final-answer isolation and cancellation handling.
5. Evaluate retrieval quality and implement conversational memory separately.


## Groq Migration and Authentication

### LLM Provider Migration

- Migrated from locally hosted Ollama to Groq's cloud-based LLM inference.
- Retained LlamaIndex AgentWorkflow and the existing multi-agent architecture.
- Supports asynchronous execution, function calling, agent handoffs and native streaming.
- LLM configuration is managed through environment variables.

### Embedding and Retrieval Optimization

- Embedding model: BAAI/bge-small-en-v1.5
- Embedding dimensions: 384
- Vector database: ChromaDB
- Chunk size: 384 tokens
- Chunk overlap: 50 tokens
- Retrieval top-k: 3
- Retrieval similarity threshold: 0.52
- Semantic discovery threshold: 0.45
- Embedding model caching to avoid repeated initialization.

### Authentication and Session Management

Implemented cookie-based authentication using FastAPI.

Features:
- Two predefined users with unique user IDs.
- No signup required.
- Credential validation using secrets.compare_digest().
- Cryptographically random session tokens.
- Server-side in-memory session storage.
- HTTP-only session cookies.
- Session expiration after 3600 seconds.
- Independent sessions for multiple users.
- Server-side session invalidation on logout.
- Session count logging.
- Protected chatbot endpoints.

### API Endpoints

| Method | Endpoint | Authentication |
|--------|----------|----------------|
| GET | / | Public |
| GET | /health | Public |
| POST | /login | Public |
| GET | /me | Required |
| POST | /logout | Session-aware |
| POST | /chat | Required |
| POST | /chat/stream | Required |

### Frontend Authentication

The Streamlit frontend provides:
- Username and password login interface.
- Persistent HTTP client using requests.Session().
- Independent session state for each Streamlit client.
- Authenticated chatbot streaming.
- User identity displayed in the sidebar.
- Logout functionality.
- Conversation display cleared when switching accounts.

### Environment Configuration

Create a local .env file containing:

GROQ_API_KEY=your_api_key
GROQ_MODEL=openai/gpt-oss-120b

Never commit the .env file or API credentials.

### Running the Application

Start the FastAPI backend:

```bash
python -m uvicorn api:app --reload
```

Start Streamlit in a separate terminal:

```bash
python -m streamlit run frontend.py
```

### Authentication Testing

Run the authentication unit tests:

```bash
python -m tests.test_auth
```

With FastAPI running, execute the integration tests:

```bash
python -m tests.test_auth_api
```

Verified:
- Successful authentication for both users.
- Unique session cookies.
- Independent user identities.
- Cookie removal on logout.
- Rejection of logged-out users.
- Server-side session token invalidation.
- Isolation between active user sessions.

### Current Limitations

- Hardcoded credentials are intended for development only.
- Sessions are stored in memory and lost on server restart.
- Session storage is not shared across multiple backend workers.
- HTTPS-only cookies are not enabled for local development.
- No maximum active session limit.
- Automatic frontend session-expiration handling is pending.
- Authentication does not enforce document-level authorization.
- Retrieval thresholds require broader evaluation before production use.



## JWT Authentication

The application uses JSON Web Tokens (JWT) for user
authentication, replacing the previous server-side
session-based authentication mechanism.

Authentication is implemented using PyJWT and integrated
with FastAPI and the Streamlit frontend.

### Authentication Features

- Credential-based login using predefined development users.
- HS256-signed JWT access tokens.
- Configurable access token expiration.
- HTTP-only cookie-based token transport.
- Signature, issuer and audience validation.
- Mandatory JWT claim validation.
- Unique token identifiers for independent logins.
- Immediate token revocation through an in-memory denylist.
- Independent authentication for multiple users.
- Frontend authentication validation and expiration handling.
- Chat history clearing when authentication is reset.

### Authentication Workflow

1. The user submits credentials through the Streamlit frontend.
2. FastAPI validates the credentials.
3. The authentication module generates a signed JWT.
4. The JWT is returned through an HTTP-only cookie.
5. Streamlit stores the cookie using requests.Session().
6. Subsequent API requests include the authentication cookie.
7. FastAPI verifies the JWT signature, claims, expiration
   and revocation status.
8. Valid requests are allowed to access protected endpoints.
9. Invalid, expired or revoked tokens receive HTTP 401.

### JWT Claims

| Claim | Description |
|-------|-------------|
| sub | Unique user identifier |
| username | Authenticated username |
| iat | Token issuance timestamp |
| exp | Token expiration timestamp |
| iss | Token issuer |
| aud | Intended token audience |
| jti | Unique token identifier |
| token_type | Identifies the token as an access token |

### Authentication Endpoints

| Method | Endpoint | Authentication | Description |
|--------|----------|----------------|-------------|
| POST | /login | Public | Validate credentials and issue JWT |
| GET | /me | Required | Return authenticated user identity |
| POST | /logout | Optional | Revoke token and remove cookie |
| POST | /chat | Required | Execute chatbot workflow |
| POST | /chat/stream | Required | Stream chatbot responses |
| GET | /health | Public | Backend health check |
| GET | / | Public | API information |

### Environment Configuration

Add the following variables to the existing .env file:

```env
JWT_SECRET_KEY=your_generated_secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
JWT_ISSUER=rag-chatbot
JWT_AUDIENCE=rag-chatbot-api
```

Generate a cryptographically secure signing secret using:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Never commit the actual signing secret or .env file
to version control.

### Cookie Configuration

| Property | Value |
|----------|-------|
| Name | access_token |
| HttpOnly | True |
| Secure | False (local development only) |
| SameSite | Lax |
| Path | / |
| Max Age | Configured JWT lifetime in seconds |

### Token Revocation

The application maintains an in-memory denylist containing
revoked JWT identifiers and their expiration timestamps.

During logout, the backend verifies the access token,
adds its unique identifier to the denylist and removes
the authentication cookie.

Subsequent attempts to reuse a revoked token are rejected.

Expired denylist entries are removed during cleanup.

### Frontend Authentication

The Streamlit frontend maintains an independent HTTP
session for each Streamlit user session.

Authentication is validated through the /me endpoint
on authenticated script reruns.

If the backend returns HTTP 401, the frontend clears
the authentication state, HTTP session and chat history,
then displays the login page.

### Authentication Testing

Run the standalone JWT security tests:

```bash
python -m tests.test_jwt
```

Run authentication module tests:

```bash
python -m tests.test_jwt_auth
```

Run token revocation tests:

```bash
python -m tests.test_jwt_revocation
```

With FastAPI running, execute the API integration tests:

```bash
python -m tests.test_jwt_api
```

Test coverage includes:

- Valid JWT generation and verification.
- Expired token rejection.
- Incorrect signing key rejection.
- Tampered payload rejection.
- Incorrect issuer and audience rejection.
- Missing expiration claim rejection.
- Independent user identities and token identifiers.
- Multiple login sessions.
- Token revocation and denylist cleanup.
- Revoked token replay rejection.
- Independent authentication for multiple users.

### Current Limitations

- User credentials are hardcoded for development.
- Password hashing is not implemented.
- Token revocation records are stored in memory.
- Revocation records are lost when the backend restarts.
- Revocation state is not shared across backend workers.
- Refresh tokens are not implemented.
- HTTPS-only cookies are disabled for local development.
- Login rate limiting is not implemented.
- Frontend expiration detection occurs on user interaction.
- Authentication does not provide document-level authorization.

For production deployment, persistent shared revocation
storage, secure credential management, HTTPS, CSRF
protection as applicable, rate limiting and authorization
controls should be implemented.



## Docker Deployment

The application supports containerized deployment using
Docker and Docker Compose.

### Docker Architecture

- Backend container: FastAPI, LlamaIndex, Groq,
  Hugging Face embeddings, ChromaDB and JWT authentication.
- Frontend container: Streamlit.
- Internal bridge network for service communication.
- Persistent volumes for vector storage and model caching.
- Read-only document bind mount.
- Runtime environment configuration.

### Build and Run

Configure the .env file using .env.example.

    docker compose build
    docker compose up -d

### Access

- Frontend: http://localhost:8501
- Backend: http://localhost:8000
- Swagger: http://localhost:8000/docs

### Prebuilt Image Deployment

The application can also be distributed as a Docker
image archive.

    docker save -o rag-chatbot-images.tar rag-chatbot-backend:1.0 rag-chatbot-frontend:1.0

Load the images on the receiving machine:

    docker load -i rag-chatbot-images.tar

Use compose.deploy.yaml as the deployment configuration,
alongside the required environment file and data directory.

Refer to DEPLOYMENT.md for complete deployment instructions.

### Benefits

- Environment-independent execution
- Simplified application deployment
- Isolated application dependencies
- Persistent vector database storage
- Reusable embedding model cache
- Independent frontend and backend containers



## Version 1.2 — Document Upload and Background Processing

### New Features

- Authenticated PDF and TXT document uploads.
- Maximum supported upload size of 10 MB.
- Persistent SQLite-based upload queue.
- Asynchronous background document processing.
- SHA-256 document integrity verification.
- Idempotency-based duplicate request prevention.
- Incremental document indexing in ChromaDB.
- Automatic document metadata registration.
- Uploader-specific document authorization.
- Interrupted job recovery and completion reconciliation.
- Streamlit upload interface with automatic status polling.

### Upload Processing Architecture

Client
  -> FastAPI Upload Endpoint
  -> File Validation and Persistent Storage
  -> SQLite Upload Queue
  -> Background Worker
  -> Document Ingestion
  -> Chunking
  -> Embedding Generation
  -> ChromaDB Indexing
  -> Metadata and Permission Registration
  -> Job Completion

### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /upload | Submit an authenticated document upload |
| GET | /upload/{job_id} | Retrieve upload processing status |
| GET | /health | Check backend and worker health |

### Job Lifecycle

- PENDING: Document is waiting in the queue.
- PROCESSING: Worker is processing the document.
- COMPLETED: Document has been indexed and registered.
- FAILED: Document processing has failed.

### Timeout and Idempotency Handling

Each logical upload request uses a unique idempotency key.

If an HTTP request times out after the job has been persisted,
retrying with the same key and file returns the existing job
instead of creating another processing task.

The worker processes persisted jobs independently of the
original HTTP request.

Reusing an idempotency key with different file content or
a different filename results in HTTP 409 Conflict.

### Crash Recovery

Interrupted jobs are reconciled during backend startup.

Previously indexed and registered documents are marked completed
when their registration, chunk count and permissions are verified.

Unfinished jobs are recovered according to the configured
maximum processing attempt limit of three.

### Manual Timeout Testing

The manual HTTP timeout test requires a temporary response delay
after successful job persistence.

This instrumentation must only be enabled in a controlled
test environment and must not remain in the release API.

### Current Limitations

- Designed for a single backend worker process.
- Frontend upload history and idempotency keys are session-scoped.
- Scanned PDFs requiring OCR are not supported.
- No hard execution timeout for stuck processing threads.
- Recovery tests simulate interrupted job states.
- Exactly-once execution across all failure scenarios is not guaranteed.
- Distributed worker execution is outside the current project scope.
