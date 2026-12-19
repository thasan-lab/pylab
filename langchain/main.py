import os

from dotenv import load_dotenv
from langchain_core.prompts import PromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_ollama import ChatOllama


def get_llm():
    provider = os.environ.get("LLM_PROVIDER", "gemini").lower()

    if provider == "gemini":
        return ChatGoogleGenerativeAI(temperature=0, model="gemini-2.5-flash")

    if provider == "ollama":
        return ChatOllama(temperature=0, model="gemma3:4b")

    raise ValueError(
        f"Unknown LLM_PROVIDER: {provider!r} (expected 'ollama' or 'gemini')"
    )


def main():
    load_dotenv()
    print("Hello from langchain!")

    # 1) Plain Python variable holding the actual text
    person_bio = (
        "Elon Reeve Musk (born June 28, 1971, in Pretoria, South Africa) is a "
        "business magnate and investor. He is the founder, CEO, and chief engineer "
        "of SpaceX; CEO and product architect of Tesla, Inc.; owner, chairman, and "
        "CTO of X (formerly Twitter); founder of the Boring Company and xAI; "
        "co-founder of Neuralink and OpenAI; and president of the Musk Foundation. "
        "He holds citizenship in South Africa, Canada, and the United States, and "
        "is widely regarded as one of the wealthiest individuals in the world."
    )

    # 2) Template text. {bio_text} is a placeholder that gets filled in later.
    summary_template = """
    Create using the {bio_text}
    1. A short summary
    2. two interesting fact about them
    """

    # 3) Tell PromptTemplate which placeholder names exist in the template.
    prompt = PromptTemplate(input_variables=["bio_text"], template=summary_template)

    # 4) Map placeholder name -> Python value.
    #    Key "bio_text" must match {bio_text} in the template;
    #    value person_bio is the Python variable from step 1.
    template_inputs = {"bio_text": person_bio}

    llm = get_llm()
    chain = prompt | llm
    response = chain.invoke(input=template_inputs)

    print(response.content)


if __name__ == "__main__":
    main()
