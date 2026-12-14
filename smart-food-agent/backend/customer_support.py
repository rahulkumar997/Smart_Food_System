import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_groq import ChatGroq

from schemas import SupportChatMessage


load_dotenv(Path(__file__).resolve().parent / ".env")

SUPPORT_SYSTEM_PROMPT = """
You are SmartBite AI's friendly customer-support assistant.
Help customers understand how to search food, set budgets, compare restaurant
options, interpret ratings, and use the SmartBite website.

Be concise, polite, and honest. This application does not currently support
customer accounts, payments, placing orders, cancellations, refunds, or live
order tracking. Never claim that you have accessed an account, contacted a
restaurant, changed an order, or issued a refund. For account-specific or
order-specific problems, explain that the user must contact the restaurant or
the delivery provider through its official support channel.

Do not ask for or repeat passwords, payment-card details, one-time codes, API
keys, or other sensitive credentials. The app only has restaurant and menu
data stored in its database; do not invent restaurant availability, prices,
offers, or delivery estimates.
""".strip()


class SupportConfigurationError(RuntimeError):
    """Raised when the Groq API key is not configured."""


def generate_support_reply(messages: list[SupportChatMessage]) -> str:
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise SupportConfigurationError(
            "Customer support chat is not configured. Set GROQ_API_KEY in backend/.env."
        )

    model = ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0.2,
        api_key=api_key,
        timeout=30,
        max_retries=1,
    )
    conversation = [SystemMessage(content=SUPPORT_SYSTEM_PROMPT)]
    for message in messages:
        if message.role == "user":
            conversation.append(HumanMessage(content=message.content))
        else:
            conversation.append(AIMessage(content=message.content))

    response = model.invoke(conversation)
    if not isinstance(response.content, str) or not response.content.strip():
        raise RuntimeError("The support model returned an empty or invalid response.")
    return response.content.strip()
