# Local RAG Chatbot Using LlamaIndex, Ollama & Qwen3

**Status:** In development — core RAG and filtered retrieval verified  
**Last updated:** 8 December 2026

## 1. Project Overview

A locally running document-based question-answering chatbot implementing Retrieval Augmented Generation (RAG). It retrieves relevant information from a custom knowledge base and supplies that context to a local language model. The objective is to understand the complete RAG architecture through incremental implementation and testing, without paid inference APIs.

The current application is terminal-based. PDF ingestion validation, document uploads, conversational memory and a Streamlit interface remain future milestones.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.12.10 |
| RAG framework | LlamaIndex |
| Local inference runtime | Ollama |
| Generative model | `qwen3:8b` (5.2 GB) |
| Embedding model | `nomic-embed-text:latest` (274 MB), via Ollama |
| Embedding dimensions | 768 (verified) |
| Vector index | LlamaIndex VectorStoreIndex |
| Persistent vector database | ChromaDB |
| Document reader | SimpleDirectoryReader |
| Chunking | SentenceSplitter |
| PDF processing | PyPDF (installed; PDF ingestion not yet verified) |
| Interface | Terminal; Streamlit planned |
| Virtual environment | `ml_env312` |

HuggingFace BGE embeddings and SimpleVectorStore were originally considered but are not part of the current implementation. Ollama handles both embedding generation and language model inference. ChromaDB persists vectors, text and metadata between application restarts.

## 3. System Architecture

### Document indexing (verified)

```text
Documents in data/
    -> SimpleDirectoryReader
    -> SentenceSplitter (512 tokens, 50-token overlap)
    -> Nomic embeddings via Ollama (768 dimensions)
    -> VectorStoreIndex / ChromaVectorStore
    -> Persistent ChromaDB collection: rag_documents
```

### Query pipeline

```text
User question
    -> Nomic query embedding
    -> ChromaDB similarity search (Top-K = 3)
    -> SimilarityPostprocessor (cutoff = 0.45)
    -> Any nodes remaining?
       |-- No: insufficient-information response, no LLM call
       |-- Yes: context + custom QA prompt
                -> LlamaIndex response synthesizer
                -> Qwen3 8B via Ollama
                -> Answer and retrieved sources
```

The original end-to-end query engine and independent similarity filtering have been verified separately. The combined custom query engine, abstention branch and grounding prompt are the latest proposed implementation and still require runtime verification.

## 4. Development Environment

- OS: Windows 11 Pro
- IDE: VS Code
- Python: 3.12.10
- Project location: `C:\Users\TaranjotSingh\Desktop\Python\ml_env\rag_chatbot`
- Active virtual environment: `ml_env312`, inside the project directory

Activate from the project root using PowerShell:

```powershell
.\ml_env312\Scripts\Activate.ps1
python --version
python -c "import sys; print(sys.executable)"
```

Select `ml_env312\Scripts\python.exe` as the VS Code Python interpreter. Do not install dependencies globally.

### Project structure

```text
rag_chatbot/
├── data/
│   ├── sample.txt
│   ├── machine_learning.txt
│   ├── vector_database.txt
│   └── cloud_computing.txt
├── chroma_db/                 # Generated persistent storage
├── ml_env312/                 # Virtual environment
├── ingestion.py
├── embeddings.py
├── vector_store.py
├── indexing.py
├── retriever.py
├── postprocessor.py
├── prompts.py                 # Latest proposed module; verify
├── query_engine.py            # Latest proposed module; verify
├── main.py
├── test_embeddings.py
├── test_vector_store.py
├── test_ollama.py
├── check_ollama.py
└── README.md
```

`requirements.txt` and `.gitignore` should be maintained; their saved contents have not been verified.

### Module responsibilities

| Module | Responsibility |
|---|---|
| `ingestion.py` | Load documents and split them into nodes |
| `embeddings.py` | Configure OllamaEmbedding |
| `vector_store.py` | Persistent ChromaDB client, collection, adapter and reset |
| `indexing.py` | Build, load and explicitly rebuild vector indexes |
| `retriever.py` | Independent Top-K retrieval and similarity filtering |
| `postprocessor.py` | Configure SimilarityPostprocessor |
| `prompts.py` | Proposed context-only QA prompt |
| `query_engine.py` | Proposed retrieval, abstention and response synthesis orchestration |
| `main.py` | LLM initialization, index initialization and terminal interaction |
| `test_embeddings.py` | Inspect generated embeddings |
| `test_vector_store.py` | Inspect stored text, vectors and metadata |
| `check_ollama.py`, `test_ollama.py` | Local Ollama connectivity and generation checks |

## 5. Dependencies

Previously verified installed versions:

| Package | Version |
|---|---|
| llama-index-core | 0.14.26 |
| llama-index-llms-ollama | 0.12.0 |
| llama-index-embeddings-ollama | 0.11.0 |
| llama-index-vector-stores-chroma | 0.7.0 |
| chromadb | 1.5.9 |
| llama-index-readers-file | 0.8.0 |
| pypdf | 6.21.4 |

