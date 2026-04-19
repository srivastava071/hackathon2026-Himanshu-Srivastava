# ShopWave Autonomous Support Resolution Agent

This is an autonomous agent built for the Ksolves En(AI)bling Hackathon 2026. The agent independently processes incoming customer support tickets by planning, calling tools, recovering from mocked failures, and executing actions like refunds and escalations.

## 🎥 Demo Video

Watch the live demo here:  
[https://your-google-drive-link](https://drive.google.com/file/d/1HYWnHINOPl3Fohw5HVOZlb-7OL8gxU-h/view?usp=sharing)

Project Live Link:
https://hackathon2026-himanshu-srivastava.onrender.com/


**Features:**
✅ **Functional Agent**: Runnable `api.py` with a basic web dashboard for monitoring.
✅ **Architecture Diagram**: See `architecture.md` for the system topology.
✅ **Failure Mode Analysis**: See `failure_modes.md` for error handling documentation.
✅ **Demo Run**: Processes support tickets automatically.

## Tech Stack
* **Python 3.x**
* **openai**: For the Groq LLaMA ReAct engine.
* **asyncio**: For fully concurrent agentic execution of tickets.
* **pydantic**: For strict typed schema validation.
* **python-dotenv**: For environment variable management.

## Setup Instructions

1. **Clone the repository:**
   ```bash
   git clone <your-repo-url>
   cd <your-repo-directory>
   ```

2. **Set up Virtual Environment:**
   Run the following to initialize a clean Python environment and install dependencies:
   ```bash
   python -m venv .venv
   
   # For Windows:
   .\.venv\Scripts\activate
   
   # For Mac/Linux:
   source .venv/bin/activate
   
   pip install openai python-dotenv pydantic fastapi uvicorn
   ```

3. **Configure API Key:**
   - Create a file named `.env` in the root of the project.
   - Add your Groq API key:
     ```env
     GROQ_API_KEY="your_actual_api_key_here"
     ```

## How to Run the Web Dashboard

Execute the server with:
```bash
python api.py
```

Then open your browser to **http://127.0.0.1:8000**.
Click the "Run Batch Processing" button to watch the autonomous agent visually process the queue concurrently.

## Key Features Implemented:
- **Retry Logic**: Tools can timeout; the agent loop tracks attempts and backs off dynamically.
- **Dead-Letter Queue (DLQ)**: Unhandled exceptions isolate to the specific ticket and are logged to a DLQ instead of crashing the batch process.
- **Confidence Calibration**: The model returns a 1-100 `confidence_score` for decisions.
- **Schema Validation**: Agent I/O uses typed `pydantic` schemas.
- **Audit Logging**: All actions and states are recorded for explainability.

- 
