from functools import lru_cache

from llama_index.embeddings.huggingface import (
    HuggingFaceEmbedding
)


@lru_cache(maxsize=1)
def get_embedding_model():

    return HuggingFaceEmbedding(
        model_name="BAAI/bge-small-en-v1.5",
        device="cpu",
        normalize=True,
        embed_batch_size=32
    )