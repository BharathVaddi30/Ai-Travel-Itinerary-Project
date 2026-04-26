# agents/hotel_agent.py
from agents.base_agent import BaseAgent
from tools.mcp_tools import TOOL_DEFINITIONS


class HotelAgent(BaseAgent):
    """
    Searches hotels for the destination and selects the best options
    within the accommodation budget. Uses the Tripadvisor MCP tool.
    """

    name = "HotelAgent"

    @property
    def system_prompt(self) -> str:
        return """You are a hotel research specialist. Your job is to:
1. Search for hotels at the given destination using the search_hotels tool.
2. Analyse the results and pick the TOP 3 best value-for-money options.
3. Return ONLY a JSON array of the selected hotels — no extra text.

JSON format:
[
  {
    "name": "Hotel name",
    "price_per_night": 120,
    "rating": 4.5,
    "address": "...",
    "why_recommended": "Brief reason"
  }
]

If no hotels are found, return an empty array [].
"""

    @property
    def tools(self) -> list:
        return [t for t in TOOL_DEFINITIONS if t["function"]["name"] == "search_hotels"]
