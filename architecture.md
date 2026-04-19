# ShopWave Autonomous Support Resolution Agent

## Architecture Overview

This agent is built as a custom concurrent asynchronous ReAct (Reason + Act) Engine in Python using the `openai` SDK with Groq's fast LLM (`llama-3.3-70b-versatile` model).

```mermaid
graph LR
    classDef data fill:#e8f5e9,stroke:#388e3c,stroke-width:2px,color:#000,rx:5px,ry:5px;
    classDef comp fill:#f3e5f5,stroke:#8e24aa,stroke-width:2px,color:#000,rx:5px,ry:5px;
    classDef engine fill:#e1f5fe,stroke:#0288d1,stroke-width:2px,color:#000,rx:5px,ry:5px;
    classDef tool fill:#fff3e0,stroke:#f57c00,stroke-width:2px,color:#000,rx:5px,ry:5px;
    classDef endNode fill:#ffebee,stroke:#d32f2f,stroke-width:2px,color:#000,rx:5px,ry:5px;
    classDef decision fill:#fff9c4,stroke:#fbc02d,stroke-width:2px,color:#000;

    subgraph Inputs ["1. Data Loading"]
        direction TB
        A[("Mock Data<br/>JSON Files")]:::data -->|Loaded by| B["data_loader.py"]:::comp
        B --> C["TicketToolbox<br/>(tools.py)"]:::tool
    end

    subgraph Entry ["2. Task Runner (main.py)"]
        direction TB
        D[("tickets.json")]:::data --> E("asyncio.gather"):::comp
    end

    E -->|Spawns| F

    subgraph ReAct ["3. ReAct Engine (agent.py)"]
        direction LR
        F("Process Ticket"):::engine --> G{"Iteration<br/>Limit?"}:::decision
        G -->|No| H["Call Groq API<br/>(Prompt + Memory)"]:::engine
        H --> I{"Output<br/>Type?"}:::decision
        
        I -->|TOOL_CALL| J["Execute Tool"]:::tool
        J --> K{"Success?"}:::decision
        K -->|Yes| L["Append Audit Log"]:::engine
        K -->|No| M["Retry Logic"]:::engine
        M --> L
        L --> G

        I -->|FINAL_DECISION| N["Structured JSON"]:::comp
        G -->|Timeout| P["Force Escalation"]:::endNode
    end
    
    C -.->|State & Cache| J

    N --> Q
    P --> R
    
    subgraph Outputs ["4. Output Stores"]
        direction TB
        Q[("resolution_results.json")]:::data
        R[("dead_letter_queue.json")]:::endNode
    end
```

## Core Components

1. **Agent Loop (ReAct implementation)**: A custom while-loop is used instead of frameworks like LangChain to provide direct control over retry logic, prompt construction, and output validation (`<TOOL_CALL>` / `<FINAL_DECISION>`).
2. **Stateful Tools**: Tools are methods on a `TicketToolbox` instance, keeping state localized to the current ticket. For example, `check_refund_eligibility` caches results to prevent `issue_refund` from executing without prior validation.
3. **Dead-Letter Handling**: Unhandled exceptions during ticket processing are caught and written to `dead_letter_queue.json`. This prevents individual ticket failures from halting the entire asynchronous batch.
