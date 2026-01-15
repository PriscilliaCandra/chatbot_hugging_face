from flask import Flask, render_template, request, jsonify, redirect, session
from flask_bcrypt import Bcrypt
from functools import wraps
from huggingface_hub import InferenceClient
from dotenv import load_dotenv
import sqlite3
import os

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET")

bcrypt = Bcrypt(app)

hf = InferenceClient(
    model="mistralai/Mistral-7B-Instruct-v0.2",
    token=os.getenv("HF_TOKEN")
)


def get_db():
    return sqlite3.connect("database.db", check_same_thread=False)

def init_db():
    db = get_db()
    cur = db.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        role TEXT,
        content TEXT
    )
    """)

    db.commit()

init_db()


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect("/login")
        return f(*args, **kwargs)
    return wrapper


@app.route("/")
def home():
    return redirect("/chat")


@app.route("/login")
def login_page():
    return render_template("login.html")


@app.route("/register")
def register_page():
    return render_template("register.html")


@app.route("/login", methods=["POST"])
def login():
    data = request.json
    db = get_db()
    cur = db.cursor()

    cur.execute(
        "SELECT id, password FROM users WHERE username=?",
        (data["username"],)
    )
    user = cur.fetchone()

    if user and bcrypt.check_password_hash(user[1], data["password"]):
        session["user_id"] = user[0]
        return jsonify(success=True)

    return jsonify(success=False, message="Invalid username or password")


@app.route("/register", methods=["POST"])
def register():
    data = request.json
    hashed = bcrypt.generate_password_hash(
        data["password"]
    ).decode("utf-8")

    try:
        db = get_db()
        db.execute(
            "INSERT INTO users (username, password) VALUES (?, ?)",
            (data["username"], hashed)
        )
        db.commit()
        return jsonify(success=True)
    except:
        return jsonify(success=False, message="Username already exists")
    

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/chat")
@login_required
def chat_page():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
@login_required
def chat_api():
    user_id = session["user_id"]
    user_msg = request.json["message"]

    db = get_db()
    db.execute(
        "INSERT INTO messages (user_id, role, content) VALUES (?, ?, ?)",
        (user_id, "user", user_msg)
    )

    response = hf.chat_completion(
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": user_msg}
        ],
        max_tokens=200
    )

    bot_reply = response.choices[0].message.content

    db.execute(
        "INSERT INTO messages (user_id, role, content) VALUES (?, ?, ?)",
        (user_id, "bot", bot_reply)
    )
    db.commit()

    return jsonify(reply=bot_reply)


@app.route("/history")
@login_required
def history():
    user_id = session["user_id"]
    cur = get_db().cursor()

    cur.execute(
        "SELECT role, content FROM messages WHERE user_id=?",
        (user_id,)
    )
    data = cur.fetchall()

    return jsonify(data)


if __name__ == "__main__":
    app.run(debug=True)
