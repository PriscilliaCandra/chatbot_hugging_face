from flask import Flask, render_template, request, jsonify, session
from huggingface_hub import InferenceClient
from dotenv import load_dotenv
import os

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET")

client = InferenceClient(
    model="mistralai/Mistral-7B-Instruct-v0.2",
    token=os.getenv("HF_TOKEN")
)

@app.route("/")
def index():
    session.setdefault("messages", [
        {"role": "system", "content": "Kamu adalah chatbot yang menjawab dalam Bahasa Indonesia dengan jelas."}
    ])
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    user_message = request.json["message"]

    # ambil history
    messages = session.get("messages", [])

    # tambahkan pesan user
    messages.append({"role": "user", "content": user_message})

    response = client.chat_completion(
        messages=messages,
        max_tokens=200
    )

    bot_reply = response.choices[0].message.content

    # simpan jawaban bot
    messages.append({"role": "assistant", "content": bot_reply})
    session["messages"] = messages

    return jsonify({"reply": bot_reply})

if __name__ == "__main__":
    app.run(debug=True)
