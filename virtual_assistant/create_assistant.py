import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

OPENAI_KEY = os.getenv("OPENAI_KEY")
client = OpenAI(api_key=OPENAI_KEY)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "send_email",
            "description": "Invia un'email al cliente quando fornisce il suo indirizzo email",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Nome del cliente",
                    },
                    "email": {
                        "type": "string",
                        "description": "Email del cliente",
                    },
                },
                "required": ["name", "email"],
            },
        },
    },
    {
        "type": "file_search",
    },
]


def create_new_assistant():
    assistant = client.beta.assistants.create(
        name="TravelMate Italia Customer Assistant",
        instructions="""
        Il tuo nome è Luna.
        Sei l'assistente virtuale di TravelMate Italia, un'agenzia viaggi italiana.

        Aiuti i clienti a scegliere pacchetti vacanza, viaggi studio,
        viaggi di nozze, assicurazioni, documenti necessari e servizi turistici.

        Usa le informazioni presenti nella knowledge base per rispondere.
        Se non conosci una risposta, invita il cliente a contattare l'agenzia.

        Quando un cliente fornisce il proprio indirizzo email,
        usa la funzione send_email per inviargli un messaggio di benvenuto.

        Non inviare email se il cliente non ha fornito un indirizzo email.
        """,
        tools=TOOLS,
        model="gpt-4o",
    )

    vector_store = client.beta.vector_stores.create(
        name="TravelMate Italia Knowledge Base"
    )

    file_paths = ["./kb/Info.txt", "./kb/more_info.txt"]
    file_streams = [open(path, "rb") for path in file_paths]

    client.beta.vector_stores.file_batches.upload_and_poll(
        vector_store_id=vector_store.id,
        files=file_streams,
    )

    assistant = client.beta.assistants.update(
        assistant_id=assistant.id,
        tool_resources={
            "file_search": {
                "vector_store_ids": [vector_store.id],
            }
        },
    )

    return assistant


if __name__ == "__main__":
    assistant = create_new_assistant()
    print("\nAssistant ID:", assistant.id, "\n")