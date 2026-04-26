# tools/mcp_tools.py
# Low-level MCP HTTP calls to Tripadvisor, Viator, lastminute.com
# These are the "tools" that agents can call

import httpx
import json
import uuid
import asyncio
from typing import Any, Optional

MCP_SERVERS = {
    "tripadvisor": "https://production.ai-mcp-extensibility-prd.tamg.cloud/ogMvjY4De1G7CiHanMOAgddl/mcp",
    "viator":       "https://exp-app-mcp.prod.ep.viator.com/mcp",
    "lastminute":   "https://mcp.lastminute.com/mcp",
}


async def call_mcp_tool(server_key: str, tool_name: str, arguments: dict) -> Optional[Any]:
    """
    Send a JSON-RPC tools/call to an MCP server and return parsed result.
    """
    url = MCP_SERVERS[server_key]
    payload = {
        "jsonrpc": "2.0",
        "id": str(uuid.uuid4()),
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": arguments},
    }
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            content = data.get("result", {}).get("content", [])
            if content and content[0].get("type") == "text":
                return json.loads(content[0]["text"])
    except Exception as e:
        print(f"[MCP] {server_key}/{tool_name} error: {e}")
    return None


# ─── Hotel Tool ──────────────────────────────────────────────────────────────

async def tool_search_hotels(destination: str, check_in: str, check_out: str, max_price: float) -> list:
    """Search hotels via Tripadvisor MCP."""
    result = await call_mcp_tool("tripadvisor", "search_hotels", {
        "location": destination,
        "checkIn": check_in,
        "checkOut": check_out,
        "maxPrice": max_price,
    })
    if not result:
        return []
    items = result if isinstance(result, list) else result.get("hotels", result.get("data", []))
    return [
        {
            "name": h.get("name") or h.get("hotelName", "Unknown"),
            "price_per_night": h.get("price", {}).get("amount") if isinstance(h.get("price"), dict) else h.get("pricePerNight", 0),
            "rating": h.get("rating") or h.get("overallRating"),
            "address": h.get("address") or h.get("location", ""),
        }
        for h in items[:5]
    ]


# ─── Activity Tool ────────────────────────────────────────────────────────────

async def tool_search_activities(destination: str) -> list:
    """Search activities via Viator MCP."""
    result = await call_mcp_tool("viator", "search_experiences", {
        "destination": destination,
        "currency": "USD",
    })
    if not result:
        return []
    items = result if isinstance(result, list) else result.get("experiences", result.get("data", []))
    return [
        {
            "name": e.get("title") or e.get("name", "Unknown"),
            "description": e.get("description") or e.get("shortDescription", ""),
            "price": e.get("price", {}).get("amount") if isinstance(e.get("price"), dict) else e.get("lowestPrice", 0),
            "duration": e.get("duration") or e.get("durationInMinutes", "Varies"),
            "category": e.get("category", "sightseeing"),
        }
        for e in items[:8]
    ]


# ─── Flight Tool ──────────────────────────────────────────────────────────────

async def tool_search_flights(origin: str, destination: str, departure_date: str) -> list:
    """Search flights via lastminute.com MCP."""
    result = await call_mcp_tool("lastminute", "search_flights", {
        "from": origin,
        "to": destination,
        "departureDate": departure_date,
        "adults": 1,
        "currency": "USD",
    })
    if not result:
        return []
    items = result if isinstance(result, list) else result.get("flights", result.get("data", []))
    return [
        {
            "airline": f.get("airline") or f.get("carrier", "Unknown"),
            "price": f.get("price", {}).get("amount") if isinstance(f.get("price"), dict) else f.get("totalPrice", 0),
            "departure": f.get("departure") or f.get("departureTime", ""),
            "arrival": f.get("arrival") or f.get("arrivalTime", ""),
            "duration": f.get("duration") or f.get("flightDuration", ""),
        }
        for f in items[:4]
    ]


# ─── Budget Tool (no external API needed) ────────────────────────────────────

def tool_calculate_budget(budget: float, duration: int) -> dict:
    """Split budget across categories using travel heuristics."""
    return {
        "flights":       round(budget * 0.28, 2),
        "accommodation": round(budget * 0.30, 2),
        "food":          round(budget * 0.18, 2),
        "activities":    round(budget * 0.14, 2),
        "transport":     round(budget * 0.06, 2),
        "misc":          round(budget * 0.04, 2),
        "per_day_approx": round(budget / duration, 2),
    }


# ─── Tool Registry (used by agents) ──────────────────────────────────────────

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "search_hotels",
            "description": "Search available hotels at destination via Tripadvisor.",
            "parameters": {
                "type": "object",
                "properties": {
                    "destination":  {"type": "string"},
                    "check_in":     {"type": "string", "description": "YYYY-MM-DD"},
                    "check_out":    {"type": "string", "description": "YYYY-MM-DD"},
                    "max_price":    {"type": "number", "description": "Max nightly rate in USD"},
                },
                "required": ["destination", "check_in", "check_out", "max_price"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_activities",
            "description": "Search tours and experiences at destination via Viator.",
            "parameters": {
                "type": "object",
                "properties": {
                    "destination": {"type": "string"},
                },
                "required": ["destination"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_flights",
            "description": "Search available flights via lastminute.com.",
            "parameters": {
                "type": "object",
                "properties": {
                    "origin":          {"type": "string", "description": "Departure city or airport code"},
                    "destination":     {"type": "string"},
                    "departure_date":  {"type": "string", "description": "YYYY-MM-DD"},
                },
                "required": ["origin", "destination", "departure_date"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_budget",
            "description": "Split the total budget across travel categories.",
            "parameters": {
                "type": "object",
                "properties": {
                    "budget":   {"type": "number"},
                    "duration": {"type": "integer"},
                },
                "required": ["budget", "duration"],
            },
        },
    },
]


async def execute_tool(name: str, args: dict) -> Any:
    """Dispatch tool call by name."""
    if name == "search_hotels":
        return await tool_search_hotels(**args)
    elif name == "search_activities":
        return await tool_search_activities(**args)
    elif name == "search_flights":
        return await tool_search_flights(**args)
    elif name == "calculate_budget":
        return tool_calculate_budget(**args)
    else:
        return {"error": f"Unknown tool: {name}"}
