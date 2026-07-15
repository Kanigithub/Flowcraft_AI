import os
from dotenv import load_dotenv
from openai import AzureOpenAI

load_dotenv()

client = AzureOpenAI(
    api_key=os.getenv("DIAL_API_KEY", ""),
    api_version=os.getenv("DIAL_API_VERSION", "2025-04-01-preview"),
    azure_endpoint=os.getenv("DIAL_ENDPOINT", "https://ai-proxy.lab.epam.com"),
)

DEPLOYMENT = os.getenv("DIAL_DEPLOYMENT", "gpt-5-mini-2025-08-07")

if not os.getenv("DIAL_API_KEY"):
    raise RuntimeError("Missing DIAL_API_KEY in .env")

def run_llm(agent: str, system_prompt: str, user_prompt: str) -> str:
    # IMPORTANT: do NOT pass temperature for this model (only default=1 supported)
    resp = client.chat.completions.create(
        model=DEPLOYMENT,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    return resp.choices[0].message.content