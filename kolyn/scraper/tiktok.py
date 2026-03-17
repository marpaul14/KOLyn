"""TikTok creator scraper."""

import re

from .base import BaseScraper


class TikTokScraper(BaseScraper):
    PLATFORM = "tiktok"

    async def scrape_by_niche(self, niche: str, max_results: int = 10) -> list[dict]:
        """Search TikTok for creators in a given niche."""
        page = await self._new_page()
        creators = []
        try:
            search_url = f"https://www.tiktok.com/search/user?q={niche}"
            await page.goto(search_url, wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(3000)

            # Extract user cards from search results
            user_links = await page.query_selector_all('[data-e2e="search-user-container"] a, [class*="UserCard"] a, [class*="user-card"] a')

            seen_handles = set()
            for link in user_links[:max_results * 2]:
                try:
                    href = await link.get_attribute("href")
                    if not href or "/@" not in href:
                        continue

                    handle = href.split("/@")[-1].split("?")[0].strip("/")
                    if not handle or handle in seen_handles:
                        continue
                    seen_handles.add(handle)

                    # Try to get text content from the card
                    parent = link
                    text = await parent.inner_text()
                    lines = [l.strip() for l in text.split("\n") if l.strip()]

                    name = lines[0] if lines else handle
                    bio = ""
                    follower_count = 0

                    # Parse follower counts from text like "1.5M Followers"
                    for line in lines:
                        match = re.search(r"([\d.]+)\s*([KkMmBb])?\s*(followers|Followers)", line)
                        if match:
                            num = float(match.group(1))
                            multiplier = match.group(2)
                            if multiplier and multiplier.upper() == "K":
                                num *= 1_000
                            elif multiplier and multiplier.upper() == "M":
                                num *= 1_000_000
                            elif multiplier and multiplier.upper() == "B":
                                num *= 1_000_000_000
                            follower_count = int(num)
                            break

                    creators.append({
                        "platform": self.PLATFORM,
                        "handle": handle,
                        "name": name,
                        "bio": bio,
                        "follower_count": follower_count,
                        "engagement_rate": None,
                        "niche": niche,
                        "content_style": None,
                        "profile_url": f"https://www.tiktok.com/@{handle}",
                    })

                    if len(creators) >= max_results:
                        break
                except Exception:
                    continue

        except Exception as e:
            print(f"[TikTok] Error scraping niche '{niche}': {e}")
        finally:
            await page.close()

        return creators

    async def scrape_profile(self, url: str) -> dict | None:
        """Scrape a specific TikTok profile."""
        page = await self._new_page()
        try:
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(3000)

            # Extract handle from URL
            handle = url.split("/@")[-1].split("?")[0].strip("/")

            # Try to get profile info
            name = handle
            bio = ""
            follower_count = 0

            # Get name
            name_el = await page.query_selector('[data-e2e="user-subtitle"], [class*="ShareTitle"] h1, h1[data-e2e="user-title"]')
            if name_el:
                name = (await name_el.inner_text()).strip()

            # Get bio
            bio_el = await page.query_selector('[data-e2e="user-bio"], [class*="ShareDesc"]')
            if bio_el:
                bio = (await bio_el.inner_text()).strip()

            # Get follower count
            follower_el = await page.query_selector('[data-e2e="followers-count"], [title*="Followers"]')
            if follower_el:
                text = (await follower_el.inner_text()).strip()
                follower_count = self._parse_count(text)

            return {
                "platform": self.PLATFORM,
                "handle": handle,
                "name": name,
                "bio": bio,
                "follower_count": follower_count,
                "engagement_rate": None,
                "niche": None,
                "content_style": None,
                "profile_url": url,
            }

        except Exception as e:
            print(f"[TikTok] Error scraping profile '{url}': {e}")
            return None
        finally:
            await page.close()

    @staticmethod
    def _parse_count(text: str) -> int:
        """Parse text like '1.5M' or '500K' into an integer."""
        text = text.strip().upper()
        match = re.match(r"([\d.]+)\s*([KMB])?", text)
        if not match:
            return 0
        num = float(match.group(1))
        suffix = match.group(2)
        if suffix == "K":
            num *= 1_000
        elif suffix == "M":
            num *= 1_000_000
        elif suffix == "B":
            num *= 1_000_000_000
        return int(num)
