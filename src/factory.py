import asyncio
from functools import partial
import logging

from httpx import AsyncClient

from src.config import Settings
from src.roles import ROLES
from src.tools.builder import tools_builder
from src.llm.client import LLMClient
from src.tools.runner import tool_runner
from src.tools.context import ToolContext
from src.validators.context import ValidatorContext
from src.tracing import Tracer
from playwright.async_api import Browser

from src.validators.runner import format_feedback, validator_runner


async def client_factory(
    role: str,
    llm_client: AsyncClient,
    settings: Settings,
    global_client: AsyncClient,
    browser: Browser,
    tracer: Tracer,
    role_limits: dict[str, asyncio.Semaphore]
):
    run_tracer = tracer.child(role)
    role_data = ROLES[role]
    system_prompt = role_data["system_prompt"]
    tools = tools_builder(role_data["tools"])
    model = role_data["model"]
    temperature = role_data.get("temperature", settings.LLM_COMPLETION_TEMPERATURE)

    async def ask_evaluator(message: str) -> str:
        async with role_limits["evaluator"]:
            reviewer = await client_factory(
                "evaluator", llm_client, settings, global_client, browser, run_tracer, role_limits
            )
            result = await reviewer.chat(message)
        return result.text or ""

    async def spawn(target_role: str, task: str) -> str:
        if target_role not in role_data["allowed_delegates"]:
            return f"Role '{target_role}' is not allowed. Allowed roles are {role_data['allowed_delegates']}"

        target_validators = ROLES[target_role]["validators"]
        
        try:
            async with role_limits[target_role]:
                child = await client_factory(
                    target_role, llm_client, settings, global_client, browser, run_tracer, role_limits
                )
                tool_outputs: list[str] = []
                latest_task = task
                failures: list[str] = []
                completed = 0

                for attempt in range(1, settings.LLM_EVALUATION_ROUNDS + 1):
                    try:
                        result = await child.chat(latest_task)
                    except Exception as e:
                        if attempt == 1:
                            raise
                        logging.exception("Retry %s of '%s' crashed", attempt, target_role)
                        failures.append(f"The retry crashed with {type(e).__name__}: {e}")
                        break

                    completed = attempt
                    tool_outputs.extend(result.tool_outputs)

                    if not target_validators:
                        break

                    validator_context = ValidatorContext(
                        target_role, task, latest_task, result, tool_outputs, ask_evaluator
                    )
                    failures = await validator_runner(target_validators, validator_context, child.tracer)
                    if not failures or attempt == settings.LLM_EVALUATION_ROUNDS:
                        break

                    latest_task = format_feedback(failures)

            if not result.text:
                return f"Sub-agent '{target_role}' after performing '{task}' task returned empty message."
        except Exception as e:
            message = f"While '{target_role}' sub-agent was running '{task}' task, error happened {type(e).__name__}: {e}."
            logging.exception(message)
            return message
        if failures:
            notice = "\n".join(failures)
            return (
                f"UNVERIFIED answer, sub-agent failed these checks after {completed} attempts.\n"
                f"{notice}\n\n{result.text}"
            )
        return result.text

    delegates = {
        name: ROLES[name]["description"] for name in role_data["allowed_delegates"]
    }

    ctx = ToolContext(role, delegates, spawn, global_client, browser)
    runner = partial(tool_runner, ctx)

    return await LLMClient.create(
        llm_client, model, temperature, system_prompt, settings, run_tracer, tools, runner
    )