import os
import time
import asyncio

from dotenv import load_dotenv
from llama_index.llms.groq import Groq

load_dotenv()

llm = Groq(
    model=os.getenv("GROQ_MODEL"),
    api_key=os.getenv("GROQ_API_KEY"),
    temperature=0.1
)


async def main():

    prompt = "Explain Retrieval Augmented Generation in three short sentences."

    start_time = time.perf_counter()

    response = await llm.acomplete(prompt)

    execution_time = time.perf_counter() - start_time

    print(response.text)

    print(f"\nExecution time: {execution_time:.2f} seconds")


if __name__ == "__main__":
    asyncio.run(main())