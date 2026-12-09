
import ollama

response = ollama.chat(
    model="qwen3:8b",
    messages=[
        {
            "role": "user",
            "content": "What is Retrieval Augmented Generation? Explain with an example."
        }
    ]
)

print("\nQWEN3 RESPONSE:\n")
print(response.message.content)
