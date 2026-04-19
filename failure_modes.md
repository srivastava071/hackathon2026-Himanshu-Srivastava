# Failure Mode Analysis

The ShopWave Support Resolution Agent is built for resilience. Below are three documented failure modes and how the system responds.

## 1. Tool Dependency Mock Failure (Timeout or Malformed Data)

**Scenario**: 
The agent attempts to call `get_order(order_id="123")`, but the external service hangs and returns a timeout error.

**System Response**:
1. The `@simulate_failure` decorator randomly injects simulated network errors.
2. The agent loop catches exceptions, increments a failure counter, and returns the error string to the prompt context.
3. The agent reads the error ("Timeout") and retries the tool call up to the configured limit.
4. If failures exceed `MAX_RETRIES_PER_TOOL` (default: 3), the loop returns a hard stop error, prompting the agent to escalate the ticket rather than trying endlessly.

## 2. Unsafe Action Execution Without Eligibility Checking

**Scenario**: 
The agent attempts to call `issue_refund(order_id="123", amount=100.0)` without establishing if the customer's order is eligible.

**System Response**:
1. The `TicketToolbox` class maintains state per ticket.
2. When `issue_refund` is invoked, it checks `self.refund_eligibility_cache.get(order_id)`.
3. If the cache is empty, the function returns an error: `"error": "Refund eligibility was not verified."`
4. The agent receives this validation error and retries with the correct prerequisite function (`check_refund_eligibility`).

## 3. Loop Limit & System Failures

**Scenario**: 
The loop fails to converge to a final decision within limits, fails to format JSON correctly, or encounters an unexpected network exception.

**System Response**:
1. **Iteration Limit**: The `while` loop has a `MAX_ITERATIONS = 8` cutoff. If no `<FINAL_DECISION>` is reached, it terminates the loop, marking the ticket as "Escalated".
2. **Dead-Letter Handling**: In `main.py`, each ticket is processed within an isolated `try/except` block. If an unhandled exception occurs, the ticket is marked as `"status": "failed"` and logged to `dead_letter_queue.json`, allowing the rest of the batch to complete unaffected.
