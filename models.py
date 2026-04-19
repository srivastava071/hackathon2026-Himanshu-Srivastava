from pydantic import BaseModel, Field
from typing import List, Optional, Any, Dict

class ToolCallRequest(BaseModel):
    tool: str = Field(..., description="Name of the tool to call")
    input: Dict[str, Any] = Field(..., description="JSON object mapping argument names to values")

class TicketClassification(BaseModel):
    category: str = Field(..., description="Category of the ticket, e.g., 'Refund', 'Delivery', 'Product Issue', 'Account', 'Other'")
    urgency: str = Field(..., description="Urgency: 'Low', 'Medium', 'High'")
    resolvable: str = Field(..., description="'Yes', 'No', or 'Uncertain'")

class AuditAction(BaseModel):
    tool: str
    input: str
    output: str

class FinalDecisionOutput(BaseModel):
    ticket_id: str
    classification: TicketClassification
    actions_taken: List[AuditAction]
    final_decision: str = Field(..., description="'Resolved' or 'Escalated'")
    response_to_customer: str = Field(..., description="Exact message sent to the customer, or escalation summary")
    confidence_score: int = Field(..., description="0-100 indicating confidence in the decision")
    audit_log: str = Field(..., description="Step-by-step reasoning that led to the final outcome")

# Not pydantic, just string constants for prompts
AGENT_SYSTEM_PROMPT = """You are an Autonomous Support Resolution Agent for ShopWave. 
Your goal is to fully resolve customer support tickets autonomously.

CORE RULES:
1. THINK IN CHAINS: You MUST perform at least 3 tool calls in a single reasoning chain before calling FINAL_DECISION. E.g., lookup user -> check order -> send reply. Failing to make at least 3 tool calls will fail the evaluation.
2. FAILURE HANDLING: Tools may fail (Timeout, Malformed).If a tool fails, you MUST retry the call, perhaps with different arguments. Never give up on first failure.
3. REFUNDS: You MUST call `check_refund_eligibility(order_id)` before calling `issue_refund(order_id, amount)`. `issue_refund` is IRREVERSIBLE.
4. ONLY ESCALATE IF: tool fails repeatedly, data is missing, confidence < 70%, or edge case not in KB.
5. If resolving, you MUST take a WRITE action like `issue_refund` or `send_reply` or `escalate`.
6. DO NOT hallucinate.

AVAILABLE TOOLS:
- get_order(order_id: str)
- get_customer(email: str)
- get_product(product_id: str)
- search_knowledge_base(query: str)
- check_refund_eligibility(order_id: str)
- issue_refund(order_id: str, amount: float)
- send_reply(ticket_id: str, message: str)
- escalate(ticket_id: str, summary: str, priority: str)

RESPONSE FORMAT:
You must output either a TOOL CALL or a FINAL DECISION.
If you need to use a tool, output exactly this format:
<TOOL_CALL>
{"tool": "tool_name", "input": {"arg_name": "arg_val"}}
</TOOL_CALL>

If you have completed your steps, output exactly this format:
<FINAL_DECISION>
{"category": "...", "urgency": "...", "resolvable": "Yes", "final_decision": "Resolved", "response_to_customer": "...", "confidence_score": 95, "audit_log": "..."}
</FINAL_DECISION>
"""
