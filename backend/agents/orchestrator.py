# agents/orchestrator.py
# The master coordinator. Runs all agents in optimal order,
# streams progress events via SSE, and assembles the final itinerary.

import asyncio
import json
from datetime import date, timedelta
from typing import AsyncGenerator
from groq import AsyncGroq

from agents.hotel_agent import HotelAgent
from agents.activity_agent import ActivityAgent
from agents.flight_agent import FlightAgent
from agents.budget_agent import BudgetAgent
from agents.planner_agent import PlannerAgent
from models.schemas import TripRequest


def _default_date(offset_days: int = 0) -> str:
    return (date.today() + timedelta(days=offset_days)).isoformat()


async def run_agent_with_events(
    agent,
    user_message: str,
    event_prefix: str,
) -> tuple[AsyncGenerator, list]:
    """Run a ReAct agent and collect all events + final result."""
    events = []
    result = None
    async for event in agent.run(user_message):
        event["agent"] = agent.name
        events.append(event)
        if event["type"] == "done":
            result = event.get("result", [])
    return events, result


class Orchestrator:
    """
    Coordinates the full agentic pipeline:

    Phase 1 (parallel): HotelAgent + ActivityAgent + FlightAgent + BudgetAgent
    Phase 2 (sequential): PlannerAgent synthesises everything into an itinerary

    Yields SSE-ready dicts throughout.
    """

    def __init__(self, groq_api_key: str):
        self.groq = AsyncGroq(api_key=groq_api_key)

    async def generate(self, req: TripRequest) -> AsyncGenerator[dict, None]:
        start_date = req.start_date or _default_date(14)
        end_date = _default_date(14 + req.duration) if not req.start_date else (
            date.fromisoformat(req.start_date) + timedelta(days=req.duration)
        ).isoformat()

        # ── Announce start ──────────────────────────────────────────────────
        yield _event("orchestrator", "start",
                      f"Starting 4 agents for {req.destination} ({req.duration}d, ${req.budget})")

        # ── Phase 1: Run data agents in PARALLEL ───────────────────────────
        yield _event("orchestrator", "phase",
                      "Phase 1: Launching Hotel, Activity, Flight & Budget agents in parallel…")

        hotel_task    = run_agent_with_events(
            HotelAgent(self.groq),
            f"Search hotels in {req.destination} from {start_date} to {end_date}. "
            f"Max price per night: ${req.budget * 0.30 / req.duration:.0f}",
            "hotel"
        )
        activity_task = run_agent_with_events(
            ActivityAgent(self.groq),
            f"Search activities and experiences in {req.destination}.",
            "activity"
        )
        flight_task   = run_agent_with_events(
            FlightAgent(self.groq),
            f"Search flights from {req.origin} to {req.destination} on {start_date}.",
            "flight"
        )
        budget_task   = run_agent_with_events(
            BudgetAgent(self.groq),
            f"Calculate budget split for {req.destination}, ${req.budget} total, {req.duration} days.",
            "budget"
        )

        # Run all four concurrently
        results = await asyncio.gather(hotel_task, activity_task, flight_task, budget_task)
        (hotel_evts, hotels), (act_evts, activities), (flight_evts, flights), (budget_evts, budget_breakdown) = results

        # Stream all collected agent events
        for evt in hotel_evts + act_evts + flight_evts + budget_evts:
            yield evt

        # Fallbacks if agents returned None
        hotels           = hotels or []
        activities       = activities or []
        flights          = flights or []
        budget_breakdown = budget_breakdown or {
            "flights": req.budget * 0.28, "accommodation": req.budget * 0.30,
            "food": req.budget * 0.18,    "activities": req.budget * 0.14,
            "transport": req.budget * 0.06, "misc": req.budget * 0.04,
            "per_day_approx": req.budget / req.duration,
        }

        yield _event("orchestrator", "phase1_done",
                      f"Phase 1 complete — Hotels: {len(hotels)}, Activities: {len(activities)}, "
                      f"Flights: {len(flights)}")

        # ── Phase 2: Planner Agent synthesises everything ──────────────────
        yield _event("orchestrator", "phase",
                      "Phase 2: PlannerAgent building full itinerary…")

        planner = PlannerAgent(self.groq)
        itinerary = None
        print(f"[Orchestrator] Starting PlannerAgent...")
        async for event in planner.run(
            destination=req.destination,
            budget=req.budget,
            duration=req.duration,
            currency=req.currency,
            preferences=req.preferences or "",
            hotels=hotels,
            activities=activities,
            flights=flights,
            budget_breakdown=budget_breakdown,
        ):
            print(f"[Orchestrator] PlannerAgent event: type={event.get('type')} msg={event.get('message', '')[:100]}")
            event["agent"] = "PlannerAgent"
            yield event
            if event["type"] == "done":
                itinerary = event.get("result")
                print(f"[Orchestrator] Got itinerary: {bool(itinerary)}, keys={list(itinerary.keys()) if isinstance(itinerary, dict) else type(itinerary)}")

        # ── Final result ───────────────────────────────────────────────────
        if itinerary:
            yield _event("orchestrator", "complete", "Itinerary ready!", data={
                "itinerary": itinerary,
                "meta": {
                    "destination": req.destination,
                    "budget": req.budget,
                    "duration": req.duration,
                    "currency": req.currency,
                    "start_date": start_date,
                    "agents_used": ["HotelAgent", "ActivityAgent", "FlightAgent", "BudgetAgent", "PlannerAgent"],
                    "data_sources": {
                        "hotels":     "Tripadvisor MCP" if hotels else "AI estimated",
                        "activities": "Viator MCP"      if activities else "AI estimated",
                        "flights":    "lastminute.com MCP" if flights else "AI estimated",
                    },
                },
            })
        else:
            # Surface the actual planner error if available
            planner_error = next(
                (e.get("message", "") for e in [{"type": ""}] if False), ""
            )
            yield _event("orchestrator", "error", "PlannerAgent did not return a valid itinerary.")


def _event(agent: str, status: str, message: str, data=None) -> dict:
    return {"agent": agent, "status": status, "message": message, **({"data": data} if data else {})}
