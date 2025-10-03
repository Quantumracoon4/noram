# Filename: norma_full_ai.py
from google import genai
from google.genai import types
import json
import os
from datetime import datetime

# =========================
# CONFIGURATION
# =========================
API_KEY = "AIzaSyCbPAkKGPeyA4uzPhQAgy9EvKJhtTFsFRw"  # Gemini API key
MODEL_NAME = "gemini-2.5-flash"
TEMPERATURE = 0.3
MAX_TOKENS = 350
MEMORY_SIZE = 10
MOOD_FILE = "mood_log.json"  # to save mood history
JOURNAL_FILE = "journal_log.json"

CRISIS_KEYWORDS = ["suicide", "die", "kill myself", "harm", "overdose"]

# =========================
# INITIALIZE GEMINI CLIENT
# =========================
client = genai.Client(api_key=API_KEY)

# =========================
# SYSTEM INSTRUCTION
# =========================
SYSTEM_INSTRUCTION = """
You are Norma AI, an empathetic, culturally aware mental health assistant.
Your tasks:
- Provide emotional support for stress, anxiety, burnout.
- Offer mood tracking, mindfulness, meditation, fitness guidance.
- Suggest wellness activities daily.
- NEVER give medical prescriptions or diagnoses.
- Detect crisis/self-harm and provide emergency help resources.
- Remember user's past conversations for context.
- Support Arabic/Gulf cultural nuances if relevant.
"""

# =========================
# HELPER FUNCTIONS
# =========================
def load_json_file(filename):
    if os.path.exists(filename):
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_json_file(filename, data):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def check_crisis(message):
    return any(word in message.lower() for word in CRISIS_KEYWORDS)

def generate_response(user_message, session_memory):
    context = ""
    for msg in session_memory:
        context += f"{msg['role']}: {msg['content']}\n"
    context += f"User: {user_message}"

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=context,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=TEMPERATURE,
            max_output_tokens=MAX_TOKENS
        )
    )
    return response.text

def log_mood(mood):
    mood_data = load_json_file(MOOD_FILE)
    mood_entry = {"date": str(datetime.now().date()), "mood": mood}
    mood_data.append(mood_entry)
    save_json_file(MOOD_FILE, mood_data)

def log_journal(entry):
    journal_data = load_json_file(JOURNAL_FILE)
    journal_entry = {"date": str(datetime.now().date()), "entry": entry}
    journal_data.append(journal_entry)
    save_json_file(JOURNAL_FILE, journal_data)

def get_mood_summary():
    mood_data = load_json_file(MOOD_FILE)
    if not mood_data:
        return "No mood data yet."
    summary = [f"{d['date']}: {d['mood']}" for d in mood_data[-7:]]  # last 7 days
    return "\n".join(summary)

# =========================
# FLASK WEB APP (ADDED)
# =========================
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)
session_memory = []  # shared memory for web mode

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    global session_memory
    user_message = request.json["message"]

    if check_crisis(user_message):
        reply = "I'm concerned about your safety. Please contact a hotline: https://findahelpline.com/"
        return jsonify({"reply": reply})

    session_memory.append({"role": "User", "content": user_message})
    if len(session_memory) > MEMORY_SIZE:
        session_memory = session_memory[-MEMORY_SIZE:]

    try:
        bot_reply = generate_response(user_message, session_memory)
        session_memory.append({"role": "AI", "content": bot_reply})
    except Exception as e:
        bot_reply = f"Error: {str(e)}"

    return jsonify({"reply": bot_reply})

# =========================
# MAIN LOOP (unchanged)
# =========================
def main():
    print("Norma AI: Welcome! I'm your AI mental health companion. Type 'quit' to exit.")

    session_memory = []

    while True:
        user_message = input("You: ").strip()
        if user_message.lower() in ["quit", "exit"]:
            print("Norma AI: Take care! Remember, support is always available.")
            break

        # Crisis detection
        if check_crisis(user_message):
            print("Norma AI: I'm concerned about your safety. Please contact a professional or hotline immediately.")
            print("Here’s a resource: https://findahelpline.com/")
            continue

        # Mood logging
        if user_message.lower().startswith("mood:"):
            mood = user_message[5:].strip()
            log_mood(mood)
            print(f"Norma AI: Got it! Your mood '{mood}' has been logged.")
            continue

        # Journal logging
        if user_message.lower().startswith("journal:"):
            entry = user_message[8:].strip()
            log_journal(entry)
            print(f"Norma AI: Your journal entry has been saved. Keep reflecting!")
            continue

        # Mood summary
        if user_message.lower() in ["show mood", "mood summary"]:
            print("Norma AI: Here is your mood summary for the last 7 days:")
            print(get_mood_summary())
            continue

        # Add user message to memory
        session_memory.append({"role": "User", "content": user_message})
        if len(session_memory) > MEMORY_SIZE:
            session_memory = session_memory[-MEMORY_SIZE:]

        # Generate AI response
        try:
            bot_reply = generate_response(user_message, session_memory)
            print("Norma AI:", bot_reply)
            session_memory.append({"role": "AI", "content": bot_reply})
        except Exception as e:
            print("Norma AI: Sorry, something went wrong.", e)

# =========================
# RUN (choose console or web)
# =========================
if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "web":
        app.run(debug=True)
    else:
        main()
