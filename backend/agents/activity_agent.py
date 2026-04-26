# agents/activity_agent.py
from agents.base_agent import BaseAgent
from tools.mcp_tools import TOOL_DEFINITIONS


class ActivityAgent(BaseAgent):
    """
    Researches tours, experiences, and attractions via Viator MCP.
    Groups activities by category and selects the best within budget.
    """

    name = "ActivityAgent"

    @property
    def system_prompt(self) -> str:
        return """You are an activities and experiences curator for travel itineraries. Your job is to:
1. Search for activities and experiences at the destination using search_activities tool.
2. Pick the BEST 6 activities that cover different types (culture, food, adventure, relaxation, sightseeing).
3. Return ONLY a JSON array — no extra text.

JSON format:
[
  {
    "name": "Activity name",
    "description": "One sentence description",
    "price": 45,
    "duration": "2-3 hours",
    "category": "culture|food|adventure|sightseeing|relaxation",
    "best_time": "morning|afternoon|evening"
  }
]

If no activities are found, return curated suggestions based on the destination.
"""

    @property
    def tools(self) -> list:
        return [t for t in TOOL_DEFINITIONS if t["function"]["name"] == "search_activities"]
