from llama_index.core.agent.workflow import AgentWorkflow

from main import get_llm

from agents.router_agent import create_router_agent
from agents.finder_agent import create_finder_agent
from agents.reader_agent import create_reader_agent


def get_initial_state():

    return {
        "finder_executed": False,
        "document_ids": None,
        "matched_documents": [],
        "discovery_method": None,
        "reader_executed": False,
        "retrieved_content": []
    }


def create_workflow():

    llm = get_llm()

    router = create_router_agent(llm)

    finder = create_finder_agent(llm)

    reader = create_reader_agent(llm)

    return AgentWorkflow(
        agents=[router, finder, reader],
        root_agent="Router",
        initial_state=get_initial_state(),
        timeout=120
    )