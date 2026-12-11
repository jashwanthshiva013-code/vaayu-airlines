"""
VAAYU AIRLINES Gemini assistant with optional RAG knowledge-base context.

The knowledge base helps with VAAYU-specific information, but it does not
restrict Gemini to FAQ-only answers. Conversation history is supported so
short follow-up messages such as "yes", "why?", and "tell me more" make sense.
"""

import os
import time

from dotenv import load_dotenv
from google import genai

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None


class GeminiTemporaryError(Exception):
    """Raised when Gemini remains temporarily unavailable after retries."""


def is_temporary_error(error):
    """Identify errors that are usually safe to retry."""
    error_code = getattr(error, "code", None)
    error_status = str(getattr(error, "status", "")).upper()
    error_message = str(error).upper()

    temporary_codes = {408, 429, 500, 502, 503, 504}

    if error_code in temporary_codes or str(error_code) in {
        str(code) for code in temporary_codes
    }:
        return True

    if error_status in {
        "UNAVAILABLE",
        "RESOURCE_EXHAUSTED",
        "INTERNAL",
        "DEADLINE_EXCEEDED",
    }:
        return True

    temporary_keywords = (
        "503",
        "429",
        "500",
        "502",
        "504",
        "HIGH DEMAND",
        "UNAVAILABLE",
        "RESOURCE_EXHAUSTED",
        "INTERNAL SERVER ERROR",
        "DEADLINE EXCEEDED",
        "TIMED OUT",
        "TOO MANY REQUESTS",
    )
    return any(keyword in error_message for keyword in temporary_keywords)


def _get_knowledge_context(question):
    """Retrieve relevant VAAYU knowledge when the RAG index is available."""
    try:
        from rag.search import search

        results = search(question) or []
        chunks = []

        for result in results:
            if not isinstance(result, dict):
                continue

            filename = str(result.get("filename") or "VAAYU knowledge base")
            content = str(result.get("content") or "").strip()

            if content:
                chunks.append(f"Source: {filename}\n{content}")

        context = "\n\n".join(chunks)
        return context[:14000]

    except Exception as error:
        # Gemini should still answer general questions if retrieval is down.
        print("Knowledge base retrieval unavailable; using Gemini directly:", error)
        return ""


def _format_history(conversation_history):
    """Convert recent chat messages into a compact conversation transcript."""
    if not isinstance(conversation_history, list):
        return ""

    lines = []
    for item in conversation_history[-12:]:
        if not isinstance(item, dict):
            continue

        role = str(item.get("role") or "").strip().lower()
        content = str(item.get("content") or "").strip()

        if role not in {"user", "assistant", "model"} or not content:
            continue

        speaker = "User" if role == "user" else "Assistant"
        lines.append(f"{speaker}: {content[:1500]}")

    return "\n".join(lines)


def ask_rag(question, conversation_history=None):
    """
    Answer general questions with Gemini and use RAG as supporting context.

    Existing callers can continue using ask_rag(question). Callers that have
    chat history can pass conversation_history=[{"role": ..., "content": ...}].
    """
    if not isinstance(question, str) or not question.strip():
        return "Please enter a message."

    if client is None:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Add it to the project's .env file "
            "and restart the Flask server."
        )

    question = question.strip()
    knowledge_context = _get_knowledge_context(question)
    history_text = _format_history(conversation_history)

    if not knowledge_context:
        knowledge_context = (
            "No relevant VAAYU knowledge-base content was found for this question."
        )

    if not history_text:
        history_text = "No earlier conversation is available."

    prompt = f"""
You are VAAYU AIRLINES' helpful, friendly, general-purpose AI chatbot.

YOUR JOB:
- Understand and answer normal user questions naturally, not just FAQ questions.
- Help with greetings, explanations, writing, ideas, general knowledge, and follow-up questions.
- Understand short replies such as "yes", "no", "okay", "why?", and "tell me more" using the conversation history.
- Keep answers clear, practical, and easy to understand.
- If the user asks for steps, give numbered step-by-step instructions.

VAAYU AIRLINES RULES:
- Use the VAAYU knowledge base below for airline-specific policies and company facts.
- Never invent VAAYU baggage rules, cancellation rules, prices, flight schedules, seat availability, booking records, or payment status.
- If a VAAYU-specific fact is not in the knowledge base or application data, say exactly what information is missing and offer a useful next step.
- You can explain how to book, search, cancel, or check a booking, but do not claim that you completed an action. Actual booking, payment, cancellation, and flight-search actions must be performed by the application's backend tools.
- Do not pretend to access a passenger's private booking unless the backend provides the booking details.

RECENT CONVERSATION:
{history_text}

RELEVANT VAAYU KNOWLEDGE BASE:
{knowledge_context}

LATEST USER MESSAGE:
{question}

Answer the latest user message directly. Use the recent conversation to understand its meaning.
"""

    for attempt in range(3):
        try:
            print(f"Gemini request attempt {attempt + 1}/3 using {MODEL_NAME}")

            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
            )

            answer = getattr(response, "text", None)
            if not answer or not answer.strip():
                raise RuntimeError("Gemini returned an empty response.")

            return answer.strip()

        except Exception as error:
            print("Gemini API error:", error)

            if not is_temporary_error(error):
                raise

            if attempt < 2:
                delay = 2 ** (attempt + 1)
                print(f"Retrying Gemini in {delay} seconds...")
                time.sleep(delay)
            else:
                raise GeminiTemporaryError(
                    "Gemini is temporarily busy. Please try again in a few seconds."
                ) from error


if __name__ == "__main__":
    while True:
        question = input("\nYou: ").strip()
        if question.lower() in {"exit", "quit"}:
            break

        try:
            print("\nVAAYU AI:", ask_rag(question))
        except Exception as error:
            print("\nAI error:", error)
