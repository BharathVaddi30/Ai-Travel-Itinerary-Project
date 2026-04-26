# agents/flight_agent.py
from agents.base_agent import BaseAgent
from tools.mcp_tools import TOOL_DEFINITIONS


class FlightAgent(BaseAgent):
    """
    Searches flight options via lastminute.com MCP and picks
    best value options within the flight budget.
    """

    name = "FlightAgent"

    @property
    def system_prompt(self) -> str:
        return """You are a flight search specialist. Your job is to:
1. Search flights from origin to destination using the search_flights tool.
2. Pick the BEST 3 options (cheapest, best value, most convenient).
3. Return ONLY a JSON array — no extra text.

JSON format:
[
  {
    "airline": "Airline name",
    "price": 350,
    "departure": "08:00",
    "arrival": "14:30",
    "duration": "6h 30m",
    "recommendation": "cheapest|best_value|most_convenient"
  }
]

If no flights are found, provide estimated price ranges for the route.
"""

    @property
    def tools(self) -> list:
        return [t for t in TOOL_DEFINITIONS if t["function"]["name"] == "search_flights"]
