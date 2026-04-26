# AI Travel Itinerary Planner — Complete Code Study Guide

This document explains **every file, every section, and every key line of code** in the project — what it does and why it was written that way.

---

## Project Structure Overview

```
travel-itinerary/
├── backend/
│   ├── main.py                  ← FastAPI app entry point
│   ├── requirements.txt         ← Python dependencies
│   ├── .env                     ← Secret keys (not committed to git)
│   ├── models/
│   │   └── schemas.py           ← Data shapes (what the API accepts/returns)
│   ├── agents/
│   │   ├── base_agent.py        ← The shared ReAct loop all agents use
│   │   ├── hotel_agent.py       ← Searches hotels
│   │   ├── activity_agent.py    ← Searches activities/experiences
│   │   ├── flight_agent.py      ← Searches flights
│   │   ├── budget_agent.py      ← Calculates budget split
│   │   ├── planner_agent.py     ← Synthesises everything into an itinerary
│   │   └── orchestrator.py      ← Coordinates all agents, streams events
│   └── tools/
│       └── mcp_tools.py         ← HTTP calls to external travel APIs
└── frontend/
    ├── index.html               ← HTML shell, loads fonts
    ├── vite.config.js           ← Dev server config and API proxy
    ├── package.json             ← Frontend dependencies
    └── src/
        ├── main.jsx             ← React entry point
        ├── index.css            ← Global styles and design tokens
        ├── App.jsx              ← Main app component, state, SSE reader
        └── components/
            ├── TripForm.jsx     ← The input form
            ├── DayCard.jsx      ← Expandable card for each itinerary day
            ├── BudgetChart.jsx  ← Visual budget breakdown bars
            └── AgentStatus.jsx  ← Live agent activity feed (kept but hidden)
```

---

# BACKEND

---

## `backend/requirements.txt`

This file lists all Python packages the project depends on. Running `pip install -r requirements.txt` installs all of them.

```
fastapi==0.115.12      ← The web framework. Handles HTTP routing, request parsing, SSE.
uvicorn[standard]==0.34.2  ← ASGI server that actually runs FastAPI. [standard] includes extras
                              like websocket support and fast HTTP parsing via httptools.
groq==0.15.0           ← Official Groq SDK. Lets us call the Groq LLM (llama-3.3-70b-versatile)
                          to power all agents.
httpx==0.28.1          ← Async HTTP client. Used to make HTTP calls to MCP servers (Tripadvisor etc).
python-dotenv==1.1.0   ← Reads GROQ_API_KEY from the .env file into os.environ.
pydantic==2.11.4       ← Data validation library. Defines and validates the shape of API requests.
sse-starlette==2.3.3   ← Adds Server-Sent Events (SSE) support to FastAPI/Starlette.
asyncio-throttle==1.0.2 ← Rate limiter for async code (available for future use).
```

**Why these specific packages?** FastAPI + uvicorn is the standard modern Python async web stack. Groq was chosen over OpenAI because it's ~10x faster and free. httpx was chosen over requests because it supports async/await natively.

---

## `backend/.env`

```
GROQ_API_KEY=gsk_xxxxxxxxxxxx
```

**What it does:** Stores the secret API key for Groq. This file is loaded by `python-dotenv` at startup. It is never committed to git — it stays only on your machine.

**Why a .env file?** If the key were hardcoded in Python files, anyone who sees your code could use your account. The .env pattern separates secrets from code.

---

## `backend/models/schemas.py`

This file defines all the **data shapes** used by the API — what it accepts as input and what it returns. It uses Pydantic, which automatically validates that the data matches the shape.

```python
from pydantic import BaseModel, Field
from typing import Optional, List, Any
```
- `BaseModel` — base class for all Pydantic models. Any class that extends it gets automatic validation.
- `Optional` — means a field can be None (not required).
- `List` — a typed list, e.g. `List[str]` means a list of strings.
- `Any` — can be any Python type (used when shape is flexible).

