from huggingface_hub import InferenceClient
from dotenv import load_dotenv
import os

load_dotenv()

client = InferenceClient(
    model="mistralai/Mistral-7B-Instruct-v0.2",
    token=os.getenv("HF_TOKEN")
)

print("Chatbot (type 'exit')")

while True:
    user_input = input("\nYou: ")
    if user_input.lower() == "exit":
        break

    response = client.chat_completion(
        messages=[
            {"role": "user", "content": user_input}
        ],
        max_tokens=200
    )

    print("\nBot:", response.choices[0].message.content)
