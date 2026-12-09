from llama_index.core import get_response_synthesizer

from retriever import (
    create_retriever,
    retrieve_documents
)

from prompts import get_qa_prompt


class RAGQueryEngine:

    def __init__(self, index, llm):

        self.retriever = create_retriever(
            index,
            top_k=3
        )

        self.synthesizer = get_response_synthesizer(
            llm=llm,
            text_qa_template=get_qa_prompt(),
            response_mode="compact"
        )

    def query(self, question):

        # Step 1: Retrieve and filter nodes
        nodes = retrieve_documents(
            self.retriever,
            question
        )

        # Step 2: Check context availability
        if not nodes:

            return (
                "I do not have sufficient information "
                "in the provided documents to answer "
                "this question.",
                []
            )

        # Step 3: Generate response
        response = self.synthesizer.synthesize(
            query=question,
            nodes=nodes
        )

        return str(response), nodes