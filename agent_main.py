import asyncio
import time

from llama_index.core.agent.workflow import (
    AgentInput,
    ToolCall,
    ToolCallResult
)

from llama_index.core.workflow import Context
from workflow import create_workflow


async def main():

    print("Initializing multi-agent chatbot...")

    workflow = create_workflow()

    print("\n===== MULTI-AGENT RAG CHATBOT =====")
    print("Type 'exit' to quit.")

    while True:

        question = input("\nYou: ").strip()

        if question.lower() == "exit":
            print("Goodbye!")
            break

        if not question:
            continue

        start_time = time.perf_counter()
        last_event_time = start_time

        try:

            ctx = Context(workflow)

            handler = workflow.run(
                user_msg=question,
                ctx=ctx
            )

            async for event in handler.stream_events():

                if isinstance(
                    event,
                    (AgentInput, ToolCall, ToolCallResult)
                ):

                    current_time = time.perf_counter()

                    elapsed = current_time - start_time

                    event_duration = (
                        current_time - last_event_time
                    )

                    last_event_time = current_time

                    timestamp = (
                        f"[{elapsed:.2f}s] "
                        f"[+{event_duration:.2f}s]"
                    )

                    if isinstance(event, AgentInput):

                        print(
                            f"\n{timestamp} "
                            f"[ACTIVE AGENT] "
                            f"{event.current_agent_name}"
                        )

                    elif isinstance(event, ToolCall):

                        print(
                            f"{timestamp} "
                            f"[TOOL CALL] {event.tool_name}"
                        )

                        print(
                            "[ARGUMENTS]",
                            event.tool_kwargs
                        )

                    elif isinstance(event, ToolCallResult):

                        print(
                            f"{timestamp} "
                            f"[TOOL COMPLETED] "
                            f"{event.tool_name}"
                        )

            response = await handler

            total_time = time.perf_counter() - start_time

            print("\n===== AI RESPONSE =====")
            print(response)

            state = await ctx.store.get("state")

            print("\n===== WORKFLOW SUMMARY =====")

            print(
                "Finder executed:",
                state["finder_executed"]
            )

            print(
                "Discovery method:",
                state["discovery_method"]
            )

            print(
                "Selected documents:",
                state["document_ids"]
            )

            print(
                "Reader executed:",
                state["reader_executed"]
            )

            print(
                "Retrieved chunks:",
                len(state["retrieved_content"])
            )

            print(
                f"Total execution time: {total_time:.2f}s"
            )

        except Exception as error:

            total_time = time.perf_counter() - start_time

            print("\n[WORKFLOW ERROR]")
            print(error)

            print(
                f"Total execution time: {total_time:.2f}s"
            )

            print(
                f"Time since last logged event: "
                f"{time.perf_counter() - last_event_time:.2f}s"
            )


if __name__ == "__main__":
    asyncio.run(main())