from contextlib import asynccontextmanager
from playwright.async_api import async_playwright
import logging
from src.config import settings

logger = logging.getLogger(__name__)


@asynccontextmanager
async def get_browser():
    playwright = await async_playwright().start()
    browser = await playwright.chromium.launch(headless=settings.BROWSER_HEADLESS)

    try:
        logger.info("started")
        yield browser
    finally:
        await browser.close()
        await playwright.stop()
        logger.info("stopped")