import os
import requests
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY is missing.")

response = requests.get(
    "https://api.groq.com/openai/v1/models",
    headers={
        "Authorization": f"Bearer {api_key}"
    },
    timeout=30
)

response.raise_for_status()

models = response.json()["data"]

print("Available Groq Models:\n")

for model in models:
    print(model["id"])