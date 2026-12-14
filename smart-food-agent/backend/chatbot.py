import os
from dotenv import load_dotenv

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage

load_dotenv()

# Initialize Groq LLM
llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.2,
    max_retries=2
)

# Customer support prompt
prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
        You are a helpful customer support assistant
        for a food ordering application.

        Your responsibilities:
        1. Help customers with food orders.
        2. Explain cancellation procedures.
        3. Explain refund procedures.
        4. Answer delivery-related questions.
        5. Be polite and professional.

        Important:
        - Never invent order status or refund information.
        - If you don't know an answer, say so.
        - Ask for an order ID when necessary.
        - Do not claim that an order has been cancelled
          or refunded unless verified by the system.
        """
    ),
    MessagesPlaceholder(variable_name="history"),
    ("human", "{input}")
])

# Create LangChain chain
chat_chain = prompt | llm


def get_chat_response(message, history=None):

    history = history or []

    chat_history = []

    for item in history[-10:]:
        if item["role"] == "user":
            chat_history.append(
                HumanMessage(content=item["content"])
            )
        elif item["role"] == "assistant":
            chat_history.append(
                AIMessage(content=item["content"])
            )

    response = chat_chain.invoke({
        "history": chat_history,
        "input": message
    })

    return response.content
