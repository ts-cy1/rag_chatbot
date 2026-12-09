import asyncio

from llama_index.core.agent.workflow import (
    AgentWorkflow,
    FunctionAgent,
    AgentInput,
    AgentOutput,
    ToolCall,
    ToolCallResult
)

from llama_index.llms.ollama import Ollama

from agents.reader_agent import create_reader_agent


llm = Ollama(
    model="qwen3:8b",
    base_url="http://localhost:11434",
    request_timeout=180.0,
    context_window=8192
)


reader_agent = create_reader_agent(llm)


router_agent = FunctionAgent(
    name="Router",

    description="Manager of the document system.",

    system_prompt=(
        "You are the manager of a document system. "
        "Delegate document content questions to Reader. "
        "When Reader returns its findings, generate "
        "the final answer using those findings only. "
        "Include the supporting document sources. "
        "Do not delegate an already completed task. "
        "Never invent information."
    ),

    tools=[],

    llm=llm,

    can_handoff_to=["Reader"]
)


workflow = AgentWorkflow(
    agents=[
        router_agent,
        reader_agent
    ],

    root_agent="Router",

    initial_state={
        "finder_executed": False,
        "document_ids": None,
        "matched_documents": [],
        "reader_executed": False,
        "retrieved_content": []
    }
)


async def main():

    handler = workflow.run(
        user_msg="What are the three types of machine learning?"
    )

    async for event in handler.stream_events():

        if isinstance(event, AgentInput):
            print(
                "\n[ACTIVE AGENT]",
                event.current_agent_name
            )

        elif isinstance(event, AgentOutput):
            print("[AGENT OUTPUT]", event.response)

        elif isinstance(event, ToolCall):
            print("[TOOL CALL]", event.tool_name)
            print("[ARGUMENTS]", event.tool_kwargs)

        elif isinstance(event, ToolCallResult):
            print("[TOOL RESULT]", event.tool_output)

    response = await handler

    print("\n===== FINAL RESPONSE =====")
    print(response)


if __name__ == "__main__":
    asyncio.run(main())