import os, json, re
from datapizza.agents import Agent
from datapizza.clients.openai import OpenAIClient
from dotenv import load_dotenv

load_dotenv()

def _extract_json(text: str) -> dict | None:
    """Estrae e parse-a un oggetto JSON anche se è in ```json ... ``` o con testo extra."""
    if not isinstance(text, str):
        return None
    raw = text.strip()

    # 1) Rimuovi recinzioni ```...``` se presenti (con o senza lingua)
    if raw.startswith("```"):
        raw = re.sub(r"^```[\w-]*\s*", "", raw, flags=re.DOTALL)
        raw = re.sub(r"\s*```$", "", raw, flags=re.DOTALL)

    # 2) Se rimane testo intorno, prendi la prima graffa bilanciata
    m = re.search(r"\{.*\}", raw, flags=re.DOTALL)
    candidate = m.group(0) if m else raw

    # 3) Tenta il parse
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        return None


class ExpenseClassifierAgent:
    """AI Agent per classificare spese utente con Datapizza."""

    def __init__(self):
        client = OpenAIClient(api_key=os.getenv("OPENAI_API_KEY"))
        self.agent = Agent(
            name="expense_classifier",
            client=client,
            system_prompt=(
                "Sei un assistente che classifica spese utente. "
                "RITORNA SOLO un JSON valido, senza testo extra né blocchi Markdown. "
                '\"descrizione\": \"...\", \"categoria\": \"...\", \"importo\": <numero>, '
                '\"merchant\": \"...\", \"confidence\": <numero tra 0 e 1>}. '
                "Usa il punto come separatore decimale (es. 14.5)."
            ),
        )

    def classify(self, text: str) -> dict:
        """Esegue la classificazione del testo."""
        result = self.agent.run(f"Testo: {text}")
        parsed = _extract_json(result.text)
        if isinstance(parsed, dict):
            return parsed
        return {"errore": "output non JSON", "raw": result.text}
