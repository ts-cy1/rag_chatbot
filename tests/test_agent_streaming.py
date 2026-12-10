import asyncio
import time

from llama_index.core.agent.workflow import (
    AgentInput,
    AgentStream,
    ToolCall,
    ToolCallResult
)

from llama_index.core.workflow import Context

from workflow import create_workflow


async def main():

    print("[INITIALIZING WORKFLOW]")

    workflow = create_workflow()

    ctx = Context(workflow)

    question = input("\nYou: ")

    start_time = time.perf_counter()

    handler = workflow.run(
        user_msg=question,
        ctx=ctx
    )

    first_chunk = True

    async for event in handler.stream_events():

        elapsed = time.perf_counter() - start_time

        if isinstance(event, AgentInput):

            print(
                f"\n\n[{elapsed:.2f}s] "
                f"[ACTIVE AGENT] {event.current_agent_name}"
            )

        elif isinstance(event, AgentStream):

            if event.delta:

                if first_chunk:

                    print(
                        f"\n[FIRST TEXT CHUNK: {elapsed:.2f}s]\n"
                    )

                    first_chunk = False

                print(
                    event.delta,
                    end="",
                    flush=True
                )

        elif isinstance(event, ToolCall):

            print(f"\n[TOOL CALL] {event.tool_name}")

        elif isinstance(event, ToolCallResult):

            print(f"\n[TOOL COMPLETED] {event.tool_name}")

    response = await handler

    print("\n\n===== FINAL RESPONSE =====")

    print(response)

    total_time = time.perf_counter() - start_time

    print(f"\n[TOTAL TIME: {total_time:.2f}s]")


if __name__ == "__main__":

    asyncio.run(main())