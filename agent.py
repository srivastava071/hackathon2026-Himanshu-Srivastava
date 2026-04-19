import os
import json
import re
import asyncio
from typing import Dict, Any, List
from dotenv import load_dotenv

from models import AGENT_SYSTEM_PROMPT, FinalDecisionOutput, AuditAction, TicketClassification
from tools import TicketToolbox, ToolError

load_dotenv()

from openai import AsyncOpenAI
try:
    import google.generativeai as genai

    if os.getenv("GEMINI_API_KEY"):
        genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

    GEMINI_AVAILABLE = True

except ImportError:
    print("Gemini not installed, skipping...")
    GEMINI_AVAILABLE = False
    
# 🔥 Global limiter (VERY IMPORTANT)
RATE_LIMIT_SEMAPHORE = asyncio.Semaphore(2)


groq_client = None
if os.getenv("GROQ_API_KEY"):
    groq_client = AsyncOpenAI(api_key=os.getenv("GROQ_API_KEY"), base_url="https://api.groq.com/openai/v1")

MAX_ITERATIONS = 6 # Safety break for infinite loops
MAX_RETRIES_PER_TOOL = 3



import google.generativeai as genai

# Configure Gemini
if os.getenv("GEMINI_API_KEY"):
    genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

async def _call_llm(messages):
    prompt = "\n".join([m["content"] for m in messages])

    async with RATE_LIMIT_SEMAPHORE:   # 🔥 ADD THIS

        # 🔥 1. TRY GROQ FIRST
        if groq_client:
            try:
                print("Using Groq...")
                response = await groq_client.chat.completions.create(
                    model="llama-3.1-8b-instant",
                    messages=messages,
                    temperature=0.0,
                    max_tokens=200
                )
                return response.choices[0].message.content

            except Exception:
                print("Groq failed → switching to Gemini")

        # 🔥 2. GEMINI
        if GEMINI_AVAILABLE:
            try:
                print("Using Gemini...")
                model = genai.GenerativeModel("gemini-1.5-flash")

                response = await asyncio.to_thread(
                    model.generate_content, prompt
                )

                return response.text

            except Exception:
                print("Gemini failed → switching to OpenRouter")

        # 🔥 3. OPENROUTER
        try:
            print("Using OpenRouter...")
            openrouter_client = AsyncOpenAI(
                api_key=os.getenv("OPENROUTER_API_KEY"),
                base_url="https://openrouter.ai/api/v1"
            )

            response = await openrouter_client.chat.completions.create(
                model="mistralai/mistral-7b-instruct",
                messages=messages
            )

            return response.choices[0].message.content

        except Exception:
            raise Exception("All LLM providers failed")

