# Local Agentic RAG Chatbot

A locally hosted Retrieval-Augmented Generation (RAG) chatbot built using Python, LlamaIndex, Ollama, Qwen3 and ChromaDB.

The project is currently transitioning from a traditional RAG architecture to a multi-agent architecture using LlamaIndex AgentWorkflow, where specialized agents collaborate to perform document discovery, content retrieval and grounded response generation.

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
| Asyncio | Asynchronous agent execution |
| Git and GitHub | Version control |
| VS Code | Development environment |

## 3. Current Development Status

The traditional RAG pipeline is operational. Development of the multi-agent architecture is currently in progress.

### Completed

- [x] Local Ollama configuration
- [x] Qwen3 model integration
- [x] Local embedding model integration
- [x] TXT document ingestion
- [x] PDF document ingestion
- [x] Document chunking
- [x] Vector embedding generation
- [x] Persistent ChromaDB storage
- [x] Vector index creation and loading
- [x] Semantic document retrieval
- [x] Similarity-based context filtering
- [x] Grounded response generation
- [x] Insufficient-context handling
- [x] Source document identification
- [x] Standalone FunctionAgent testing
- [x] FunctionTool execution
- [x] Router-to-Finder agent handoff
- [x] Finder-to-Router agent handoff
- [x] AgentWorkflow event monitoring
- [x] GitHub repository and feature branch configuration

### In Progress

- [ ] Document metadata catalog
- [ ] Metadata enrichment during ingestion
- [ ] Metadata search tools
- [ ] Production Finder Agent
- [ ] Reader Agent
- [ ] Router Agent
- [ ] Three-agent AgentWorkflow integration
- [ ] Metadata-filtered vector retrieval
- [ ] Shared workflow state management
- [ ] End-to-end multi-agent testing

### Future Enhancements

- [ ] Conversational memory
- [ ] Incremental document indexing
- [ ] Document upload interface
- [ ] Streamlit-based frontend
- [ ] Retrieval and response evaluation
- [ ] Agent execution reliability improvements
- [ ] Performance benchmarking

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

## 5. Proposed Multi-Agent Architecture

The project is being extended using LlamaIndex AgentWorkflow.

The target architecture consists of three specialized agents:

1. Router Agent
2. Finder Agent
3. Reader Agent

The Router acts as the root agent and logical workflow manager.

```mermaid
flowchart TD
    U[User Query] --> R[Router Agent]
    R -->|Metadata Search| F[Finder Agent]
    F --> M[Metadata Search Tool]
    M --> F
    F -->|Document Identifiers| R
    R -->|Content Retrieval| D[Reader Agent]
    D --> V[ChromaDB Retrieval Tool]
    V --> D
    D -->|Retrieved Evidence| R
    R --> A[Final Response]
```

This diagram represents the target architecture. Only the Router-Finder prototype has been successfully tested so far.

### 5.1 Router Agent

The Router Agent is responsible for:

- Understanding user requests.
- Identifying the required operation.
- Delegating metadata-related requests to the Finder.
- Delegating content-related requests to the Reader.
- Coordinating agent handoffs.
- Generating the final response using agent findings.

The Router is implemented as the root agent within AgentWorkflow in the current prototype.

### 5.2 Finder Agent

The Finder Agent is designed to identify relevant documents using structured metadata.

Supported search criteria planned for implementation:

- Document name
- Document owner
- Document date
- Combined metadata filters

The Finder will return matching document identifiers and associated metadata.

The current prototype uses a hardcoded Python dictionary to validate function calling and agent communication.

### 5.3 Reader Agent

The Reader Agent will be responsible for:

- Retrieving document content.
- Performing semantic searches.
- Restricting retrieval to documents identified by the Finder when applicable.
- Filtering irrelevant document chunks.
- Returning relevant evidence and source information.

The Reader will reuse the existing RAG retrieval pipeline.

The Reader Agent has not yet been integrated into AgentWorkflow.

## 6. LlamaIndex AgentWorkflow

AgentWorkflow provides the orchestration mechanism through which specialized agents communicate and transfer control.

The current prototype uses:

- AgentWorkflow
- FunctionAgent
- FunctionTool
- root_agent
- can_handoff_to
- Workflow event streaming

All agents share the same locally hosted Qwen3 model.

Separate LLM instances are not required for each agent.

### Manager-Worker Pattern

The Router acts as the manager, while the Finder and Reader act as specialized workers.

The root agent defines the starting point of the workflow.

The can_handoff_to parameter defines permitted handoff destinations.

Agent handoffs are LLM-driven and are not guaranteed solely by defining permitted destinations. System prompts guide agent behaviour, while additional programmatic constraints may be required for strict workflow enforcement.

## 7. Document Ingestion

Documents are loaded from the data directory using LlamaIndex SimpleDirectoryReader.

Currently supported formats:

- PDF
- TXT

The ingestion pipeline supports recursive document discovery.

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

## 12. Response Generation

Qwen3 is used to generate responses based on retrieved document content.

Current model configuration:

| Parameter | Value |
|---|---|
| Model | qwen3:8b |
| Provider | Ollama |
| Base URL | http://localhost:11434 |
| Context window | 8192 |
| Request timeout | 180 seconds |

The response generation prompt instructs the model to:

- Use only retrieved context.
- Avoid inventing information.
- Avoid relying on external knowledge.
- Return an insufficient-information response when evidence is unavailable.
- Treat retrieved content as reference data rather than executable instructions.

These instructions reduce hallucination risk but do not guarantee hallucination-free responses.

## 13. Document Metadata Management

A JSON-based metadata catalog is being introduced to support structured document discovery.

Planned catalog location:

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

The document identifier will connect metadata search results to the corresponding document chunks stored in ChromaDB.

All chunks belonging to the same source document will share the same document identifier while retaining independent node identifiers.

Metadata enrichment and filtered vector retrieval are currently pending implementation.

## 14. Project Structure

```text
rag_chatbot/
│
├── agents/
│   ├── __init__.py
│   ├── router_agent.py
│   ├── finder_agent.py
│   └── reader_agent.py
│
├── tools/
│   ├── __init__.py
│   ├── metadata_tools.py
│   └── retrieval_tools.py
│
├── tests/
│   ├── test_function_agent.py
│   └── test_agent_workflow.py
│
├── data/
│   ├── cloud_computing.txt
│   ├── machine_learning.txt
│   ├── sample.txt
│   ├── slides-style.pdf
│   ├── vector_database.txt
│   └── metadata.json
│
├── ingestion.py
├── embeddings.py
├── indexing.py
├── vector_store.py
├── retriever.py
├── postprocessor.py
├── prompts.py
├── query_engine.py
├── main.py
│
├── check_ollama.py
├── test_ollama.py
├── test_embeddings.py
├── test_vector_store.py
├── test_function_agent.py
│
├── requirements.txt
├── README.md
├── .gitignore
└── .env
```

The agents and tools directories represent the developing multi-agent architecture. Their presence does not indicate that all modules are fully implemented.

The metadata catalog is being introduced, and the duplicate root-level FunctionAgent test will be consolidated later.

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
| main.py | Existing chatbot entry point |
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

Place authorized PDF and TXT documents inside the data directory.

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
| Reader Agent integration | Pending |
| Three-agent workflow | Pending |

An earlier workflow test demonstrated that the Finder could terminate the workflow directly without returning control to the Router.

The Finder system prompt was strengthened to explicitly require a handoff back to the Router. A subsequent execution trace confirmed the intended handoff sequence.

This validates the prototype for the tested query but does not establish deterministic handoff reliability across all queries.

## 19. Workflow Event Monitoring

The AgentWorkflow prototype uses event streaming to monitor agent execution.

| Event | Purpose |
|---|---|
| AgentInput | Identifies the currently active agent |
| AgentOutput | Displays generated agent output |
| ToolCall | Identifies tool invocation and arguments |
| ToolCallResult | Displays tool execution results |

Event monitoring helps identify:

- Incorrect agent routing
- Missing handoffs
- Repeated tool calls
- Premature workflow termination
- Potential handoff loops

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

- The complete three-agent architecture is not yet operational.
- The current Finder prototype uses synthetic metadata.
- Agent handoffs depend on LLM decisions and prompt compliance.
- Strict programmatic workflow enforcement is not yet implemented.
- Metadata-filtered retrieval is not yet implemented.
- The current retrieval threshold is manually configured.
- Retrieval quality has not been formally benchmarked.
- Response accuracy has not been evaluated using a standardized dataset.
- New documents require manual index rebuilding.
- Index rebuilding is not atomic.
- Persistent conversational memory is not implemented.
- Scanned PDFs may require additional OCR support.
- Local inference latency depends on available hardware.
- No graphical user interface is currently implemented.

## 23. Development Roadmap

### Phase 1: Traditional RAG

Status: Completed

- Document ingestion
- Chunking
- Embedding generation
- Vector storage
- Semantic retrieval
- Response synthesis

### Phase 2: AgentWorkflow Prototype

Status: Completed for the tested scenario

- FunctionAgent
- FunctionTool
- Router-Finder communication
- Bidirectional handoffs
- Event monitoring

### Phase 3: Metadata Management

Status: In Progress

- JSON metadata catalog
- Document identifiers
- Metadata enrichment
- Structured metadata search

### Phase 4: Multi-Agent Integration

Status: Pending

- Finder Agent
- Reader Agent
- Router Agent
- Shared workflow state
- Metadata-filtered retrieval
- Three-agent orchestration

### Phase 5: Evaluation and Optimization

Status: Pending

- Routing accuracy
- Retrieval accuracy
- Handoff reliability
- Response groundedness
- Latency measurement
- Error handling
- Performance optimization

## 24. Project Status

Active development.

The traditional RAG chatbot is operational, and the foundational LlamaIndex AgentWorkflow prototype has been validated.

Current development is focused on metadata management and integration of the complete Router-Finder-Reader architecture.