```python
class TripRequest(BaseModel):
    destination: str          ← Required. Where the user wants to go.
    budget: float             ← Required. Total money available.
    duration: int             ← Required. Number of days.
    currency: str = "USD"     ← Optional. Defaults to USD if not provided.
    origin: str = "New York"  ← Optional. Where the user is flying from.
    start_date: Optional[str] = None   ← Optional travel date in YYYY-MM-DD format.
    preferences: Optional[str] = None  ← Free text like "vegetarian, no touristy spots".
```
This is the shape of the POST body sent by the frontend form. FastAPI uses this class to automatically reject invalid requests (e.g. missing destination) before they even reach the agent code.

```python
class AgentEvent(BaseModel):
    agent: str      ← Which agent sent this event (e.g. "HotelAgent").
    status: str     ← What kind of event: thinking | tool_call | tool_result | done | error
    message: str    ← Human-readable description.
    data: Optional[Any] = None   ← Only present on "done" events — carries the result.
```
This is the shape of every SSE event streamed to the frontend.

The remaining models (`HotelOption`, `ActivityOption`, `FlightOption`, `DayActivity`, `DayPlan`, `Itinerary`, `ItineraryResponse`) define the detailed shape of what the LLM is expected to produce. They are mostly used as documentation — the actual enforcement happens inside the agent prompts.

---

## `backend/main.py`

This is the **entry point** of the entire backend. It creates the FastAPI app and defines the two HTTP endpoints.

```python
import os
import json
from dotenv import load_dotenv
```
- `os` — standard Python library for reading environment variables.
- `json` — for serialising Python dicts to JSON strings (used in SSE).
- `load_dotenv` — reads the `.env` file and puts variables into `os.environ`.

```python
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sse_starlette.sse import EventSourceResponse
```
- `FastAPI` — the main app class.
- `HTTPException` — raises HTTP errors (e.g. 400 Bad Request) with a message.
- `CORSMiddleware` — CORS policy. Without it, the browser would block requests from `localhost:5173` to `localhost:8000` because they are on different ports.
- `EventSourceResponse` — wraps an async generator and sends its output as SSE.

```python
from models.schemas import TripRequest
from agents.orchestrator import Orchestrator
```
- `TripRequest` — the Pydantic model that validates the request body.
- `Orchestrator` — the class that runs all five agents.

```python
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY not set in .env")
```
- `load_dotenv()` — reads `.env` file before doing anything else.
- `os.getenv()` — reads the key from environment variables.
- The `if not` check crashes the server immediately at startup if the key is missing, rather than failing silently later on a user request.

```python
app = FastAPI(title="Travel Itinerary API", version="1.0.0")
```
Creates the FastAPI application instance. The `title` and `version` appear in automatically generated API docs at `/docs`.

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)
```
Allows the frontend (running on port 5173) to make requests to this backend (port 8000). Without this, browsers enforce the Same-Origin Policy and block cross-port requests. `allow_methods=["*"]` allows GET, POST, etc. `allow_headers=["*"]` allows all request headers.

```python
@app.get("/health")
async def health():
    return {"status": "ok", "agents": [...]}
```
A simple health check endpoint. Used to verify the server is running. Returns 200 OK with a list of agent names.

```python
@app.post("/api/itinerary/generate")
async def generate_itinerary(req: TripRequest):
```
The main endpoint. `@app.post` means it handles HTTP POST requests. FastAPI automatically reads the JSON body and validates it against `TripRequest`. If validation fails, FastAPI returns a 422 error automatically — no manual checking needed.

```python
    if not req.destination or not req.budget or not req.duration:
        raise HTTPException(status_code=400, detail="destination, budget, duration are required")
```
Extra guard beyond Pydantic validation. Raises a 400 Bad Request if the critical fields are empty strings.

```python
    orchestrator = Orchestrator(groq_api_key=GROQ_API_KEY)
