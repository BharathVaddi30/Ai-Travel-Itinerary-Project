# agents/base_agent.py
# ReAct (Reason + Act) agent base class.
# Each agent: thinks → picks a tool → observes result → repeats until done.

import json
from abc import ABC, abstractmethod
from typing import AsyncGenerator, Optional
from groq import AsyncGroq
from tools.mcp_tools import execute_tool


class BaseAgent(ABC):
    """
    ReAct agent that:
      1. Sends messages + tools to Groq
      2. If Groq calls a tool → executes it → appends result → loops
      3. If Groq returns text → yields final answer
    """

    name: str = "BaseAgent"
    model: str = "llama-3.3-70b-versatile"
    max_iterations: int = 6

    def __init__(self, groq_client: AsyncGroq):
        self.client = groq_client

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        ...

    @property
    @abstractmethod
    def tools(self) -> list:
        ...

    async def run(self, user_message: str) -> AsyncGenerator[dict, None]:
        """
        Run the ReAct loop. Yields events:
          {"type": "thinking",    "text": "..."}
          {"type": "tool_call",   "tool": "...", "args": {...}}
          {"type": "tool_result", "tool": "...", "result": ...}
          {"type": "done",        "result": ...}
          {"type": "error",       "message": "..."}
        """
        messages = [{"role": "user", "content": user_message}]

        for iteration in range(self.max_iterations):
            try:
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "system", "content": self.system_prompt}] + messages,
                    tools=self.tools if self.tools else None,
                    tool_choice="auto" if self.tools else None,
                    temperature=0.3,
                    max_tokens=2048,
                )
            except Exception as e:
                yield {"type": "error", "message": str(e)}
                return

            choice = response.choices[0]
            msg = choice.message

            # Append assistant message to history
            messages.append({
                "role": "assistant",
                "content": msg.content or "",
                **({"tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                    }
                    for tc in msg.tool_calls
                ]} if msg.tool_calls else {}),
            })

            # ── Tool calls ──────────────────────────────────────────────────
            if msg.tool_calls:
                for tc in msg.tool_calls:
                    tool_name = tc.function.name
                    try:
                        tool_args = json.loads(tc.function.arguments)
                    except json.JSONDecodeError:
                        tool_args = {}

                    yield {"type": "tool_call", "tool": tool_name, "args": tool_args}

                    # Execute the tool
                    try:
                        result = await execute_tool(tool_name, tool_args)
                    except Exception as e:
                        result = {"error": str(e)}

                    yield {"type": "tool_result", "tool": tool_name, "result": result}

                    # Append tool result to history
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": json.dumps(result),
                    })

                # Loop again with updated context
                continue

            # ── Final text answer ───────────────────────────────────────────
            if msg.content:
                yield {"type": "thinking", "text": msg.content[:120] + "..." if len(msg.content) > 120 else msg.content}
                # Try to parse JSON from content
                try:
                    result = json.loads(msg.content)
                except json.JSONDecodeError:
                    # Strip markdown fences if present
                    clean = msg.content.strip()
                    if clean.startswith("```"):
                        clean = clean.split("```")[1]
                        if clean.startswith("json"):
                            clean = clean[4:]
                    try:
                        result = json.loads(clean.strip())
                    except Exception:
                        result = {"text": msg.content}

                yield {"type": "done", "result": result}
                return

            # stop_reason without content
            if choice.finish_reason in ("stop", "end_turn"):
                yield {"type": "done", "result": {}}
                return

        yield {"type": "error", "message": "Agent reached max iterations without completing."}
