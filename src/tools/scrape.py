import asyncio
import logging
from typing import Annotated
from playwright.async_api import Page
from trafilatura import extract

from src.tools.context import ToolContext
from src.tools.registry import tool

logger = logging.getLogger(__name__)

@tool(f'Scrapes page and returns its content in markdown.')
async def scrape_page(
    ctx: ToolContext,
    url: Annotated[str, "Page url to scrape."]
):
    page: Page = await ctx.browser.new_page()

    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=15000)
        html = await page.content()
        markdown = await asyncio.to_thread(
            extract, html, output_format="markdown", include_links=True, url=page.url
        )
        if not markdown:
            return f"No main content could be extracted from {url} page."
        return markdown
    except Exception as e:
        logger.exception("url failed: %s", url)
        return f"Failed to scrape {url}: {e}"
    finally:
        await page.close()