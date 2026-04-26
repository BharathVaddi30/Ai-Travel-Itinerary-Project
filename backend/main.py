# main.py
import os
import json
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sse_starlette.sse import EventSourceResponse

from models.schemas import TripRequest
from agents.orchestrator import Orchestrator

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY not set in .env")

app = FastAPI(title="Travel Itinerary API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "ok", "agents": ["HotelAgent", "ActivityAgent", "FlightAgent", "BudgetAgent", "PlannerAgent"]}


@app.post("/api/itinerary/generate")
async def generate_itinerary(req: TripRequest):
    """
    SSE endpoint — streams agent events in real-time as agents think and call tools.
    Frontend listens with EventSource and renders progress live.
    """
    if not req.destination or not req.budget or not req.duration:
        raise HTTPException(status_code=400, detail="destination, budget, duration are required")

    orchestrator = Orchestrator(groq_api_key=GROQ_API_KEY)

    async def event_stream():
        async for event in orchestrator.generate(req):
            yield {"data": json.dumps(event)}

    return EventSourceResponse(event_stream())
