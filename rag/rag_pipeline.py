
from rag.search import search
from dotenv import load_dotenv
from google import genai
import os
import time
import re


load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise RuntimeError(
        "GEMINI_API_KEY is missing. Check your .env file."
    )

client = genai.Client(
    api_key=GEMINI_API_KEY
)


class GeminiTemporaryError(Exception):
    pass


def is_temporary_error(error):

    error_code = getattr(error, "code", None)
    error_status = str(
        getattr(error, "status", "")
    ).upper()

    error_message = str(error).upper()

    temporary_codes = {
        408, 429, 500, 502, 503, 504
    }

    if error_code in temporary_codes:
        return True

    if str(error_code) in {
        str(code) for code in temporary_codes
    }:
        return True

    if error_status in {
        "UNAVAILABLE",
        "RESOURCE_EXHAUSTED",
        "INTERNAL",
        "DEADLINE_EXCEEDED"
    }:
        return True

    temporary_keywords = [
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
        "TIMED OUT"
    ]

    return any(
        keyword in error_message
        for keyword in temporary_keywords
    )


def ask_rag(question):

    if not question or not question.strip():
        return "Please enter a question."

    try:

        results = search(question)

        context = ""

        for result in results:

            context += (
                f"\nSource: {result['filename']}\n"
            )

            context += result["content"]
            context += "\n"

        prompt = f"""
You are an airline customer support assistant.

Answer the user's question using only the
information provided in the knowledge base.

If the information is not available in the
knowledge base, say that you do not have
enough information.

Knowledge Base:
{context}

User Question:
{question}

Give a clear and simple answer.
"""

    except Exception as error:

        print("Knowledge base search error:", error)
        raise

    for attempt in range(3):

        try:

            print(
                f"Gemini request attempt "
                f"{attempt + 1}/3"
            )

            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt
            )

            if not response or not response.text:

                raise RuntimeError(
                    "Gemini returned an empty response."
                )

            return response.text.strip()

        except Exception as error:

            print("Gemini API error:", error)

            if not is_temporary_error(error):

                raise

            if attempt < 2:

                delay = 2 ** (attempt + 1)

                print(
                    f"Retrying Gemini in {delay} seconds..."
                )

                time.sleep(delay)

            else:

                raise GeminiTemporaryError(
                    "Gemini is temporarily unavailable. "
                    "Please try again shortly."
                ) from error


if __name__ == "__main__":

    question = input("Ask a question: ")

    try:

        answer = ask_rag(question)

        print("\nAI Assistant:")
        print(answer)

    except GeminiTemporaryError as error:

        print("\nTemporary AI service error:")
        print(error)

    except Exception as error:

        print("\nApplication error:")
        print(error)
