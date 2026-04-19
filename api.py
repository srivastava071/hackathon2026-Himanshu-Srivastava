from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import os

from data_loader import TICKETS
from agent import process_ticket

app = FastAPI(title="ShopWave Autonomous Agent API")

# Ensure static folder exists
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
if not os.path.exists(STATIC_DIR):
    os.makedirs(STATIC_DIR)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/")
async def serve_index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))

@app.get("/api/tickets")
async def get_tickets():
    """Return all tickets with a simplified view for the frontend list"""
    return TICKETS

@app.post("/api/process/{ticket_id}")
async def process_single_ticket(ticket_id: str):
    """Processes a single ticket iteratively with ReAct loop."""
    ticket = next((t for t in TICKETS if t["ticket_id"] == ticket_id), None)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
        
    try:
        # ReAct agent evaluation
        result = await process_ticket(ticket)
        return result.model_dump()
    except Exception as e:
        # In case of explicit Python failure during evaluation
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    # Make sure to run in .venv
    uvicorn.run("api:app", host="127.0.0.1", port=8000, reload=True)
