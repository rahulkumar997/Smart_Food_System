import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_groq import ChatGroq
from langchain.agents import create_agent


BACKEND_DIR = Path(__file__).resolve().parent
load_dotenv(BACKEND_DIR / ".env")


async def main():
    client = MultiServerMCPClient({
        "smart_food": {
            "transport": "stdio",
            "command": sys.executable,
            "args": [str(BACKEND_DIR / "mcp_server.py")],
            "cwd": str(BACKEND_DIR),
        }
    })

    tools = await client.get_tools()

    print("Available MCP tools:")
    for tool in tools:
        print(tool.name)

    if not os.getenv("GROQ_API_KEY"):
        raise RuntimeError(
            "MCP connected successfully, but GROQ_API_KEY is missing from "
            "backend/.env. Add a Groq API key to run the AI agent."
        )

    model = ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0
    )

    agent = create_agent(
        model=model,
        tools=tools
    )

    response = await agent.ainvoke({
        "messages": [
            {
                "role": "user",
                "content": "Find restaurants in Kolkata"
            }
        ]
    })

    print(response["messages"][-1].content)


if __name__ == "__main__":
    asyncio.run(main())
