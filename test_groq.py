import asyncio, os
from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv()
groq_client = AsyncOpenAI(api_key=os.getenv("GROQ_API_KEY"), base_url="https://api.groq.com/openai/v1")

async def test():
    from models import AGENT_SYSTEM_PROMPT
    messages = [
        {"role": "system", "content": AGENT_SYSTEM_PROMPT},
        {"role": "user", "content": 'New Support Ticket:\n{"ticket_id": "TKT-001", "subject": "Refund", "body": "I want a refund"}\n\nPlease begin reasoning and take actions. Use tools as needed.'}
    ]
    resp = await groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        temperature=0.0
    )
    print("GROQ OUTPUT:", repr(resp.choices[0].message.content))

asyncio.run(test())