```
Creates a new Orchestrator instance for every request. This is intentional — each request gets its own independent pipeline.

```python
    async def event_stream():
        async for event in orchestrator.generate(req):
            yield {"data": json.dumps(event)}
```
Defines an inner async generator. It iterates over events from the orchestrator and yields them as SSE `data:` frames. `json.dumps(event)` converts the Python dict to a JSON string for the browser.

```python
    return EventSourceResponse(event_stream())
```
Wraps the generator in an SSE response. The HTTP connection stays open; every time the generator yields, a new `data:` line is sent to the client in real time.

---

## `backend/agents/base_agent.py`

This is the **most important file in the backend**. It implements the ReAct (Reason + Act) loop that all agents use.

```python
from abc import ABC, abstractmethod
```
ABC = Abstract Base Class. `@abstractmethod` means subclasses MUST implement that method or they will crash at instantiation. This enforces that every agent defines its own `system_prompt` and `tools`.

```python
class BaseAgent(ABC):
    name: str = "BaseAgent"
    model: str = "llama-3.3-70b-versatile"   ← The Groq LLM model all agents use.
    max_iterations: int = 6                   ← Safety limit on the ReAct loop.
```
`llama-3.3-70b-versatile` was chosen because it supports function/tool calling (necessary for ReAct), it's very capable, and it's available on Groq's free tier.

```python
    @property
    @abstractmethod
    def system_prompt(self) -> str: ...

    @property
    @abstractmethod
    def tools(self) -> list: ...
```
These are "abstract properties" — they define slots that subclasses must fill in. The `system_prompt` tells the LLM its role and what to return. `tools` is the list of functions the LLM is allowed to call.

```python
    async def run(self, user_message: str) -> AsyncGenerator[dict, None]:
```
The ReAct loop. It's an `async` function because it makes async HTTP calls to Groq. It's an `AsyncGenerator` because it streams events.

```python
        messages = [{"role": "user", "content": user_message}]
```
Starts the conversation history with the user's task.

```python
        for iteration in range(self.max_iterations):
```
Loop runs up to 6 times. Each iteration is one round of: ask LLM → maybe call a tool → feed result back. This prevents infinite loops.

```python
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "system", "content": self.system_prompt}] + messages,
                tools=self.tools if self.tools else None,
                tool_choice="auto" if self.tools else None,
                temperature=0.3,
                max_tokens=2048,
            )
```
- `system_prompt` is prepended every call. It always tells the LLM its role.
- `tools` lists available functions. `tool_choice="auto"` means the LLM decides whether to call a tool or return a text answer.
- `temperature=0.3` — low temperature = more deterministic, less random. Good for tool-calling agents which need precise JSON.
- `max_tokens=2048` — limits how long the response can be.

```python
            messages.append({
                "role": "assistant",
                "content": msg.content or "",
                **({...tool_calls...} if msg.tool_calls else {}),
            })
```
Appends the LLM's response to the conversation history. This is how the LLM "remembers" what it already said — the entire history is sent each time.

```python
            if msg.tool_calls:
                for tc in msg.tool_calls:
                    tool_name = tc.function.name
                    tool_args = json.loads(tc.function.arguments)

                    yield {"type": "tool_call", "tool": tool_name, "args": tool_args}
                    result = await execute_tool(tool_name, tool_args)
                    yield {"type": "tool_result", "tool": tool_name, "result": result}

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps(result),
                    })
                continue  ← Go back to top of loop with updated history
```
When the LLM decides to call a tool: extract the name and arguments, run the actual tool, yield both the call and result as events, append the result to history, then loop again. The `continue` forces another LLM call with the tool result in context.

```python
            if msg.content:
                # Try to parse JSON from the text answer
                try:
                    result = json.loads(msg.content)
                except json.JSONDecodeError:
                    # Strip markdown fences (```json...```) and retry
                    ...
                yield {"type": "done", "result": result}
                return
