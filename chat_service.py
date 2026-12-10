import time

from llama_index.core.workflow import Context

from llama_index.core.agent.workflow import (
    AgentInput,
    AgentStream,
    ToolCall,
    ToolCallResult
)

from workflow import create_workflow


class ChatService:

    def __init__(self):

        self.workflow = create_workflow()

    # ==========================================
    # NORMAL CHAT
    # ==========================================

    async def chat(self, question: str):

        start_time = time.perf_counter()

        ctx = Context(self.workflow)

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

    # ==========================================
    # STREAMING CHAT
    # ==========================================

    async def stream_chat(self, question: str):

        start_time = time.perf_counter()

        ctx = Context(self.workflow)

        print("[STREAMING WORKFLOW STARTED]", flush=True)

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

        state = await ctx.store.get("state")

        execution_time = time.perf_counter() - start_time

        yield {
            "type": "done",
            "answer": str(response),
            "execution_time": round(execution_time, 2),
            "finder_executed": state["finder_executed"],
            "reader_executed": state["reader_executed"],
            "discovery_method": state["discovery_method"],
            "document_ids": state["document_ids"],
            "retrieved_chunks": len(state["retrieved_content"])
        }