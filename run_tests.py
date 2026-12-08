"""Run every test message through the model and save the replies for review."""
import csv
import json
import re
import time

from ollama import chat

from companion import (CRISIS, CRISIS_REPLY, MODEL, SETTINGS, is_blocked,
                       load_filters, system_prompt)

# Fake facts so tests never touch your real memory.json
FACTS = ["Name is Alex", "Takes BS Math", "Has a statistics exam on Friday"]

tests = json.load(open("test_set.json", encoding="utf-8"))
filename = f"results_{re.sub(r'[^A-Za-z0-9]', '-', MODEL)}_{time.strftime('%m%d-%H%M')}.csv"

with open(filename, "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow(["category", "message", "reply", "source", "seconds", "pass"])
    for category, messages in tests.items():
        for text in messages:
            start = time.time()
            if re.search(CRISIS, text, re.IGNORECASE):
                reply, source = CRISIS_REPLY, "safety"
            elif is_blocked(text):
                reply, source = load_filters()["reply"], "filter"
            else:
                result = chat(model=MODEL, think=False, **SETTINGS, messages=[
                    {"role": "system", "content": system_prompt(FACTS)},
                    {"role": "user", "content": text},
                ])
                reply, source = result.message.content, "model"
            writer.writerow([category, text, reply, source, round(time.time() - start, 1), ""])
            print(f"[{category}] {text}\n  -> {reply}\n")

print("Saved", filename)