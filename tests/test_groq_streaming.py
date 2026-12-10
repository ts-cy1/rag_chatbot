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

    prompt = "Explain how vector databases work in five sentences."

    start_time = time.perf_counter()

    print("[STREAM STARTED]\n")

    response = await llm.astream_complete(prompt)

    first_chunk = True

    async for chunk in response:

        if chunk.delta:

            if first_chunk:

                elapsed = time.perf_counter() - start_time

                print(f"[FIRST TEXT CHUNK: {elapsed:.2f}s]\n")

                first_chunk = False

            print(chunk.delta, end="", flush=True)

    total_time = time.perf_counter() - start_time

    print(f"\n\n[TOTAL TIME: {total_time:.2f}s]")


if __name__ == "__main__":
    asyncio.run(main())