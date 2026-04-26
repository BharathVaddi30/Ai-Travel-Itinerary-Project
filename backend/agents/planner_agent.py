# agents/planner_agent.py
# The final agent: synthesises all gathered data into a structured itinerary.

import json
from groq import AsyncGroq
from typing import AsyncGenerator


class PlannerAgent:
    """
    Takes the outputs of Hotel, Activity, Flight, and Budget agents
    and synthesises them into a complete JSON itinerary via Groq.
    No tool calls — pure generation.
    """

    name = "PlannerAgent"
    model = "llama-3.3-70b-versatile"

    def __init__(self, groq_client: AsyncGroq):
        self.client = groq_client

    def _build_prompts(self, destination, budget, duration, currency,
                       preferences, hotels, activities, flights,
                       budget_breakdown, compact=False):
        """Build system + user prompts. compact=True reduces per-day detail."""

        # Scale activities per day to fit within token budget
        acts_per_day = 3 if duration <= 5 else 2
        desc_len = "1 sentence" if compact else "2 sentences"

        if compact:
            meal_detail = '{"breakfast":"place+cost","lunch":"place+cost","dinner":"place+cost"}'
        else:
            meal_detail = '{"breakfast":{"suggestion":"string","cost":0},"lunch":{"suggestion":"string","cost":0},"dinner":{"suggestion":"string","cost":0}}'

        system_prompt = f"""You are a travel planner. Return ONLY valid JSON — no markdown, no extra text.

CRITICAL RULE: The "days" array MUST contain EXACTLY {duration} objects (day 1 through day {duration}).
You MUST NOT stop early. Every single day is required or the response is invalid.

JSON schema:
{{
  "title": "string",
  "destination": "string",
  "duration": {duration},
  "total_budget_estimate": number,
  "budget_breakdown": {{"flights":0,"accommodation":0,"food":0,"activities":0,"transport":0,"misc":0}},
  "tips": ["tip1","tip2","tip3"],
  "flight_recommendations": [{{"airline":"string","estimated_price":0,"notes":"string"}}],
  "days": [
    {{
      "day": 1,
      "title": "string",
      "theme": "string",
      "accommodation": {{"name":"string","price_per_night":0,"notes":"string"}},
      "activities": [
        {{"time":"HH:MM AM","activity":"string","description":"{desc_len}","cost":0,"duration":"X hours","type":"sightseeing|food|adventure|culture|relaxation|transport"}}
      ],
      "meals": {meal_detail},
      "daily_total": 0,
      "insider_tip": "string"
    }}
  ]
}}

Additional rules:
- Include exactly {acts_per_day} activities per day (be concise)
- Descriptions: {desc_len} only — stay brief
- Day 1 = arrival, Day {duration} = departure
- YOU MUST OUTPUT ALL {duration} DAYS before closing the JSON object"""

        # Trim research data to save tokens
        hotel_sample    = hotels[:3] if hotels else []
        activity_sample = activities[:min(duration * acts_per_day, 18)] if activities else []
        flight_sample   = flights[:2] if flights else []

        user_prompt = f"""Create a {duration}-day itinerary for {destination}.
Budget: {currency} {budget}{f" | Preferences: {preferences}" if preferences else ""}

Hotels: {json.dumps(hotel_sample) if hotel_sample else "Use best-known hotels for destination"}
Activities: {json.dumps(activity_sample) if activity_sample else "Use popular local experiences"}
Flights: {json.dumps(flight_sample) if flight_sample else "Estimate typical prices"}
Budget split: {json.dumps(budget_breakdown)}

REMINDER: The "days" array must have exactly {duration} entries — day 1 through day {duration}."""

        return system_prompt, user_prompt

    async def _call_groq(self, system_prompt, user_prompt):
        """Single Groq API call. Returns (choice, error_msg)."""
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user",   "content": user_prompt},
                ],
                temperature=0.4,
                max_tokens=8192,
                response_format={"type": "json_object"},
            )
            return response.choices[0], None
        except Exception as e:
            return None, str(e)

    @staticmethod
    def _parse_json(raw):
        """Try to parse JSON, stripping markdown fences if needed."""
        try:
            return json.loads(raw), None
        except json.JSONDecodeError:
            clean = raw.strip()
            if clean.startswith("```"):
                parts = clean.split("```")
                clean = parts[1]
                if clean.startswith("json"):
                    clean = clean[4:]
            try:
                return json.loads(clean.strip()), None
            except Exception as e:
                return None, str(e)

    async def run(
        self,
        destination: str,
        budget: float,
        duration: int,
        currency: str,
        preferences: str,
        hotels: list,
        activities: list,
        flights: list,
        budget_breakdown: dict,
    ) -> AsyncGenerator[dict, None]:

        print(f"[PlannerAgent] Starting: {destination}, {duration} days, {currency}{budget}")
        yield {"type": "thinking", "text": f"Building {duration}-day itinerary for {destination}..."}

        # ── Pass 1: normal detail ─────────────────────────────────────────
        sys_p, usr_p = self._build_prompts(
            destination, budget, duration, currency, preferences,
            hotels, activities, flights, budget_breakdown, compact=False
        )
        print("[PlannerAgent] Pass 1 (normal detail)")
        choice, err = await self._call_groq(sys_p, usr_p)

        if err:
            print(f"[PlannerAgent] API error: {err}")
            yield {"type": "error", "message": f"PlannerAgent API error: {err}"}
            return

        raw = choice.message.content
        finish_reason = choice.finish_reason
        print(f"[PlannerAgent] Pass 1: finish_reason={finish_reason}, len={len(raw) if raw else 0}")

        if not raw:
            yield {"type": "error", "message": "PlannerAgent got empty response"}
            return

        result, parse_err = self._parse_json(raw)

        if result:
            days_returned = len(result.get("days", []))
            print(f"[PlannerAgent] Pass 1 got {days_returned}/{duration} days")

            if days_returned >= duration:
                # All days present — done
                yield {"type": "done", "result": result}
                return

            # Got fewer days than requested — retry compact
            print(f"[PlannerAgent] Only {days_returned} days, retrying compact...")
            yield {"type": "thinking", "text": f"Extending to all {duration} days..."}

        elif finish_reason == "length":
            print("[PlannerAgent] Truncated by token limit, retrying compact...")
            yield {"type": "thinking", "text": f"Retrying compact format to fit all {duration} days..."}
            result = None
        else:
            print(f"[PlannerAgent] Parse failed: {parse_err}")
            yield {"type": "error", "message": f"Failed to parse itinerary: {parse_err}. Snippet: {(raw or '')[:200]}"}
            return

        # ── Pass 2: compact mode retry ────────────────────────────────────
        sys_p2, usr_p2 = self._build_prompts(
            destination, budget, duration, currency, preferences,
            hotels, activities, flights, budget_breakdown, compact=True
        )
        print("[PlannerAgent] Pass 2 (compact)")
        choice2, err2 = await self._call_groq(sys_p2, usr_p2)

        if err2:
            # Return pass 1 partial if available
            if result:
                print("[PlannerAgent] Pass 2 failed, using pass 1 partial")
                yield {"type": "done", "result": result}
            else:
                yield {"type": "error", "message": f"Retry failed: {err2}"}
            return

        raw2 = choice2.message.content
        print(f"[PlannerAgent] Pass 2: finish_reason={choice2.finish_reason}, len={len(raw2) if raw2 else 0}")

        result2, parse_err2 = self._parse_json(raw2) if raw2 else (None, "empty response")

        if result2:
            days2 = len(result2.get("days", []))
            print(f"[PlannerAgent] Pass 2 got {days2}/{duration} days")
            yield {"type": "done", "result": result2}
        elif result:
            print("[PlannerAgent] Pass 2 parse failed, using pass 1 partial")
            yield {"type": "done", "result": result}
        else:
            yield {"type": "error", "message": f"Could not generate itinerary after 2 attempts: {parse_err2}"}
