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

llm = Ollama(
    model="qwen3:8b",
    base_url="http://localhost:11434",
    request_timeout=180.0,
    context_window=8192
)

def find_documents(owner: str) -> list[str]:
    """Find documents belonging to the specified owner."""

    documents = {
        "rahul": ["Security Policy.pdf", "Cloud Report.pdf"],
        "amit": ["Incident Report.pdf"],
        "priya": ["Network Policy.pdf"]
    }

    print(f"Finder tool called: {owner}")

    return documents.get(owner.strip().lower(), [])


finder_tool = FunctionTool.from_defaults(
    fn=find_documents
)

finder_agent = FunctionAgent(
    name="Finder",

    description="Finds documents based on owner metadata.",
    system_prompt=(
        "You are a specialist document Finder agent. "
        "You are a worker agent, not the manager. "

        "Your responsibilities are: "
        "1. Extract the required metadata search criteria. "
        "2. Execute the find_documents tool. "
        "3. Hand off control to the Router using the handoff tool. "

        "After receiving the tool results, you MUST call "
        "the handoff tool with Router as the target agent. "

        "Include the search results in the handoff reason. "
        "Never provide a final response directly to the user. "
        "Only the Router is responsible for the final response. "
        "Never invent document information."
    ),

    tools=[finder_tool],
    llm=llm,
    can_handoff_to=["Router"]
)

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
    agents=[router_agent, finder_agent],
    root_agent="Router",
    initial_state={}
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