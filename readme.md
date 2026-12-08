# Libi: study companion (proof of concept/for SmartLearn: An Adaptive Study Planner Using Spaced Repetition, Thompson Sampling And Genetic Algorithm for Optimized Learning Retention)

Libi is an AI study companion that chats in text and speaks her replies. She runs locally with Ollama (LLM) and Kokoro (voice).

## What she can do

- **Chat with voice:** you type, she replies in text and speaks in English.
- **Personality:** traits, mood, speaking style, interaction and example replies are set in `persona.json`.
- **Memory:** chats are saved in `memory.json`, and the last 10 exchanges are sent back to her. Typing `exit` also saves lasting facts about you (up to 40).
- **Topic filters:** topics and replies are set in `filters.json`.
- **Crisis phrases:** certain mentions of suicide or self-harm get hotline details. This is a basic keyword check, not a safety system.
- **Aware mode (`/aware`):** she can describe her model, persona, filters and saved facts. Read-only. It is not real self-awareness.
- **Module-only mode (`/study`):** she is told to answer only from `notes.txt`. This mode skips memory, most of her persona and aware mode.
- **Testing:** `run_tests.py` runs the messages in `test_set.json` and saves the replies to a CSV file.

She can be wrong or make things up. Check study answers against your lesson.

## Files

Keep these in one folder: `voice_chat.py`, `companion.py`, `persona.json`, `filters.json`, `run_tests.py`, `test_set.json`. Optional: `notes.txt`.

## 1. Install tools

Arch Linux:

```bash
sudo pacman -Syu ollama uv portaudio
sudo systemctl enable --now ollama
```

Reboot if the update included a new kernel.

Windows (PowerShell): install Ollama from https://ollama.com/download, then run
`winget install astral-sh.uv` and reopen PowerShell.

## 2. Set up the project

```bash
uv init --bare -p 3.12
uv add -p 3.12 kokoro-onnx sounddevice ollama
```

If you cloned a repository that already has `pyproject.toml`, run `uv sync` instead.

## 3. Download the voice files into the same folder

- https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
- https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin

## 4. Run

Linux laptop:

```bash
ollama pull qwen3.5:2b
uv run -p 3.12 companion.py
```

RTX 3050 and 3070 laptops (PowerShell):

```powershell
ollama pull qwen3.5:4b
$env:MODEL="qwen3.5:4b"
uv run -p 3.12 companion.py
```

While a reply is running, `ollama ps` (in a second terminal) shows whether the model is on the GPU or CPU.

## Commands

| Type | What happens |
|---|---|
| `exit` | Saves facts and quits (Ctrl+C skips saving facts) |
| `/aware` | Turns aware mode on or off |
| `/study` | Turns module-only mode on or off |

Both modes stay as you left them after a restart.

## Run the tests

```bash
uv run -p 3.12 run_tests.py
```

Mark each row in the `pass` column of the results file yourself.

## Not built yet

Phone app, avatar, file uploads, and the three scheduling algorithms (spaced repetition, Thompson Sampling, genetic algorithm).
