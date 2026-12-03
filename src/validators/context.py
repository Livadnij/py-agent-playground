from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from src.llm.client import ChatResult


@dataclass
class ValidatorContext:
    role: str
    original_task: str
    latest_task: str
    result: ChatResult
    tool_outputs: list[str]
    ask_evaluator: Callable[[str], Awaitable[str]]