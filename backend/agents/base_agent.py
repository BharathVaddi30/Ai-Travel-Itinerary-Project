# agents/base_agent.py
# ReAct (Reason + Act) agent base class.
# Each agent: thinks → picks a tool → observes result → repeats until done.

import asyncio
import json
from abc import ABC, abstractmethod
from typing import Any, AsyncGenerator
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
    # Set True in a subclass to run the tool calls of one turn concurrently.
    # Only safe when those tools do not depend on each other's side effects.
    parallel_tools: bool = False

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
        # Built once per run instead of on every iteration
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": user_message},
        ]
        tools = self.tools or None
        tool_choice = "auto" if tools else None

        for _ in range(self.max_iterations):
            try:
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    tools=tools,
                    tool_choice=tool_choice,
                    temperature=0.3,
                    max_tokens=2048,
                )
            except Exception as e:
                yield {"type": "error", "message": str(e)}
                return

            choice = response.choices[0]
            msg = choice.message
            messages.append(self._assistant_message(msg))

            # ── Tool calls ──────────────────────────────────────────────────
            if msg.tool_calls:
                calls = [
                    (tc.id, tc.function.name, self._parse_args(tc.function.arguments))
                    for tc in msg.tool_calls
                ]
                tasks = [
                    asyncio.create_task(self._execute(name, args))
                    for _, name, args in calls
                ] if self.parallel_tools else []

                try:
                    for i, (call_id, name, args) in enumerate(calls):
                        yield {"type": "tool_call", "tool": name, "args": args}
                        result = await (tasks[i] if tasks else self._execute(name, args))
                        yield {"type": "tool_result", "tool": name, "result": result}
                        messages.append({
                            "role": "tool",
                            "tool_call_id": call_id,
                            "content": json.dumps(result),
                        })
                finally:
                    # No-op for finished tasks; stops the rest if the run is abandoned
                    for task in tasks:
                        task.cancel()
                continue

            # ── Final text answer ───────────────────────────────────────────
            if msg.content:
                text = msg.content
                yield {"type": "thinking", "text": text[:120] + "..." if len(text) > 120 else text}
                yield {"type": "done", "result": self._parse_result(text)}
                return

            # stop_reason without content
            if choice.finish_reason in ("stop", "end_turn"):
                yield {"type": "done", "result": {}}
                return

        yield {"type": "error", "message": "Agent reached max iterations without completing."}

    @staticmethod
    def _assistant_message(msg: Any) -> dict:
        """Convert the model's reply into a history entry."""
        entry = {"role": "assistant", "content": msg.content or ""}
        if msg.tool_calls:
            entry["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in msg.tool_calls
            ]
        return entry

    @staticmethod
    def _parse_args(raw: str) -> Any:
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {}

    @staticmethod
    async def _execute(name: str, args: Any) -> Any:
        try:
            return await execute_tool(name, args)
        except Exception as e:
            return {"error": str(e)}

    @staticmethod
    def _parse_result(content: str) -> Any:
        """Parse JSON from the reply, with or without markdown fences."""
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            clean = content.strip()
            if clean.startswith("```"):
                clean = clean.split("```")[1].removeprefix("json")
            try:
                return json.loads(clean.strip())
            except Exception:
                return {"text": content}