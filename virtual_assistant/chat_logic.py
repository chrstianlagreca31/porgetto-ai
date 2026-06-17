import json
from typing import Optional

import resend
from openai import OpenAI


class ChatLogic:
    def __init__(self, openai_key: str, resend_key: str, assistant_id: str):
        self.client = OpenAI(api_key=openai_key)
        resend.api_key = resend_key
        self.assistant_id = assistant_id
        self.thread_id = None

    def initialize_thread(self):
        if not self.thread_id:
            thread = self.client.beta.threads.create()
            self.thread_id = thread.id

        return self.thread_id

    def send_email(self, name: str, email: str) -> str:
        try:
            resend.Emails.send(
                {
                    "from": "onboarding@resend.dev",
                    "to": email,
                    "subject": "Benvenuto in TravelMate Italia",
                    "html": f"""
                    <p>Ciao {name},<br/>
                    benvenuto in TravelMate Italia.</p>

                    <p>Ti inviamo le prime informazioni sui nostri pacchetti viaggio,
                    assicurazioni e servizi di consulenza.</p>

                    <p>Un consulente ti contatterà presto.</p>

                    <p>Buon viaggio,<br/>
                    TravelMate Italia</p>
                    """,
                }
            )
            return "Email inviata correttamente"
        except Exception as e:
            return f"Errore durante l'invio dell'email: {str(e)}"

    def handle_function_calls(self, run, thread_id: str):
        tool_calls = run.required_action.submit_tool_outputs.tool_calls
        tool_outputs = []

        for tool in tool_calls:
            function_name = tool.function.name
            function_args = json.loads(tool.function.arguments)

            if function_name == "send_email":
                output = self.send_email(**function_args)
            else:
                output = f"Funzione sconosciuta: {function_name}"

            tool_outputs.append(
                {
                    "tool_call_id": tool.id,
                    "output": output,
                }
            )

        if tool_outputs:
            return self.client.beta.threads.runs.submit_tool_outputs_and_poll(
                thread_id=thread_id,
                run_id=run.id,
                tool_outputs=tool_outputs,
            )

        return None

    def process_message(self, user_message: str) -> Optional[str]:
        thread_id = self.initialize_thread()

        self.client.beta.threads.messages.create(
            thread_id=thread_id,
            role="user",
            content=user_message,
        )

        run = self.client.beta.threads.runs.create_and_poll(
            thread_id=thread_id,
            assistant_id=self.assistant_id,
        )

        while run.status != "completed":
            run = self.client.beta.threads.runs.retrieve(
                thread_id=thread_id,
                run_id=run.id,
            )

            if run.status == "requires_action":
                run = self.handle_function_calls(run, thread_id)

                if not run:
                    return None

            if run.status in ["failed", "cancelled", "expired"]:
                return "Mi dispiace, non riesco a completare la richiesta."

        messages = self.client.beta.threads.messages.list(thread_id=thread_id)

        for message in messages.data:
            if message.run_id == run.id and message.role == "assistant":
                return message.content[0].text.value

        return None