```
When the LLM returns a text answer (no tool call), try to parse it as JSON. LLMs sometimes wrap JSON in markdown code fences — the strip logic removes those. Then yield a "done" event with the parsed result and exit.

```python
        yield {"type": "error", "message": "Agent reached max iterations without completing."}
```
If the loop hits 6 iterations without finishing, yield an error. This prevents hanging requests.

---

## `backend/agents/hotel_agent.py`

```python
class HotelAgent(BaseAgent):
    name = "HotelAgent"

    @property
    def system_prompt(self):
        return """You are a hotel research specialist...
        Search hotels, pick TOP 3 best value options.
        Return ONLY a JSON array."""
```
The system prompt defines the role. "Return ONLY a JSON array" is critical — without explicit instructions, LLMs add explanatory text which breaks JSON parsing.

```python
    @property
    def tools(self):
        return [t for t in TOOL_DEFINITIONS if t["function"]["name"] == "search_hotels"]
```
Filters the global tool list to only expose `search_hotels`. This is important — the LLM cannot call tools it hasn't been given. Giving each agent only relevant tools prevents mistakes (e.g. the hotel agent accidentally calling a budget tool).

---

## `backend/agents/activity_agent.py`

Same pattern as HotelAgent. Differences:
- Uses `search_activities` tool (Viator MCP)
- Asks for 6 activities covering different categories (culture, food, adventure, relaxation, sightseeing) — variety prevents repetitive itineraries
- Has a fallback: "If no activities found, return curated suggestions based on the destination" — handles MCP failures gracefully

---

## `backend/agents/flight_agent.py`

Same pattern. Uses `search_flights` tool (lastminute.com MCP). Returns best 3 options (cheapest, best value, most convenient) — three distinct criteria because different users prioritise differently.

---

## `backend/agents/budget_agent.py`

Same pattern. Uses `calculate_budget` tool (a local function — no external API). The system prompt tells the LLM to adjust the split for destination cost-of-living (Tokyo is more expensive than Bangkok). All amounts must sum to the total budget — the LLM enforces this constraint.

---

## `backend/agents/planner_agent.py`

This agent is different from the others — it does **not** use the ReAct loop or tools. It makes a single direct LLM call to synthesise all collected data into the final itinerary.

```python
    def _build_prompts(self, ..., compact=False):
        acts_per_day = 3 if duration <= 5 else 2
```
**Why this matters:** The Groq model has a maximum output of 8192 tokens. A full 7-day itinerary with 3 activities, 3 meals, and accommodation per day can exceed this, causing the model to stop mid-generation and return fewer days. By reducing to 2 activities/day for longer trips, we fit within the token budget.

```python
        system_prompt = f"""...
        CRITICAL RULE: The "days" array MUST contain EXACTLY {duration} objects...
        YOU MUST NOT STOP EARLY...
        """
```
The rule is repeated 3 times in different parts of the prompt. LLMs follow emphatic instructions better. Without this, the model sometimes returns 5 days when asked for 7.

```python
        hotel_sample   = hotels[:3]
        activity_sample = activities[:min(duration * acts_per_day, 18)]
        flight_sample  = flights[:2]
```
Truncates the data before sending it. Sending all raw data (sometimes 20+ hotels) wastes tokens on input, leaving fewer tokens for output. Only the top few items are needed.

```python
    async def _call_groq(self, system_prompt, user_prompt):
        response = await self.client.chat.completions.create(
            ...
            temperature=0.4,          ← Lower than base agents (0.3) but higher than 0 for creativity
            max_tokens=8192,          ← Maximum possible output
            response_format={"type": "json_object"},  ← Forces valid JSON output
        )
```
`response_format={"type": "json_object"}` is a special Groq/OpenAI feature that guarantees the response is parseable JSON. Without it, LLMs sometimes output "Here is your itinerary: ```json...```" which breaks parsing.

```python
    async def run(self, ...):
        # Pass 1: normal detail
        ...
        days_returned = len(result.get("days", []))
        if days_returned >= duration:
            yield {"type": "done", "result": result}
            return

        # Pass 2: compact retry
        sys_p2, usr_p2 = self._build_prompts(..., compact=True)
        ...
