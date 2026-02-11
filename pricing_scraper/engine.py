"""Core scraping engine using Playwright for headless browser automation."""

import asyncio
import glob
import os
import random
from contextlib import asynccontextmanager

from playwright.async_api import async_playwright, Browser, BrowserContext, Page


def _find_chromium_executable() -> str | None:
    """Auto-detect a locally installed Chromium from the Playwright cache."""
    cache = os.path.expanduser("~/.cache/ms-playwright")
    candidates = sorted(glob.glob(f"{cache}/chromium-*/chrome-linux/chrome"), reverse=True)
    for path in candidates:
        if os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return None

# Rotate user agents to reduce blocking
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
]


class ScrapingEngine:
    """Manages Playwright browser lifecycle and provides scraping utilities."""

    def __init__(self, headless: bool = True, slow_mo: int = 0):
        self.headless = headless
        self.slow_mo = slow_mo
        self._playwright = None
        self._browser: Browser | None = None

    async def start(self) -> None:
        """Launch the browser."""
        self._playwright = await async_playwright().start()
        launch_kwargs = dict(headless=self.headless, slow_mo=self.slow_mo)

        # If the default Playwright chromium isn't found, fall back to a
        # locally cached version (handles version-mismatch scenarios).
        exe = _find_chromium_executable()
        if exe:
            launch_kwargs["executable_path"] = exe

        self._browser = await self._playwright.chromium.launch(**launch_kwargs)

    async def stop(self) -> None:
        """Close the browser and cleanup."""
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()

    @asynccontextmanager
    async def new_context(self):
        """Create a new browser context with randomized fingerprint."""
        if not self._browser:
            raise RuntimeError("Engine not started. Call start() first.")

        user_agent = random.choice(USER_AGENTS)
        context: BrowserContext = await self._browser.new_context(
            user_agent=user_agent,
            viewport={"width": 1920, "height": 1080},
            locale="en-US",
        )
        try:
            yield context
        finally:
            await context.close()

    @asynccontextmanager
    async def new_page(self):
        """Create a new page inside a fresh browser context."""
        async with self.new_context() as context:
            page: Page = await context.new_page()
            try:
                yield page
            finally:
                await page.close()

    @staticmethod
    async def random_delay(min_sec: float = 1.0, max_sec: float = 3.0) -> None:
        """Wait a random amount of time to appear more human-like."""
        delay = random.uniform(min_sec, max_sec)
        await asyncio.sleep(delay)


@asynccontextmanager
async def create_engine(headless: bool = True, slow_mo: int = 0):
    """Context manager that creates, starts, and cleans up a ScrapingEngine."""
    engine = ScrapingEngine(headless=headless, slow_mo=slow_mo)
    await engine.start()
    try:
        yield engine
    finally:
        await engine.stop()
