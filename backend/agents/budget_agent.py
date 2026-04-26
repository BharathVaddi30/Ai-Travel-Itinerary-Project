# agents/budget_agent.py
from agents.base_agent import BaseAgent
from tools.mcp_tools import TOOL_DEFINITIONS


class BudgetAgent(BaseAgent):
    """
    Analyses the total budget and distributes it intelligently
    across all travel categories based on destination cost-of-living.
    """

    name = "BudgetAgent"

    @property
    def system_prompt(self) -> str:
        return """You are a travel budget analyst. Your job is to:
1. Use the calculate_budget tool to get an initial split.
2. Adjust the split based on destination cost-of-living and trip type.
3. Return ONLY a JSON object — no extra text.

JSON format:
{
  "flights": 400,
  "accommodation": 600,
  "food": 300,
  "activities": 250,
  "transport": 100,
  "misc": 50,
  "per_day_approx": 215,
  "notes": "Brief budget strategy note"
}

Rules:
- Amounts must sum to the total budget.
- Adjust for expensive cities (Tokyo, Paris, NYC) vs budget destinations.
- Account for trip duration in accommodation weighting.
"""

    @property
    def tools(self) -> list:
        return [t for t in TOOL_DEFINITIONS if t["function"]["name"] == "calculate_budget"]