```
**Two-pass retry strategy:** If Pass 1 returns fewer days than requested (token limit hit), automatically retry with compact mode (shorter descriptions, simplified meal format). If Pass 2 also fails, fall back to the Pass 1 partial result rather than showing an error. This makes the agent resilient.

---

## `backend/agents/orchestrator.py`

The master coordinator. Runs all five agents in the right order and streams events.

```python
def _default_date(offset_days: int = 0) -> str:
    return (date.today() + timedelta(days=offset_days)).isoformat()
```
Calculates a default travel date 14 days from today if the user didn't provide one. `.isoformat()` formats as "YYYY-MM-DD" which the MCP APIs expect.

```python
async def run_agent_with_events(agent, user_message, event_prefix):
    events = []
    result = None
    async for event in agent.run(user_message):
        event["agent"] = agent.name
        events.append(event)
        if event["type"] == "done":
            result = event.get("result", [])
    return events, result
```
Wrapper that collects all events from an agent into a list and extracts the final result. Returns both. This is needed because Phase 1 runs agents concurrently — we can't stream events from 4 parallel agents without them interleaving confusingly. Instead we collect them all, then stream in order after.

```python
results = await asyncio.gather(hotel_task, activity_task, flight_task, budget_task)
```
`asyncio.gather()` is the key line. It runs all four tasks **at the same time**. Without this, they would run one after another (~40s each × 4 = ~2.5 minutes). With gather, they all run simultaneously and finish in the time of the slowest one (~10 seconds).

```python
hotels           = hotels or []
activities       = activities or []
budget_breakdown = budget_breakdown or {
    "flights": req.budget * 0.28, ...
}
```
Fallback values. If any agent returned None (e.g. MCP server was down), use sensible defaults. The PlannerAgent can still generate an itinerary from AI knowledge even without real data.

```python
async for event in planner.run(...):
    event["agent"] = "PlannerAgent"
    yield event
    if event["type"] == "done":
        itinerary = event.get("result")
```
Phase 2 is done differently from Phase 1 — events are yielded immediately as they come in rather than collected first. This is because the planner is sequential (must run after Phase 1 completes) and there's only one agent, so no interleaving problem.

```python
def _event(agent, status, message, data=None):
    return {"agent": agent, "status": status, "message": message, **({...} if data else {})}
```
Helper function that creates a properly structured event dict. The `**({...} if data else {})` pattern adds the `data` key only when data is not None — keeps events clean.

---

## `backend/tools/mcp_tools.py`

This file handles all communication with external travel APIs using the MCP (Model Context Protocol) standard.

```python
MCP_SERVERS = {
    "tripadvisor": "https://production.ai-mcp-extensibility-prd.tamg.cloud/...",
    "viator":      "https://exp-app-mcp.prod.ep.viator.com/mcp",
    "lastminute":  "https://mcp.lastminute.com/mcp",
}
```
The URLs of the three external MCP-compatible APIs. MCP is a standardised JSON-RPC interface that lets AI agents call external services in a consistent way.

```python
async def call_mcp_tool(server_key, tool_name, arguments):
    payload = {
        "jsonrpc": "2.0",           ← JSON-RPC version. Required by the protocol.
        "id": str(uuid.uuid4()),    ← Unique ID for this request. Allows matching responses.
        "method": "tools/call",     ← MCP standard method name.
        "params": {"name": tool_name, "arguments": arguments},
    }
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream"  ← Some MCP servers respond as SSE.
    }
```
MCP uses JSON-RPC 2.0 format. Every call uses the same structure — only `tool_name` and `arguments` change. This is the whole point of MCP as a standard: you learn the format once, and it works with any MCP-compatible API.

```python
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.post(url, json=payload, headers=headers)
        data = resp.json()
        content = data.get("result", {}).get("content", [])
        if content and content[0].get("type") == "text":
            return json.loads(content[0]["text"])
