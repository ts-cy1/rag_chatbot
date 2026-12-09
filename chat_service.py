import time

from llama_index.core.workflow import Context
from workflow import create_workflow


class ChatService:

    def __init__(self):

        self.workflow = create_workflow()

    async def chat(self, question: str):

        start_time = time.perf_counter()

        ctx = Context(self.workflow)

        handler = self.workflow.run(
            user_msg=question,
            ctx=ctx
        )

        response = await handler

        state = await ctx.store.get("state")

        execution_time = time.perf_counter() - start_time

        return {
            "answer": str(response),
            "execution_time": round(execution_time, 2),
            "finder_executed": state["finder_executed"],
            "reader_executed": state["reader_executed"],
            "discovery_method": state["discovery_method"],
            "document_ids": state["document_ids"],
            "retrieved_chunks": len(state["retrieved_content"])
        }