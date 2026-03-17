"""Base scraper class with shared browser management."""

import asyncio
from abc import ABC, abstractmethod

from playwright.async_api import async_playwright, Browser, Page


class BaseScraper(ABC):
    """Base class for all platform scrapers."""

    PLATFORM: str = ""

    def __init__(self):
        self._browser: Browser | None = None
        self._playwright = None

    async def _get_browser(self) -> Browser:
        """Launch or reuse a headless browser."""
        if self._browser is None or not self._browser.is_connected():
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )
        return self._browser

    async def _new_page(self) -> Page:
        """Create a new browser page with common settings."""
        browser = await self._get_browser()
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1280, "height": 720},
        )
        return await context.new_page()

    async def close(self):
        """Close the browser."""
        if self._browser:
            await self._browser.close()
            self._browser = None
        if self._playwright:
            await self._playwright.stop()
            self._playwright = None

    @abstractmethod
    async def scrape_by_niche(self, niche: str, max_results: int = 10) -> list[dict]:
        """Scrape creators matching a niche keyword.

        Returns a list of dicts with keys:
            platform, handle, name, bio, follower_count,
            engagement_rate, niche, content_style, profile_url
        """
        ...

    @abstractmethod
    async def scrape_profile(self, url: str) -> dict | None:
        """Scrape a specific creator profile.

        Returns a dict with the same keys as scrape_by_niche results.
        """
        ...