```
The MCP response wraps results in `result.content[0].text`. The actual data is a JSON string inside that text field. `json.loads()` parses it into a Python dict.

```python
    except Exception as e:
        print(f"[MCP] {server_key}/{tool_name} error: {e}")
    return None
```
If anything fails (network error, API down, invalid response), print the error and return None. Callers check for None and use fallback data. This makes the whole system fault-tolerant.

```python
def tool_calculate_budget(budget: float, duration: int) -> dict:
    return {
        "flights":       round(budget * 0.28, 2),   ← 28% of budget for flights
        "accommodation": round(budget * 0.30, 2),   ← 30% for hotels
        "food":          round(budget * 0.18, 2),   ← 18% for food
        "activities":    round(budget * 0.14, 2),   ← 14% for activities
        "transport":     round(budget * 0.06, 2),   ← 6% for local transport
        "misc":          round(budget * 0.04, 2),   ← 4% for miscellaneous
        "per_day_approx": round(budget / duration, 2),
    }
```
Travel industry standard budget allocation percentages. These are starting estimates — the BudgetAgent's LLM adjusts them based on destination cost of living. `round(..., 2)` keeps values to 2 decimal places.

```python
TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "search_hotels",
            "description": "Search available hotels at destination via Tripadvisor.",
            "parameters": {
                "type": "object",
                "properties": {
                    "destination": {"type": "string"},
                    ...
                },
                "required": ["destination", "check_in", "check_out", "max_price"],
            },
        },
    },
    ...
]
```
This is the OpenAI/Groq function-calling format. The LLM reads these definitions to understand what tools exist and what arguments they need. `"required"` tells the LLM which arguments it must provide. If a required argument is missing, the LLM will ask for it rather than guessing.

```python
async def execute_tool(name: str, args: dict) -> Any:
    if name == "search_hotels":
        return await tool_search_hotels(**args)
    elif name == "search_activities":
        return await tool_search_activities(**args)
    ...
