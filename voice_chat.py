"""Text chat with spoken replies: Ollama (LLM) + Kokoro (TTS)."""
import os
import re

import sounddevice as sd
from kokoro_onnx import Kokoro
from ollama import chat

MODEL = os.getenv("MODEL", "qwen3.5:2b")
VOICE = os.getenv("VOICE", "af_heart")
SYSTEM = (
    "You are a friendly study companion. Reply in plain English, "
    "in one to three short sentences, with no emojis or markdown."
)

tts = Kokoro("kokoro-v1.0.onnx", "voices-v1.0.bin")


def speak(text):
    text = text.strip()
    if not re.search(r"\w", text):
        return
    audio, rate = tts.create(text, voice=VOICE, speed=1.0, lang="en-us")
    sd.play(audio, rate)
    sd.wait()


def main():
    history = [{"role": "system", "content": SYSTEM}]
    print(f"Model: {MODEL}. Type 'exit' to quit.")
    while True:
        user = input("\nYou: ").strip()
        if user.lower() == "exit":
            break
        if not user:
            continue
        history.append({"role": "user", "content": user})
        reply, pending = "", ""
        print("AI: ", end="", flush=True)
        for part in chat(model=MODEL, messages=history, stream=True, think=False):
            token = part.message.content or ""
            print(token, end="", flush=True)
            reply += token
            pending += token
            # Speak each finished sentence without waiting for the full reply
            *done, pending = re.split(r"(?<=[.!?])\s+", pending)
            for sentence in done:
                speak(sentence)
        speak(pending)
        print()
        history.append({"role": "assistant", "content": reply})


if __name__ == "__main__":
    main()