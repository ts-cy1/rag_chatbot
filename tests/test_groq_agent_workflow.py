import os
import time
import asyncio

from dotenv import load_dotenv
from llama_index.llms.groq import Groq

from llama_index.core.agent.workflow import (
    FunctionAgent,
    AgentWorkflow,
    AgentInput,
    ToolCall,
    ToolCallResult
)

from llama_index.core.tools import FunctionTool

load_dotenv()

llm = Groq(
    model=os.getenv("GROQ_MODEL"),
    api_key=os.getenv("GROQ_API_KEY"),
    temperature=0.1
)


def multiply(a: int, b: int) -> int:
    """Multiply two integers."""

    print(f"[FUNCTION EXECUTED] multiply({a}, {b})")

    return a * b


multiply_tool = FunctionTool.from_defaults(
    fn=multiply
)

router = FunctionAgent(
    name="Router",
    description="Coordinates requests and delegates calculations.",
    system_prompt=(
        "You are the manager agent. "
        "Delegate multiplication requests to Calculator. "
        "Do not perform calculations yourself. "
        "After Calculator returns the result, "
        "provide the final answer to the user."
    ),
    tools=[],
    llm=llm,
    can_handoff_to=["Calculator"]
)

calculator = FunctionAgent(
    name="Calculator",
    description="Performs multiplication using a tool.",
    system_prompt=(
        "Always use the multiply tool to perform calculations. "
        "After obtaining the result, "
        "handoff to Router with the result. "
        "Do not provide the final response yourself."
    ),
    tools=[multiply_tool],
    llm=llm,
    can_handoff_to=["Router"]
)

workflow = AgentWorkflow(
    agents=[router, calculator],
    root_agent="Router",
    timeout=60
)

async def main():

    start_time = time.perf_counter()

    handler = workflow.run(
        user_msg="Multiply 127 by 83."
    )

    async for event in handler.stream_events():

        elapsed = time.perf_counter() - start_time

        if isinstance(event, AgentInput):

            print(
                f"[{elapsed:.2f}s] "
                f"[ACTIVE AGENT] {event.current_agent_name}"
            )

        elif isinstance(event, ToolCall):

            print(f"[TOOL CALL] {event.tool_name}")
            print(f"[ARGUMENTS] {event.tool_kwargs}")

        elif isinstance(event, ToolCallResult):

            print(f"[TOOL RESULT] {event.tool_output}")

    response = await handler

    print(f"\nFinal response: {response}")

    print(
        f"Execution time: "
        f"{time.perf_counter() - start_time:.2f}s"
    )


if __name__ == "__main__":
    asyncio.run(main())