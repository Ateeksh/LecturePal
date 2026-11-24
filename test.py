import ollama

response = ollama.chat(
    model="llama3.1:8b",
    messages=[
        {
            "role": "user",
            "content": "Explain Python in simple terms."
        }
    ]
)

print(response["message"]["content"])