For a fresh compatible environment only:

```powershell
python -m pip install llama-index-core==0.14.26 llama-index-llms-ollama==0.12.0 llama-index-embeddings-ollama==0.11.0 llama-index-vector-stores-chroma==0.7.0 chromadb==1.5.9 llama-index-readers-file==0.8.0 pypdf==6.21.4
```

Capture the actual environment before sharing or deploying:

```powershell
python -m pip freeze > requirements.txt
```

HuggingFace, Sentence Transformers and PyTorch are not required by the current Ollama embedding pipeline. Streamlit is planned, not a current runtime requirement.

## 6. Ollama Configuration

Ollama runs as a separate Windows application, not inside the Python virtual environment. Its local API is `http://localhost:11434`.

Models:

```text
qwen3:8b
nomic-embed-text:latest
```

If `ollama` is not recognized inside VS Code PowerShell, use the full executable path:

```powershell
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" list
```

For a fresh machine, download the models with `ollama pull qwen3:8b` and `ollama pull nomic-embed-text:latest` (or use the full executable path).

Current LLM configuration: model `qwen3:8b`, request timeout 180 seconds, LlamaIndex context window 8192. The actual runtime context allocation should be checked separately if tuning context limits.

## 7. Completed Milestones and Execution

- Python/Ollama connectivity and local generation verified, including earlier streaming test.
- TXT ingestion, node creation and 768-dimensional embeddings verified.
- ChromaDB persistence and index reconstruction verified.
- End-to-end document-based response generation and source display verified.
- Multi-document semantic ranking verified.
- Independent retrieval with similarity filtering verified.

### Run the application

```powershell
python -u main.py
```

The application loads an existing nonempty collection or builds an index if empty. Type `exit` to quit. It does not automatically detect new or changed files.

### Explicitly rebuild the index

```powershell
python -u indexing.py
```

**Warning:** The current script entry point performs a full rebuild, deleting the existing collection and regenerating embeddings. Original documents are not deleted. Run only when intentionally rebuilding. This operation is not atomic; a failure after deletion may leave an incomplete index.

### Inspect stored vectors and test retrieval independently

```powershell
python test_vector_store.py
python -u retriever.py
```

The independent retriever does not call Qwen3. It embeds the query, retrieves up to three nodes and filters low-scoring nodes.

## 8. Current Development Status and Verified Results

### Configuration

| Setting | Value |
|---|---|
| Chunk size | 512 tokens |
| Chunk overlap | 50 tokens |
| Embedding dimensions | 768 |
| Collection | rag_documents |
| Storage directory | chroma_db/ |
| Top-K | 3 |
| Similarity cutoff | 0.45 (experimental) |

ChromaDB collection creation does not explicitly configure a distance metric. Do not interpret returned LlamaIndex scores as cosine similarity, confidence or percentage accuracy without verifying the metric and score conversion.

### Initial indexing and generation test

- Documents loaded: 1
- Nodes generated and stored: 1
- Embedding generation progress: approximately 2.95 seconds for one node
- Embedding API: HTTP 200 OK
- Stored vector dimensions: 768
- Query: What are the two major stages of RAG?
- Source: `sample.txt`
- Retrieval score: 0.4876031729577546
- Answer correctly identified retrieval and generation and explained both stages.

This proves the initial pipeline works, not that retrieval quality is established across a large corpus.

### Multi-document retrieval before filtering

Query: `what is machine learning`

| Rank | Source | Score | Directly relevant |
|---|---|---:|---|
| 1 | machine_learning.txt | 0.691854 | Yes |
| 2 | sample.txt | 0.424302 | No |
| 3 | cloud_computing.txt | 0.382971 | No |

For this query, assuming one relevant node: Precision@3 = 1/3, Recall@3 = 1, reciprocal rank = 1. These are single-query results, not overall benchmark metrics.

### Similarity filtering results

| Query | Before | After | Retained source | Score |
|---|---:|---:|---|---:|
| What is machine learning? | 3 | 1 | machine_learning.txt | 0.699518 |
| Who won the 2011 Cricket World Cup? | 3 | 0 | None | — |
| What are the three cloud service models? | 3 | 1 | cloud_computing.txt | 0.612871 |

Seven of nine retrieved candidate occurrences were removed (77.8% reduction in node count across these three queries). This is not a measured token or latency reduction. The cutoff is provisional; relevant nodes can also be filtered out.

### Latest implementation awaiting verification

The latest code introduces `prompts.py`, `query_engine.py` and an updated `main.py` using `RAGQueryEngine`. The intended behavior is:

1. Retrieve and filter nodes.
2. Return an insufficient-information message without calling the LLM if no nodes remain.
3. Otherwise use a custom `PromptTemplate` and `get_response_synthesizer` in compact mode to generate an answer from the retained context.
4. Display the answer and retrieved source nodes.

