
import time
import asyncio

from llama_index.core.workflow import Context

from llama_index.core.agent.workflow import (
    AgentInput,
    AgentStream,
    ToolCall,
    ToolCallResult
)

from workflow import create_workflow

from authorization import (
    get_authorized_document_ids,
    get_authorized_scope
)


class ChatService:

    def __init__(self):

        self.workflow = create_workflow()

    # ==========================================
    # AUTHORIZED REQUEST CONTEXT
    # ==========================================

    async def create_context(self, user_id: str):

        if not user_id:
            raise PermissionError(
                "Authenticated user required"
            )

        authorized_ids = await asyncio.to_thread(
            get_authorized_document_ids,
            user_id
        )

        ctx = Context(self.workflow)

        await ctx.store.set(
            "user_id",
            user_id
        )

        await ctx.store.set(
            "authorized_document_ids",
            authorized_ids
        )

        print(
            f"[AUTHORIZATION] User: {user_id} | "
            f"Permitted documents: {len(authorized_ids)}",
            flush=True
        )

        return ctx

    # ==========================================
    # AUTHORIZED RESPONSE METADATA
    # ==========================================

    async def get_response_metadata(self, ctx):

        state = await ctx.store.get("state")

        authorized_ids = set(
            await get_authorized_scope(ctx)
        )

        document_ids = state["document_ids"]

        if document_ids is not None:

            document_ids = [
                document_id
                for document_id in document_ids
                if document_id in authorized_ids
            ]

        retrieved_content = [
            chunk
            for chunk in state["retrieved_content"]
            if chunk.get("document_id") in authorized_ids
        ]

        return {
            "finder_executed": state["finder_executed"],
            "reader_executed": state["reader_executed"],
            "discovery_method": state["discovery_method"],
            "document_ids": document_ids,
            "retrieved_chunks": len(retrieved_content)
        }

    # ==========================================
    # NORMAL CHAT
    # ==========================================

    async def chat(self, question: str, user_id: str):

        start_time = time.perf_counter()

        ctx = await self.create_context(user_id)

        print("[WORKFLOW STARTED]", flush=True)

        handler = self.workflow.run(
            user_msg=question,
            ctx=ctx
        )

        async for event in handler.stream_events():

            elapsed = time.perf_counter() - start_time

            if isinstance(event, AgentInput):

                print(
                    f"[{elapsed:.2f}s] "
                    f"[ACTIVE AGENT] {event.current_agent_name}"
                )

            elif isinstance(event, ToolCall):

                print(
                    f"[{elapsed:.2f}s] "
                    f"[TOOL CALL] {event.tool_name}"
                )

            elif isinstance(event, ToolCallResult):

                print(
                    f"[{elapsed:.2f}s] "
                    f"[TOOL COMPLETED] {event.tool_name}"
                )

        response = await handler

        metadata = await self.get_response_metadata(ctx)

        execution_time = time.perf_counter() - start_time

        return {
            "answer": str(response),
            "execution_time": round(execution_time, 2),
            **metadata
        }

    # ==========================================
    # STREAMING CHAT
    # ==========================================

    async def stream_chat(
        self,
        question: str,
        user_id: str
    ):

        start_time = time.perf_counter()

        ctx = await self.create_context(user_id)

        print(
            "[STREAMING WORKFLOW STARTED]",
            flush=True
        )

        handler = self.workflow.run(
            user_msg=question,
            ctx=ctx
        )

        async for event in handler.stream_events():

            if isinstance(event, AgentInput):

                yield {
                    "type": "status",
                    "agent": event.current_agent_name
                }

            elif isinstance(event, AgentStream):

                if event.current_agent_name == "Router":

                    if event.delta:

                        yield {
                            "type": "delta",
                            "content": event.delta
                        }

            elif isinstance(event, ToolCall):

                yield {
                    "type": "reset"
                }

                yield {
                    "type": "status",
                    "tool": event.tool_name
                }

            elif isinstance(event, ToolCallResult):

                yield {
                    "type": "status",
                    "completed_tool": event.tool_name
                }

        response = await handler

        metadata = await self.get_response_metadata(ctx)

        execution_time = time.perf_counter() - start_time

        yield {
            "type": "done",
            "answer": str(response),
            "execution_time": round(execution_time, 2),
            **metadata
        }
