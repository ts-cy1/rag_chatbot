import os
import time
import asyncio

from dotenv import load_dotenv
from llama_index.llms.groq import Groq
from llama_index.core.agent.workflow import (
    FunctionAgent,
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
    """Multiply two integers and return the result."""

    print(f"[FUNCTION EXECUTED] multiply({a}, {b})")

    return a * b


tool = FunctionTool.from_defaults(fn=multiply)

agent = FunctionAgent(
    name="TestAgent",
    description="An agent that performs multiplication.",
    system_prompt=(
        "Always use the available tool for multiplication. "
        "Do not calculate the answer yourself."
    ),
    tools=[tool],
    llm=llm
)


async def main():

    start_time = time.perf_counter()

    handler = agent.run(
        user_msg="Multiply 127 by 83 using the available tool."
    )

    async for event in handler.stream_events():

        if isinstance(event, ToolCall):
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