```
Dispatcher function. When the LLM decides to call a tool by name, this maps the name to the actual Python function and calls it with the provided arguments (`**args` unpacks the dict into keyword arguments).

---

# FRONTEND

---

## `frontend/index.html`

```html
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet" />
```
Loads the Inter font from Google Fonts. `wght@300;400;500;600;700` loads five font weights (light through bold). `display=swap` makes text visible immediately using a system fallback font while Inter loads, then swaps in — prevents invisible text.

---

## `frontend/vite.config.js`

```javascript
export default defineConfig({
  plugins: [react()],        ← Enables JSX parsing and React Fast Refresh (hot reload).
  server: {
    port: 5173,              ← Dev server runs on this port.
    proxy: {
      '/api': 'http://localhost:8000',  ← Any request to /api is forwarded to the backend.
    },
  },
})
```
The proxy is critical. Without it, a request from the browser to `/api/itinerary/generate` would fail because the browser is on port 5173 and the backend is on 8000. The proxy makes the frontend server act as a middleman, avoiding CORS issues during development.

---

## `frontend/src/main.jsx`

```javascript
import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')).render(<App />)
```
The absolute entry point of the React app. `createRoot` mounts the React app inside the `<div id="root">` in index.html. `index.css` is imported here so global styles apply to everything.

---

## `frontend/src/index.css`

```css
:root {
  --ink:    #1a1208;    ← Very dark brown-black. Used for text, dark backgrounds.
  --sand:   #f5f0e8;    ← Warm off-white. Main page background.
  --sand2:  #ede6d6;    ← Slightly darker sand. Used for cards, inputs, subtle sections.
  --gold:   #c8963e;    ← Warm gold. Used for accents, the budget total, borders.
  --gold-lt:#e8bf7a;    ← Light gold. Used for text on dark backgrounds.
  --sage:   #5a7a5a;    ← Muted green. Used sparingly for success indicators.
  --terra:  #b85c38;    ← Terracotta. Used for error messages.
  --sky:    #3a6b8a;    ← Muted blue. Used for insider tip indicators.
  --white:  #fdfaf5;    ← Warm white (not pure white). Used for card backgrounds.
  --muted:  #7a6e5e;    ← Mid-brown. Used for secondary text.
  --border: #d8cfc0;    ← Warm grey. Used for all borders.
  --radius: 12px;       ← Standard border-radius applied to all cards.
  --shadow: 0 4px 24px rgba(26,18,8,.10);   ← Subtle shadow for depth.
}
```
Design tokens. By defining colours as CSS variables (custom properties), changing the colour palette means editing one place instead of hundreds of inline styles. The warm sand/gold palette was chosen to evoke travel and warmth.

```css
@keyframes fadeUp {
  from { opacity: 0; transform: translateY(16px); }
  to   { opacity: 1; transform: translateY(0); }
}
.fade-up { animation: fadeUp .5s ease both; }
```
The `.fade-up` class animates elements from slightly below with fade-in. Applied to day cards and sidebar sections when the itinerary loads, making the result feel alive rather than static.

```css
@keyframes pulse {
  0%,100% { opacity: 1; } 50% { opacity: .4; }
}
@keyframes spin { to { transform: rotate(360deg); } }
```
`pulse` creates the breathing dot used in the loading state. `spin` rotates loading icons (used in agent activity feed).

---

## `frontend/src/App.jsx`

The main component. Manages all application state and handles the SSE stream.

```javascript
const [loading, setLoading]     = useState(false)   ← True while waiting for itinerary.
const [itinerary, setItinerary] = useState(null)    ← The final itinerary JSON.
const [meta, setMeta]           = useState(null)    ← Metadata (currency, budget, dates).
const [error, setError]         = useState(null)    ← Error message if something failed.
const esRef = useRef(null)
```
`useState` creates reactive state variables. When set, React re-renders the component. `useRef` holds a mutable value that doesn't trigger re-renders — used to keep a reference to the SSE connection so it can be cancelled.

```javascript
useEffect(() => () => esRef.current?.close(), [])
```
Cleanup function. When the component unmounts (user navigates away), any open SSE connection is closed. The `?.` optional chaining prevents errors if `esRef.current` is null.

```javascript
const resp = await fetch(`${API_BASE}/itinerary/generate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(formData),
})
```
Sends the form data to the backend. `Content-Type: application/json` tells the server to parse the body as JSON. `JSON.stringify` converts the JavaScript object to a JSON string.

```javascript
const reader = resp.body.getReader()
const decoder = new TextDecoder()
let buffer = ''
```
SSE is read as a streaming byte stream. `getReader()` gives a reader object that returns chunks as `Uint8Array`. `TextDecoder` converts bytes to string. `buffer` accumulates incomplete lines across chunk boundaries.

```javascript
const processChunk = (chunk) => {
    buffer += chunk
    const lines = buffer.split('\n')
    buffer = lines.pop()   ← Keeps the last (potentially incomplete) line
```
SSE data arrives as: `data: {"agent":"HotelAgent",...}\n\n`. We split by newline to get individual lines. The last element of `split('\n')` is everything after the last newline — potentially an incomplete line. We save it in buffer and prepend it to the next chunk.

```javascript
    for (const line of lines) {
        if (line.startsWith('data: ')) {
            const raw = line.slice(6).trim()  ← Strips the "data: " prefix
            const event = JSON.parse(raw)

            if (event.status === 'complete' && event.data) {
                setItinerary(event.data.itinerary)
                setMeta(event.data.meta)
                setLoading(false)
            } else if (event.status === 'error') {
                setError(event.message)
                setLoading(false)
            }
        }
    }
```
Parses each SSE line. Only the `complete` event carries the final itinerary. `error` events show the error message. Other events (thinking, tool_call, etc.) are silently ignored — they were previously used to drive the activity feed.

---

## `frontend/src/components/TripForm.jsx`

```javascript
const [form, setForm] = useState({
    destination: '', budget: '', duration: '', currency: 'USD',
    origin: '', start_date: '', preferences: '',
})
const set = (k, v) => setForm(f => ({ ...f, [k]: v }))
```
Single state object for all form fields. The `set` helper uses `...f` (spread) to copy all existing fields, then `[k]: v` overrides only the changed field using computed property names. This is cleaner than one `useState` per field.

```javascript
onSubmit({ ...form, budget: parseFloat(form.budget), duration: parseInt(form.duration) })
```
Forms give string values; the backend expects numbers. `parseFloat` and `parseInt` convert the strings. The spread `...form` copies all other fields unchanged.

---

## `frontend/src/components/DayCard.jsx`

```javascript
const [open, setOpen] = useState(index === 0)
```
First day card (index 0) starts expanded. All others start collapsed. This gives users immediate context (arrival day) without overwhelming them.

```javascript
const TYPE_COLORS = {
    sightseeing: '#3a6b8a', culture: '#5a7a5a', food: '#c8963e',
    adventure: '#b85c38', relaxation: '#6a5acd', transport: '#7a8a6a',
}
```
Maps activity type to a colour. Used for the coloured dot on the timeline and the type badge. Gives immediate visual differentiation between activity types.

```javascript
{i < day.activities.length - 1 && (
    <div style={{ width: 1, flex: 1, background: 'var(--border)', marginTop: 4 }} />
)}
```
The vertical line connecting activity dots — creates a timeline effect. Only drawn between activities (not after the last one) using the index condition.

---

## `frontend/src/components/BudgetChart.jsx`

```javascript
const pct = total ? Math.round((amt / total) * 100) : 0
```
Calculates what percentage of the total budget this category is. The `total ?` guard prevents division by zero if total is 0 or undefined.

```javascript
<div style={{ width: `${pct}%`, transition: 'width .8s ease' }} />
```
The filled bar. Width is a CSS percentage. The transition makes bars animate from 0 to their final width when the chart first appears.

---

## `frontend/src/components/AgentStatus.jsx`

This component displays the live agent event feed. It is imported but no longer rendered in the current UI (removed to keep the interface clean). The code is kept in case you want to re-enable it.

```javascript
const AGENT_COLORS = {
    HotelAgent:    { bg: 'var(--sand2)', accent: '#444', label: 'Hotel' },
    ...
}
```
Maps each agent name to display properties. Used to style each agent's badge in the feed.

```javascript
const visible = events.slice(-12)
```
Only shows the last 12 events to prevent the feed from growing infinitely tall.

---

## How It All Connects — Request Flow

```
User fills form → TripForm.jsx → App.jsx handleSubmit()
    │
    ▼
POST /api/itinerary/generate   (Vite proxy → FastAPI)
    │
    ▼
main.py generate_itinerary()  validates TripRequest
    │
    ▼
Orchestrator.generate()
    │
    ├─ Phase 1 (parallel via asyncio.gather):
    │   ├─ HotelAgent.run()    → base_agent ReAct loop → search_hotels MCP → Tripadvisor
    │   ├─ ActivityAgent.run() → base_agent ReAct loop → search_activities MCP → Viator
    │   ├─ FlightAgent.run()   → base_agent ReAct loop → search_flights MCP → lastminute.com
    │   └─ BudgetAgent.run()   → base_agent ReAct loop → calculate_budget (local)
    │
    └─ Phase 2 (sequential):
        └─ PlannerAgent.run()  → single Groq call with all data → JSON itinerary
    │
    ▼
SSE stream → App.jsx processChunk() → setItinerary()
    │
    ▼
React re-renders → DayCard, BudgetChart displayed
```
