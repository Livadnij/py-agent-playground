import asyncio
import time

from httpx import AsyncClient
from typing import Any
from collections.abc import Awaitable, Callable

from src.llm.transport import post
from src.config import Settings
from src.tracing import Tracer


async def run_tool_loop(
    llm_client: AsyncClient,
    settings: Settings,
    model_key: str,
    temp_messages: list[dict[str, Any]],
    message: str,
    messages: list[dict[str, Any]],
    tracer: Tracer,
    tools: list[dict[str, Any]] | None = None,
    tool_runner: (
        Callable[[list[dict[str, Any]], str, str], Awaitable[str]] | None
    ) = None,
):

    user_message = {"role": "user", "content": message}
    temp_messages.append(user_message)
    iteration = 0
    last_signature = None
    repeat_count = 0

    while iteration < settings.LLM_MAX_TOOL_ROUNDS:
        request_messages = [*messages, *temp_messages]
        body = {
            "model": model_key,
            "messages": [*messages, *temp_messages],
            "temperature": settings.LLM_COMPLETION_TEMPERATURE,
        }

        if tools:
            body["tools"] = tools

        tracer.emit(
            "llm_request",
            iteration=iteration,
            messages=request_messages,
            tools=[t["function"]["name"] for t in tools or []],
        )

        response_raw = await post(llm_client, "/v1/chat/completions", body)
        choice = response_raw["choices"][0]
        res_message = choice["message"].get("content")
        tool_calls = choice["message"].get("tool_calls")

        tracer.emit(
            "llm_response",
            iteration=iteration,
            message=choice["message"],
            finish_reason=choice.get("finish_reason"),
            usage=response_raw.get("usage"),
        )

        if not tool_calls:
            temp_messages.append({"role": "assistant", "content": res_message})
            break

        signature = tuple(
            (c["function"]["name"], c["function"]["arguments"]) for c in tool_calls
        )

        if signature == last_signature:
            repeat_count += 1
        else:
            repeat_count = 1
            last_signature = signature

        if repeat_count > settings.LLM_MAX_IDENTICAL_CALLS + 1:
            raise ValueError("Model keeps repeating the same tool call")

        if iteration == settings.LLM_MAX_TOOL_ROUNDS - 1:
            raise ValueError("Tool round limit reached without a final answer")

        repeated = repeat_count > settings.LLM_MAX_IDENTICAL_CALLS

        temp_messages.append(
            {"role": "assistant", "content": res_message, "tool_calls": tool_calls}
        )

        async def run_call(call):
            name = call["function"]["name"]
            args = call["function"]["arguments"]
            started = time.perf_counter()

            if repeated:
                result = "You already made this exact call. Try something different."
            else:
                result = await tool_runner(tools, name, args)

            tracer.emit(
                "tool_result",
                iteration=iteration,
                name=name,
                args=args,
                result=result,
                blocked_as_repeat=repeated,
                duration_ms=round((time.perf_counter() - started) * 1000),
            )
            return result

        results = await asyncio.gather(*(run_call(call) for call in tool_calls))

        for call, result in zip(tool_calls, results):
            temp_messages.append(
                {"role": "tool", "tool_call_id": call["id"], "content": result}
            )

        iteration += 1
    else:
        raise ValueError("Tool round limit reached without a final answer")

    return response_raw
