from dataclasses import dataclass
from collections.abc import Awaitable, Callable

from httpx import AsyncClient
from playwright.async_api import Browser


@dataclass
class ToolContext:
    role: str
    delegates: dict[str, str]
    spawn: Callable[[str, str], Awaitable[str]]
    global_client: AsyncClient
    browser: Browser 