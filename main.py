import asyncio
import logging
import httpx

from src.roles import ROLES
from src.scraper.browser import get_browser
from src.startup import startup
from src.repl import repl
from src.config import settings
from src.factory import client_factory
from src.tracing import trace_writer


async def main():
    startup()
    role_limits = {
        name: asyncio.Semaphore(data["max_instances"]) for name, data in ROLES.items()
    }
    headers = {"Authorization": "Bearer " + settings.LLM_API_KEY}
    async with httpx.AsyncClient(
        headers=headers, base_url=settings.LLM_BASE_URL, timeout=settings.LLM_TIMEOUT
    ) as llm_client:
        async with httpx.AsyncClient(
            timeout=settings.LLM_TIMEOUT, follow_redirects=True
        ) as global_client:
            async with get_browser() as browser:
                async with trace_writer() as tracer:
                    role = "orchestrator"
                    llm_client = await client_factory(
                        role, llm_client, settings, global_client, browser, tracer, role_limits
                    )
                    print("write '/exit' or Ctrl + C to stop")
                    await repl(llm_client)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO if settings.PRODUCTION else logging.DEBUG,
    )
    asyncio.run(main())
