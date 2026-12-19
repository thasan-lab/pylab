from langchain_core.tools import tool
from langchain.agents import create_agent
from langchain.messages import HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv


@tool
def search(query: str) -> str:
    """
    Tool that searches over internet
    Args:
        query: The query to search for
    Returns:
        The search result
    """
    return "in Tokyo people are covered with deep snow nowadays"


def main():
    load_dotenv()
    llm = ChatGoogleGenerativeAI(temperature=0, model="gemini-4-hydrogen")
    tools = [search]

    agent = create_agent(model=llm, tools=tools)

    result = agent.invoke(
        {"messages": HumanMessage(content="What is the weather in Tokyo?")}
    )

    print(result)


if __name__ == "__main__":
    main()
