import asyncio

from llama_index.core.agent.workflow import FunctionAgent
from llama_index.core.tools import FunctionTool
from llama_index.llms.ollama import Ollama


def find_documents(owner: str) -> list[str]:
    """Find documents belonging to the specified owner."""

    documents = {
        "Rahul": ["Security Policy.pdf", "Cloud Report.pdf"],
        "Amit": ["Incident Report.pdf"],
        "Priya": ["Network Policy.pdf"]
    }

    print(f"Tool called with owner: {owner}")

    return documents.get(owner, [])

finder_tool = FunctionTool.from_defaults(
    fn=find_documents
)

llm = Ollama(
    model="qwen3:8b",
    base_url="http://localhost:11434",
    request_timeout=180.0,
    context_window=8192
)

agent = FunctionAgent(
    name="Finder",
    description="Finds documents using owner metadata.",
    system_prompt=(
        "You are a document finder agent. "
        "Always use the available tool to find documents. "
        "Never invent document names."
    ),
    tools=[finder_tool],
    llm=llm
)

async def main():

    response = await agent.run(
        user_msg="Which documents are owned by Rahul?"
    )

    print("\nAgent Response:")
    print(response)


if __name__ == "__main__":
    asyncio.run(main())