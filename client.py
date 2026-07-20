import os

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None


api_key = os.getenv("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")
client = OpenAI(api_key = api_key) 


def ask_ai(question):
    if not question or not question.strip():
        return "Please ask me something."

    if OpenAI is None:
        return "OpenAI package is not installed. Please install it with python -m pip install openai."

    if client is None:
        return "OpenAI API key is not set. Please set OPENAI_API_KEY."

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are Jack, a helpful voice AI assistant. "
                        "Give clear, short, easy-to-speak answers."
                    ),
                },
                {
                    "role": "user",
                    "content": question,
                },
            ],
        )

        return response.choices[0].message.content.strip()

    except Exception as exc:
        message = str(exc)

        if "insufficient_quota" in message.lower() or "quota" in message.lower():
            return "OpenAI quota is exhausted. Please check your billing or usage limits."

        if "401" in message or "invalid api key" in message.lower() or "unauthorized" in message.lower():
            return "OpenAI API key is invalid or unauthorized."

        return f"OpenAI error: {message}"