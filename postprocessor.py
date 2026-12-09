from llama_index.core.postprocessor import (
    SimilarityPostprocessor
)


def get_similarity_postprocessor(cutoff=0.45):

    return SimilarityPostprocessor(
        similarity_cutoff=cutoff
    )