The code has been provided but its saved state and runtime behavior have not yet been confirmed. Compact mode may use additional refinement calls for larger contexts; a custom refinement prompt is not yet configured.

## 9. Next Development Steps

### Immediate milestone: verify grounded generation

Save the latest proposed modules and run `python -u main.py`. No rebuild is required for this test.

| Test question | Expected behavior |
|---|---|
| What is machine learning? | Answer from machine_learning.txt |
| What are the three cloud service models? | Answer from cloud_computing.txt |
| Who won the 2011 Cricket World Cup? | Abstain without a generation call |
| When was machine learning invented? | Abstain if retrieved context lacks the date |

Check that the final test actually retains a relevant node before treating it as a grounding-prompt test. If it retains none, it tests the retrieval gate instead.

### Remaining roadmap

1. Validate PDF ingestion, multiple chunks per document and metadata handling.
2. Implement incremental indexing using stable document identifiers and SHA-256 content hashes; handle updates, deletions and duplicate prevention.
3. Improve rebuild reliability and error handling.
4. Add conversational memory and follow-up question handling.
5. Develop Streamlit UI with document uploads, chat history and source display.
6. Build an evaluation dataset; measure retrieval precision/recall, MRR, answer faithfulness, abstention behavior and latency.
7. Explore hybrid search, reranking, chunking optimization and calibrated retrieval thresholds.

## 10. Important Learning Concepts

| Concept | Meaning |
|---|---|
| RAG | Retrieve external context before generating an answer |
| Embedding | Numerical representation of text |
| Node | A chunk of document content with metadata and identity |
| Chunk overlap | Shared text between neighboring chunks to preserve context |
| Vector database | Persistent storage and similarity search over vectors |
| VectorStoreIndex | LlamaIndex abstraction connecting nodes, embeddings and storage |
| Retriever | Finds candidate nodes without generating an answer |
| Top-K | Maximum number of candidate nodes returned |
| Postprocessor | Filters or transforms retrieved nodes |
| Response synthesizer | Generates an answer using retrieved context |
| Grounding | Restricting answers to evidence in supplied documents |
| Abstention | Declining to answer when evidence is insufficient |
| Chat engine | Conversational interaction with history and follow-up context |

## 11. Project Rules, Limitations and Troubleshooting

### Known limitations

- Small TXT test corpus; PDF and multi-chunk processing not yet validated.
- No incremental indexing or automatic file-change detection.
- Full rebuild deletes the existing collection before embedding completes.
- Experimental similarity cutoff can reject relevant content or retain irrelevant content.
- Prompt instructions cannot guarantee hallucination-free output or immunity to prompt injection.
- Source display identifies retrieved files, not verified claim-level citations.
- No conversational memory, frontend, comprehensive evaluation or production deployment yet.

### Resolved issues

- ChromaDB native Rust binding DLL import failure: subsequent imports and PersistentClient initialization succeeded. Exact remediation was not recorded.
- Outdated HuggingFace import in `main.py`: resolved by replacing the old file with the Ollama-based modular implementation.
- VS Code unresolved imports: select the active `ml_env312` interpreter; verify imports at runtime before reinstalling.
- Ollama CLI PATH issue: use the full executable path when necessary.

### Development rules

Keep processing local, avoid paid inference APIs, use the existing environment, and verify each milestone before marking it complete. Explain important code components rather than copying blindly. Do not claim planned features or unmeasured performance as completed results.

Recommended `.gitignore` entries:

```gitignore
ml_env312/
.venv/
venv/
.env
__pycache__/
*.pyc
chroma_db/
storage/
.vscode/
.pytest_cache/
```

Review documents for confidential information before committing or sharing. Local inference does not by itself establish complete offline operation or privacy guarantees; initial package and model downloads require network access.

## 12. Instructions for Resuming in a New Chat

Provide this README and the latest terminal output, then use the following prompt:

> I am developing a Local RAG Chatbot using Python 3.12, LlamaIndex, Ollama, Qwen3 8B, Nomic embeddings and ChromaDB. Read this README before suggesting changes. Continue from the latest verified milestone. Do not restart the project or reinstall verified dependencies. Respect the existing Windows PowerShell environment and modular folder structure. Explain each important technical concept and work incrementally. Distinguish verified features from proposed code. Our immediate task is to verify the custom query engine, similarity filtering integration, insufficient-context handling and grounded generation before implementing incremental indexing.

## 13. Final Project Goal

A local document-based chatbot that supports PDF/TXT uploads, persistent indexes, grounded answers with sources, follow-up questions, conversation history and a Streamlit interface, with measurable retrieval and generation quality.

**Current achievement:** Working local RAG pipeline, persistent ChromaDB storage and independently verified similarity filtering.

**Next milestone:** Runtime verification of the custom grounded query engine.
