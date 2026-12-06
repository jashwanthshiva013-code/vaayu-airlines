from rag.search import search
from dotenv import load_dotenv
from google import genai
import os

load_dotenv()
# Create Gemini client
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


def ask_rag(question):

    # Search the knowledge base
    results = search(question)

    # Combine relevant chunks
    context = ""

    for result in results:
        context += f"\nSource: {result['filename']}\n"
        context += result["content"]
        context += "\n"

    # Create prompt for Gemini
    prompt = f"""
You are an airline customer support assistant.

Answer the user's question using only the information provided
in the knowledge base below.

If the information is not available in the knowledge base,
say that you do not have enough information.

Knowledge Base:
{context}

User Question:
{question}

Give a clear and simple answer.
"""

    # Ask Gemini
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )

    return response.text


if __name__ == "__main__":

    question = input("Ask a question: ")

    answer = ask_rag(question)

    print("\nAI Assistant:")
    print(answer)