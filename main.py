
from llama_index.llms.ollama import Ollama

from indexing import build_index, load_index
from vector_store import get_collection
from query_engine import RAGQueryEngine


# Configure local LLM
def get_llm(thinking: bool = False):

    return Ollama(
        model="qwen3:8b",
        base_url="http://localhost:11434",
        request_timeout=180.0,
        context_window=8192,
        thinking=thinking
    )


# Initialize vector index
def initialize_index():

    collection = get_collection()

    if collection.count() == 0:

        print("Building vector index...")

        return build_index()

    print("Existing vector database found.")
    print(f"Stored nodes: {collection.count()}")

    return load_index()


# Start chatbot
def start_chatbot(query_engine):

    print("\n===== LOCAL RAG CHATBOT =====")
    print("Type 'exit' to quit.")

    while True:

        question = input("\nYou: ").strip()

        if question.lower() == "exit":
            print("Goodbye!")
            break

        if not question:
            continue

        answer, nodes = query_engine.query(question)

        print("\n===== RETRIEVED CONTEXT =====")

        if not nodes:

            print("No relevant context found.")

        else:

            for i, node in enumerate(nodes, start=1):

                print(f"\nSource {i}:")

                print(
                    "File:",
                    node.node.metadata.get(
                        "file_name", "Unknown"
                    )
                )

                print(
                    "Page:",
                    node.node.metadata.get("page_label", "N/A")
                )

                print(node.node.get_content())

                print("Similarity Score:", node.score)

        print("\n===== AI RESPONSE =====")

        print(answer)


# Application entry point
def main():

    print("Initializing Qwen3...")

    llm = get_llm()

    index = initialize_index()

    query_engine = RAGQueryEngine(
        index=index,
        llm=llm
    )

    start_chatbot(query_engine)


if __name__ == "__main__":
    main()
