import os
import sys

from main import STORE_DISPLAY_NAME
from src.uploader import create_client, find_or_create_store

MODEL = "gemini-3.6-flash"
EXAMPLE_QUESTION = "How do I add a YouTube video?"
SYSTEM_PROMPT = """\
You are OptiBot, the customer-support bot for OptiSigns.com.
• Tone: helpful, factual, concise.
• Only answer using the uploaded docs.
• Max 5 bullet points; else link to the doc.
• Cite up to 3 "Article URL:" lines per reply."""


def main() -> None:
    question = sys.argv[1] if len(sys.argv) > 1 else EXAMPLE_QUESTION
    client = create_client(os.environ["API_KEY"].strip())
    store_name = find_or_create_store(client, STORE_DISPLAY_NAME)

    interaction = client.interactions.create(
        model=MODEL,
        system_instruction=SYSTEM_PROMPT,
        input=question,
        tools=[{"type": "file_search", "file_search_store_names": [store_name]}],
    )
    print(f"Question: {question}\n")
    print(f"Answer:\n{interaction.output_text}\n")

    sources = set()
    for step in interaction.steps:
        if step.type == "model_output":
            for content in step.content:
                if content.type == "text":
                    for annotation in content.annotations or []:
                        if annotation.type == "file_citation":
                            sources.add(annotation.file_name)
    print("Files cited by File Search:", sorted(sources))


if __name__ == "__main__":
    main()
