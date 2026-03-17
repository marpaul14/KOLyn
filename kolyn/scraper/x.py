"""X (Twitter) creator scraper."""

import re

from .base import BaseScraper


class XScraper(BaseScraper):
    PLATFORM = "x"

    async def scrape_by_niche(self, niche: str, max_results: int = 10) -> list[dict]:
        """Search X for creators/accounts in a given niche.

        Note: X heavily restricts scraping. This uses the public search page
        which may require login for full results. For production use, consider
        the X API (paid) for reliable access.
        """
        page = await self._new_page()
        creators = []
        try:
            # Search for people (users) matching the niche
            search_url = f"https://x.com/search?q={niche}&src=typed_query&f=user"
            await page.goto(search_url, wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(5000)

            # Try to find user cells in search results
            user_cells = await page.query_selector_all('[data-testid="UserCell"], [data-testid="cellInnerDiv"]')

            seen_handles = set()
            for cell in user_cells[:max_results * 2]:
                try:
                    # Find the profile link within the cell
                    links = await cell.query_selector_all('a[href*="/"]')
                    handle = None
                    for link in links:
                        href = await link.get_attribute("href")
                        if href and href.startswith("/") and "/" not in href.strip("/"):
                            handle = href.strip("/")
                            break

                    if not handle or handle in seen_handles:
                        continue
                    seen_handles.add(handle)

                    # Get text content
                    text = await cell.inner_text()
                    lines = [l.strip() for l in text.split("\n") if l.strip()]

                    name = lines[0] if lines else handle
                    bio = ""
                    follower_count = 0

                    # Try to find bio and follower info
                    for line in lines:
                        match = re.search(r"([\d.]+)\s*([KMB])?\s*(followers|Followers)", line, re.IGNORECASE)
                        if match:
                            num = float(match.group(1))
                            suffix = (match.group(2) or "").upper()
                            if suffix == "K":
                                num *= 1_000
                            elif suffix == "M":
                                num *= 1_000_000
                            elif suffix == "B":
                                num *= 1_000_000_000
                            follower_count = int(num)
                        elif len(line) > 20 and not bio:
                            bio = line

                    creators.append({
                        "platform": self.PLATFORM,
                        "handle": handle,
                        "name": name,
                        "bio": bio,
                        "follower_count": follower_count,
                        "engagement_rate": None,
                        "niche": niche,
                        "content_style": None,
                        "profile_url": f"https://x.com/{handle}",
                    })

                    if len(creators) >= max_results:
                        break
                except Exception:
                    continue

        except Exception as e:
            print(f"[X] Error scraping niche '{niche}': {e}")
        finally:
            await page.close()

        return creators

    async def scrape_profile(self, url: str) -> dict | None:
        """Scrape a specific X/Twitter profile."""
        page = await self._new_page()
        try:
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(5000)

            # Extract handle from URL
            handle = url.rstrip("/").split("/")[-1].split("?")[0]

            name = handle
            bio = ""
            follower_count = 0

            # Get name
            name_el = await page.query_selector('[data-testid="UserName"] span, [data-testid="UserProfileHeader_Items"]')
            if name_el:
                name = (await name_el.inner_text()).strip().split("\n")[0]

            # Get bio
            bio_el = await page.query_selector('[data-testid="UserDescription"]')
            if bio_el:
                bio = (await bio_el.inner_text()).strip()

            # Get follower count from the followers link
            follower_el = await page.query_selector('a[href*="/verified_followers"] span, a[href*="/followers"] span')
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
            print(f"[X] Error scraping profile '{url}': {e}")
            return None
        finally:
            await page.close()

    @staticmethod
    def _parse_count(text: str) -> int:
        """Parse text like '1.5M' or '500K' into an integer."""
        text = text.strip().upper().replace(",", "")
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
