from llama_index.embeddings.ollama import OllamaEmbedding


def get_embedding_model():

    embedding_model = OllamaEmbedding(
        model_name="nomic-embed-text:latest",
        base_url="http://localhost:11434"
    )

    return embedding_model
