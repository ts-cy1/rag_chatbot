import asyncio

from llama_index.core.agent.workflow import (
    AgentWorkflow,
    FunctionAgent
)

from llama_index.core.tools import FunctionTool
from llama_index.llms.ollama import Ollama

from llama_index.core.agent.workflow import (
    AgentInput,
    AgentOutput,
    ToolCall,
    ToolCallResult
)

from agents.finder_agent import create_finder_agent

llm = Ollama(
    model="qwen3:8b",
    base_url="http://localhost:11434",
    request_timeout=180.0,
    context_window=8192
)

finder_agent = create_finder_agent(llm)

router_agent = FunctionAgent(
    name="Router",

    description=(
        "Manager agent responsible for understanding "
        "requests and delegating tasks."
    ),

    system_prompt=(
        "You are the manager of a document search system. "
        "For document ownership searches, hand off to "
        "the Finder agent. "
        "When the Finder returns its results, provide "
        "the final answer to the user. "
        "Do not delegate the same completed task again. "
        "Never invent document information."
    ),

    tools=[],
    llm=llm,
    can_handoff_to=["Finder"]
)

workflow = AgentWorkflow(
    agents=[
        router_agent,
        finder_agent
    ],
    root_agent="Router",
    initial_state={
        "finder_executed": False,
        "document_ids": None,
        "matched_documents": []
    }
)

async def main():

    print("Starting AgentWorkflow test...")

    handler = workflow.run(
        user_msg="Which documents are owned by Rahul?"
    )

    async for event in handler.stream_events():

        if isinstance(event, AgentInput):
            print(f"\n[ACTIVE AGENT] {event.current_agent_name}")

        elif isinstance(event, AgentOutput):
            print(f"[AGENT OUTPUT] {event.response}")

        elif isinstance(event, ToolCall):
            print(f"[TOOL CALL] {event.tool_name}")
            print(f"[ARGUMENTS] {event.tool_kwargs}")

        elif isinstance(event, ToolCallResult):
            print(f"[TOOL RESULT] {event.tool_output}")

    response = await handler

    print("\n===== FINAL RESPONSE =====")
    print(response)


if __name__ == "__main__":
    asyncio.run(main())