import os
import time
from dotenv import load_dotenv
from llama_index.llms.groq import Groq

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")
model = os.getenv("GROQ_MODEL")

if not api_key:
    raise ValueError("GROQ_API_KEY is missing.")

if not model:
    raise ValueError("GROQ_MODEL is missing.")

llm = Groq(
    model=model,
    api_key=api_key,
    temperature=0.1
)

start_time = time.perf_counter()

response = llm.complete(
    "Explain Retrieval Augmented Generation in three short sentences."
)

execution_time = time.perf_counter() - start_time

print(f"Model: {model}")
print(f"\nResponse:\n{response.text}")
print(f"\nExecution time: {execution_time:.2f} seconds")