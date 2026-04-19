import asyncio
import json
import os
from data_loader import TICKETS
from agent import process_ticket
from models import FinalDecisionOutput
import traceback

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), 'output')

async def run_all_tickets():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"Loaded {len(TICKETS)} tickets. Starting parallel processing...")

    # Limit concurrency to avoid API rate limits
    sem = asyncio.Semaphore(4)

    async def _safe_process(ticket_data):
        async with sem:
            print(f"Start processing {ticket_data['ticket_id']}...")
            try:
                result: FinalDecisionOutput = await process_ticket(ticket_data)
                print(f"Finished {ticket_data['ticket_id']} -> {result.final_decision}")
                return {"ticket_id": ticket_data['ticket_id'], "status": "success", "data": result.model_dump()}
            except Exception as e:
                # Dead letter capture
                print(f"CRITICAL FAILURE on {ticket_data['ticket_id']}: {e}")
                
                 # Log to dead-letter queue schema instead of letting the task crash
                return {
                    "ticket_id": ticket_data['ticket_id'], 
                    "status": "failed", 
                    "error": str(e),
                    "traceback": traceback.format_exc()
                }

    tasks = [_safe_process(t) for t in TICKETS]
    results = await asyncio.gather(*tasks)

    successful_results = []
    dead_letters = []

    for r in results:
        if r["status"] == "success":
            successful_results.append(r["data"])
        else:
            dead_letters.append(r)

    # Save outputs to root for submission
    with open(os.path.join(os.path.dirname(__file__), 'audit_log.json'), 'w', encoding='utf-8') as f:
        json.dump(successful_results, f, indent=2)

    with open(os.path.join(os.path.dirname(__file__), 'dead_letter_queue.json'), 'w', encoding='utf-8') as f:
        json.dump(dead_letters, f, indent=2)

    print(f"\nProcessing Complete.")
    print(f"Successfully processed: {len(successful_results)}")
    print(f"Failed (Dead letters): {len(dead_letters)}")
    print(f"Results saved to audit_log.json")

if __name__ == "__main__":
    asyncio.run(run_all_tickets())