async def process_ticket(ticket_data: Dict[str, Any]) -> FinalDecisionOutput:
    """
    Main ReAct loop that processes a single ticket.
    """
    ticket_id = ticket_data.get("ticket_id", "UNKNOWN")
    toolbox = TicketToolbox(ticket_id)
    
    history: List[Dict[str, str]] = []
    
    ticket_json_str = json.dumps(ticket_data)
    user_prompt = f"New Support Ticket:\n{ticket_json_str}\n\nPlease begin reasoning and take actions. Use tools as needed."
    
    audit_trail: List[AuditAction] = []
    failed_attempts_count = 0

    for iteration in range(MAX_ITERATIONS):
        print(f"[Ticket {ticket_id}] Iteration {iteration}")
        messages = [
            {"role": "system", "content": AGENT_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt}
        ] + history
        
        try:
            response_text = await _call_llm(messages)
        except Exception as e:
            await asyncio.sleep(2)
            history.append({
                "role": "user",
                "content": f"System Error calling LLMs: {str(e)}. Try again."
            })

            await asyncio.sleep(0.5)  # 🔥 prevent rapid retry
            continue

        history.append({"role": "assistant", "content": response_text})

        # TOOL CALL
        tool_call_match = re.search(r"<TOOL_CALL>(.*?)</TOOL_CALL>", response_text, re.DOTALL)
        if tool_call_match:
            try:
                js_str = tool_call_match.group(1).strip()
                if js_str.startswith("```json"): js_str = js_str[7:]
                if js_str.startswith("```"): js_str = js_str[3:]
                if js_str.endswith("```"): js_str = js_str[:-3]
                
                tool_req = json.loads(js_str.strip())
                tool_name = tool_req.get("tool")
                tool_input = tool_req.get("input", {})

                try:
                    tool_result = await execute_tool_async(toolbox, tool_name, tool_input)
                    result_str = json.dumps(tool_result)  # 🔥 compact (saves tokens)
                    failed_attempts_count = 0
                except Exception as e:
                    failed_attempts_count += 1
                    result_str = json.dumps({
                        "error": str(e),
                        "note": "Retry tool call if timeout/malformed"
                    })
                    if failed_attempts_count >= MAX_RETRIES_PER_TOOL:
                        result_str = json.dumps({
                            "error": "Max retries reached. Change approach or Escalate."
                        })

                audit_trail.append(AuditAction(
                    tool=tool_name,
                    input=json.dumps(tool_input),
                    output=result_str
                ))

                history.append({
                    "role": "user",
                    "content": f"Tool '{tool_name}' result:\n{result_str}"
                })

                await asyncio.sleep(0.5)  # 🔥 KEY FIX
                continue

            except json.JSONDecodeError:
                history.append({
                    "role": "user",
                    "content": "Error: Invalid TOOL_CALL JSON."
                })

                await asyncio.sleep(0.5)
                continue

        # FINAL DECISION
        final_decision_match = re.search(r"<FINAL_DECISION>(.*?)</FINAL_DECISION>", response_text, re.DOTALL)
        if final_decision_match:
            try:
                js_str = final_decision_match.group(1).strip()
                if js_str.startswith("```json"): js_str = js_str[7:]
                if js_str.startswith("```"): js_str = js_str[3:]
                if js_str.endswith("```"): js_str = js_str[:-3]

                data = json.loads(js_str.strip())

                return FinalDecisionOutput(
                    ticket_id=ticket_id,
                    classification=TicketClassification(
                        category=data.get("category", "Other"),
                        urgency=data.get("urgency", "Medium"),
                        resolvable=data.get("resolvable", "Uncertain")
                    ),
                    actions_taken=audit_trail,
                    final_decision=data.get("final_decision", "Escalated"),
                    response_to_customer=data.get("response_to_customer", ""),
                    confidence_score=data.get("confidence_score", 50),
                    audit_log=data.get("audit_log", "")
                )

            except json.JSONDecodeError:
                history.append({
                    "role": "user",
                    "content": "Error: Invalid FINAL_DECISION JSON."
                })

                await asyncio.sleep(0.5)
                continue

        # INVALID RESPONSE
        history.append({
            "role": "user",
            "content": "Error: Respond ONLY with <TOOL_CALL> or <FINAL_DECISION>"
        })

        await asyncio.sleep(0.5)  # 🔥 prevents spam loop

    # FALLBACK
    return FinalDecisionOutput(
        ticket_id=ticket_id,
        classification=TicketClassification(
            category="Unknown",
            urgency="High",
            resolvable="No"
        ),
        actions_taken=audit_trail,
        final_decision="Escalated",
        response_to_customer="",
        confidence_score=0,
        audit_log="Max iterations reached → auto escalated."
    )


async def execute_tool_async(toolbox: TicketToolbox, tool_name: str, kwargs: dict) -> Any:
    func = getattr(toolbox, tool_name, None)
    if not func:
         return {"error": f"Tool '{tool_name}' does not exist."}
    
    if asyncio.iscoroutinefunction(func):
         return await func(**kwargs)
    else:
         return func(**kwargs)
