# Email Agent

A simple email drafting agent that reads an incoming email, analyzes its tone and intent using the Claude API, and drafts a reply for you to review and edit before sending.

## How it works

1. **Input** — raw email text, either piped in via stdin or read from a file.
2. **Process** — Claude (`claude-opus-4-8`) analyzes the tone (frustrated, neutral, friendly, etc.) and intent (what the sender wants), and drafts a reply.
3. **Output** — a suggested reply printed to the terminal, clearly marked as a draft for you to edit. Nothing is sent automatically.

## Setup

```bash
pip install -r requirements.txt
```

Set your Claude API key as an environment variable:

```bash
# macOS/Linux
export ANTHROPIC_API_KEY="your-api-key"

# Windows PowerShell
$env:ANTHROPIC_API_KEY = "your-api-key"
```

Get an API key from the [Anthropic Console](https://console.anthropic.com).

## Usage

Read from a file:

```bash
python email_agent.py incoming_email.txt
```

Or paste text directly:

```bash
python email_agent.py
# paste the email, then press Ctrl-D (macOS/Linux) or Ctrl-Z + Enter (Windows)
```

## Example output

```
============================================================
EMAIL ANALYSIS
============================================================
Tone:   frustrated
Intent: requesting a status update and timeline on a delayed deliverable
Key points to address:
  - When the mockups will be ready
  - What caused the delay
  - What help can be offered to speed things up

============================================================
SUGGESTED REPLY (edit before sending)
============================================================
Hi Priya,
...
```

## Notes

- No email is ever sent automatically — the script only prints a draft.
- If `ANTHROPIC_API_KEY` is missing or invalid, the script prints a clear error instead of crashing.
