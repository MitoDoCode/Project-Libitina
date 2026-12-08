"""Voice chat with saved memory and an editable personality."""
import json
from pathlib import Path
import re

from ollama import chat

from voice_chat import MODEL, speak

PERSONA = Path("persona.json")
MEMORY = Path("memory.json")
FILTERS = Path("filters.json")
# Shared by every model call so Ollama does not reload between them
SETTINGS = {"options": {"temperature": 0.7, "num_ctx": 4096, "num_predict": 200}, "keep_alive": "30m"}
CRISIS = r"\b(suicide|suicidal|kill myself|end my life|hurt myself|self[- ]harm|want to die|magpakamatay)\b"
CRISIS_REPLY = (
    "I'm really glad you told me. You deserve help from a real person right now. "
    "Please call the NCMH crisis hotline at 1553, or 911 if you're in immediate danger, "
    "and tell someone you trust to stay with you."
)


def load_filters():
    return json.loads(FILTERS.read_text(encoding="utf-8"))


def is_blocked(text):
    return any(
        re.search(rf"\b{re.escape(word)}\b", text, re.IGNORECASE)
        for words in load_filters()["topics"].values()
        for word in words
    )


def load_memory():
    if MEMORY.exists():
        return json.loads(MEMORY.read_text(encoding="utf-8"))
    return {"facts": [], "history": []}


def save_memory(memory):
    temp = MEMORY.with_suffix(".tmp")
    temp.write_text(json.dumps(memory, indent=2, ensure_ascii=False), encoding="utf-8")
    temp.replace(MEMORY)


def system_prompt(facts):
    p = json.loads(PERSONA.read_text(encoding="utf-8"))
    known = "\n".join(f"- {f}" for f in facts) or "- Nothing yet"
    examples = "\n".join(
        f"User: {e['user']}\nYou: {e['reply']}" for e in p.get("examples", [])
    )
    return (
        f"You are {p['name']}, an AI study companion.\n"
        f"Traits: {p['traits']}\nCurrent mood: {p['mood']}\n"
        f"How you talk: {p['speaking_style']}\n"
        f"How you interact: {p['interaction']}\n"
        f"What you know about the user:\n{known}\n"
        f"Examples of your style (do not repeat them word for word):\n{examples}\n"
        "If you are not sure about an answer, say so and suggest checking the lesson.\n"
        "Use these facts only when relevant and never invent memories. "
        "No emojis or markdown.\n"
        f"Politely decline to discuss: {', '.join(load_filters()['topics'])}. "
        f"If so, say: {load_filters()['reply']}"
    )


def learn(memory, new_messages):
    """Pull lasting facts out of what the user said this session."""
    said = "\n".join(m["content"] for m in new_messages if m["role"] == "user")
    if not said:
        return
    prompt = (
        "List lasting facts the user stated about themselves (name, course, goals, "
        "likes, schedule). One short fact per line, each starting with '- '. "
        "If there are none, write NONE.\n\n" + said
    )
    result = chat(model=MODEL, messages=[{"role": "user", "content": prompt}], think=False, **SETTINGS)
    for line in result.message.content.splitlines():
        fact = line.removeprefix("- ").strip()
        if line.startswith("- ") and fact not in memory["facts"]:
            memory["facts"].append(fact)
    save_memory(memory)


def self_report(memory):
    return (
        "\nAWARE MODE: you are a program and may discuss your own setup. "
        "This is read-only, so never claim you changed anything.\n"
        f"Model: {MODEL}\nPersona: {PERSONA.read_text(encoding='utf-8')}\n"
        f"Filters: {FILTERS.read_text(encoding='utf-8')}\n"
        f"Saved facts: {memory['facts'][-30:]}"
    )


NOT_FOUND = "I can't find that in your module."
STOP = set("what when where which who why how does the and for are was with this that from can you about explain define please tell".split())


def keywords(text):
    return set(re.findall(r"[a-z0-9]{3,}", text.lower())) - STOP


def find_passages(question, limit=6000):
    """Return the parts of notes.txt that share the most words with the question."""
    notes = Path("notes.txt")
    if not notes.exists():
        return ""
    parts = []
    for block in re.split(r"\n\s*\n", notes.read_text(encoding="utf-8", errors="replace")):
        parts += [block[i:i + 1500] for i in range(0, len(block), 1500)]
    wanted = keywords(question)
    ranked = sorted(parts, key=lambda x: len(wanted & keywords(x)), reverse=True)
    found = ""
    for part in ranked:
        if wanted & keywords(part) and len(found) + len(part) <= limit:
            found += part + "\n\n"
    return found


def pick_facts(facts, message):
    """First few facts, ones matching the message, and the newest ones."""
    wanted = keywords(message)
    matches = [f for f in facts if wanted & keywords(f)][-15:]
    return list(dict.fromkeys(facts[:5] + matches + facts[-15:]))


def main():
    memory = load_memory()
    session = []
    print("Type 'exit' to quit and save what was learned.")
    while True:
        user = input("\nYou: ").strip()
        if user.lower() == "exit":
            break
        if not user:
            continue
        if user.lower() == "/aware":
            memory["aware"] = not memory.get("aware", False)
            save_memory(memory)
            print("Aware mode:", "ON" if memory["aware"] else "OFF")
            continue
        if user.lower() == "/study":
            memory["study"] = not memory.get("study", False)
            save_memory(memory)
            print("Module-only mode:", "ON" if memory["study"] else "OFF")
            continue
        # Safety first: a person in danger is never ignored or filtered
        if re.search(CRISIS, user, re.IGNORECASE):
            print("AI:", CRISIS_REPLY)
            speak(CRISIS_REPLY)
            continue
        if is_blocked(user):
            answer = load_filters()["reply"]
            print("AI:", answer)
            speak(answer)
            continue
        message = {"role": "user", "content": user}
        prompt = system_prompt(pick_facts(memory["facts"], user))
        if memory.get("aware"):
            prompt += self_report(memory)
        messages = [{"role": "system", "content": prompt}]
        if memory.get("study"):
            passages = find_passages(user)
            if not passages:
                print("AI:", NOT_FOUND)
                speak(NOT_FOUND)
                continue
            # No chat history or saved facts here, so only the module is used
            messages = [{"role": "system", "content": (
                "You are Libi, a kind study companion. Answer ONLY from the module text below. "
                f"If the answer is not in it, reply exactly: {NOT_FOUND}\n\n"
                f"MODULE:\n{passages}"
            )}, message]
        else:
            messages += memory["history"][-20:] + [message]
        reply, pending = "", ""
        print("AI: ", end="", flush=True)
        for part in chat(model=MODEL, messages=messages, stream=True, think=False, **SETTINGS):
            token = part.message.content or ""
            print(token, end="", flush=True)
            reply += token
            *done, pending = re.split(r"(?<=[.!?])\s+", pending + token)
            for sentence in done:
                speak(sentence)
        speak(pending)
        print()
        turn = [message, {"role": "assistant", "content": reply}]
        session += turn
        memory["history"] += turn
        save_memory(memory)
    print("Saving memories...")
    learn(memory, session)


if __name__ == "__main__":
    main()