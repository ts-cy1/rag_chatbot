
from pathlib import Path

from llama_index.core import SimpleDirectoryReader
from llama_index.core.node_parser import SentenceSplitter


# 1. Define the document directory
DATA_DIR = Path(__file__).parent / "data"


def load_documents():

    reader = SimpleDirectoryReader(
        input_dir=str(DATA_DIR),
        recursive=True,
        required_exts=[".pdf", ".txt"]
    )

    documents = reader.load_data()

    print(f"\nDocuments loaded: {len(documents)}")

    for document in documents:

        print(
            "File:",
            document.metadata.get("file_name")
        )

        print(
            "Page:",
            document.metadata.get("page_label", "N/A")
        )

    return documents


def split_documents(documents):
    """Split documents into smaller nodes."""

    splitter = SentenceSplitter(
        chunk_size=512,
        chunk_overlap=50
    )

    nodes = splitter.get_nodes_from_documents(documents)

    print(f"Nodes generated: {len(nodes)}")

    return nodes


def main():

    # Stage 1: Load documents
    documents = load_documents()

    if not documents:
        print("No documents found in the data directory.")
        return

    # Stage 2: Split documents into nodes
    nodes = split_documents(documents)

    # Stage 3: Display sample output
    print("\n--- SAMPLE NODE ---")

    print(nodes[0].get_content())

    print("\n--- NODE METADATA ---")

    print(nodes[0].metadata)


if __name__ == "__main__":
    main()
