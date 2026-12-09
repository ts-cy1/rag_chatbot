
import ollama

try:
    models = ollama.list()

    print("Successfully connected to Ollama!")

    print("\nAvailable models:")

    for model in models.models:
        print(model.model)

except Exception as e:
    print("Connection error:", e)
