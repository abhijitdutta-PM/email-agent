"""
Email drafting agent.

Reads a raw incoming email, asks Claude to analyze its tone/intent and
draft a reply, then prints the draft so a human can review/edit it before
sending. Nothing is sent automatically.

Usage:
    python email_agent.py                  # paste/pipe email text via stdin
    python email_agent.py incoming.txt      # read email text from a file
"""

import sys
from typing import Literal

from anthropic import (
    Anthropic,
    AuthenticationError,
    APIConnectionError,
    APIStatusError,
)
from pydantic import BaseModel, Field

# The model used for analysis + drafting. Opus 4.8 is the current
# general-purpose default; swap this if you need a cheaper/faster model.
MODEL = "claude-opus-4-8"


# Schema for Claude's structured output. Using output_format with this
# model guarantees the response parses cleanly into these fields instead
# of us having to scrape a free-form reply for headers/sections.
class EmailAnalysis(BaseModel):
    tone: str  # e.g. "frustrated", "neutral", "friendly", "urgent"
    # Sentiment is distinct from tone: tone is the register/style of the
    # writing, sentiment is the overall positive/negative feeling behind it.
    sentiment: Literal["positive", "neutral", "negative", "mixed"]
    sentiment_score: float = Field(
        description="Polarity from -1.0 (very negative) to 1.0 (very positive)."
    )
    intent: str  # what the sender wants (a request, a complaint, an FYI, etc.)
    key_points: list[str]  # the concrete things the reply needs to address
    suggested_reply: str  # a ready-to-edit draft response


SYSTEM_PROMPT = """You are an assistant that helps a busy professional handle their email.

Given a raw incoming email, you will:
1. Identify its tone (e.g. frustrated, neutral, friendly, urgent, formal).
2. Perform sentiment analysis: classify the overall sentiment as positive, \
neutral, negative, or mixed, and give a sentiment_score from -1.0 (very \
negative) to 1.0 (very positive) reflecting how strongly that sentiment is \
expressed. Sentiment is about the underlying positive/negative feeling, \
which is not always the same as tone (e.g. an email can be formally worded \
but still clearly negative in sentiment).
3. Identify the sender's intent (what they want: an answer, a decision, \
a status update, a favor, just an FYI, etc.).
4. List the concrete points the reply needs to cover.
5. Draft a reply that is polite, clear, and matches an appropriate \
professional tone (mirroring warmth if the original email is warm, and \
staying calm and constructive if the original email is frustrated or \
negative in sentiment). Keep the draft reply concise. Sign off with \
"Best," on its own line followed by a placeholder name line "[Your name]" \
-- the human will fill in and edit details before sending.

Do not invent facts, commitments, or details not present in the original \
email or reasonably implied by it. Where information is missing (e.g. a \
date, a number), leave a clear placeholder like [insert date] instead of \
guessing."""


def read_email_text(argv: list[str]) -> str:
    """Get the raw email text either from a file path argument or stdin."""
    if len(argv) > 1:
        path = argv[1]
        with open(path, "r", encoding="utf-8") as f:
            return f.read()

    print("Paste the email text, then press Ctrl-D (Ctrl-Z on Windows) to finish:\n")
    return sys.stdin.read()


def analyze_and_draft(email_text: str) -> EmailAnalysis:
    """Send the email to Claude and get back a structured analysis + draft reply."""
    client = Anthropic()  # picks up ANTHROPIC_API_KEY from the environment

    response = client.messages.parse(
        model=MODEL,
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Here is the incoming email:\n\n{email_text}",
            }
        ],
        output_format=EmailAnalysis,
    )
    return response.parsed_output


def print_result(analysis: EmailAnalysis) -> None:
    """Display the analysis and draft reply for the user to review and edit."""
    print("\n" + "=" * 60)
    print("EMAIL ANALYSIS")
    print("=" * 60)
    print(f"Tone:      {analysis.tone}")
    print(f"Sentiment: {analysis.sentiment} (score: {analysis.sentiment_score:+.2f})")
    print(f"Intent:    {analysis.intent}")
    print("Key points to address:")
    for point in analysis.key_points:
        print(f"  - {point}")

    print("\n" + "=" * 60)
    print("SUGGESTED REPLY (edit before sending)")
    print("=" * 60)
    print(analysis.suggested_reply)
    print()


def main() -> None:
    email_text = read_email_text(sys.argv)

    if not email_text.strip():
        print("No email text provided. Nothing to do.", file=sys.stderr)
        sys.exit(1)

    try:
        analysis = analyze_and_draft(email_text)
    except AuthenticationError:
        # Missing/invalid API key. ANTHROPIC_API_KEY not being set doesn't
        # always mean there's no way to authenticate (e.g. `ant auth login`
        # profiles), but this is the error the Claude API itself raises
        # when no valid credentials reach the request.
        print(
            "Authentication failed: no valid Claude API credentials found.\n"
            "Set the ANTHROPIC_API_KEY environment variable and try again, e.g.\n"
            "  Windows (PowerShell): $env:ANTHROPIC_API_KEY = 'your-api-key'\n"
            "  macOS/Linux:          export ANTHROPIC_API_KEY='your-api-key'",
            file=sys.stderr,
        )
        sys.exit(1)
    except APIConnectionError:
        print(
            "Could not reach the Claude API. Check your internet connection and try again.",
            file=sys.stderr,
        )
        sys.exit(1)
    except APIStatusError as e:
        print(f"Claude API returned an error ({e.status_code}): {e.message}", file=sys.stderr)
        sys.exit(1)

    print_result(analysis)


if __name__ == "__main__":
    main()
