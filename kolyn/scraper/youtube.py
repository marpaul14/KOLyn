"""YouTube creator scraper."""

import re

from .base import BaseScraper


class YouTubeScraper(BaseScraper):
    PLATFORM = "youtube"

    async def scrape_by_niche(self, niche: str, max_results: int = 10) -> list[dict]:
        """Search YouTube for channels/creators in a given niche."""
        page = await self._new_page()
        creators = []
        try:
            # Use YouTube search filtered to channels
            search_url = f"https://www.youtube.com/results?search_query={niche}&sp=EgIQAg%3D%3D"
            await page.goto(search_url, wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(3000)

            # Extract channel results
            channel_renderers = await page.query_selector_all("ytd-channel-renderer")

            seen_handles = set()
            for renderer in channel_renderers[:max_results]:
                try:
                    # Get channel link
                    link_el = await renderer.query_selector("a#main-link, a[href*='/@'], a[href*='/channel/']")
                    if not link_el:
                        continue
                    href = await link_el.get_attribute("href")
                    if not href:
                        continue

                    # Extract handle
                    if "/@" in href:
                        handle = href.split("/@")[-1].split("/")[0]
                    elif "/channel/" in href:
                        handle = href.split("/channel/")[-1].split("/")[0]
                    else:
                        continue

                    if handle in seen_handles:
                        continue
                    seen_handles.add(handle)

                    # Get channel name
                    name_el = await renderer.query_selector("#channel-title, yt-formatted-string#text")
                    name = (await name_el.inner_text()).strip() if name_el else handle

                    # Get subscriber count
                    sub_el = await renderer.query_selector("#subscribers, #video-count")
                    follower_count = 0
                    if sub_el:
                        sub_text = (await sub_el.inner_text()).strip()
                        follower_count = self._parse_count(sub_text)

                    # Get description snippet
                    desc_el = await renderer.query_selector("#description-container, .channel-description")
                    bio = ""
                    if desc_el:
                        bio = (await desc_el.inner_text()).strip()

                    profile_url = f"https://www.youtube.com/@{handle}" if not handle.startswith("UC") else f"https://www.youtube.com/channel/{handle}"

                    creators.append({
                        "platform": self.PLATFORM,
                        "handle": handle,
                        "name": name,
                        "bio": bio,
                        "follower_count": follower_count,
                        "engagement_rate": None,
                        "niche": niche,
                        "content_style": None,
                        "profile_url": profile_url,
                    })

                except Exception:
                    continue

        except Exception as e:
            print(f"[YouTube] Error scraping niche '{niche}': {e}")
        finally:
            await page.close()

        return creators

    async def scrape_profile(self, url: str) -> dict | None:
        """Scrape a specific YouTube channel profile."""
        page = await self._new_page()
        try:
            # Navigate to the channel's about page
            about_url = url.rstrip("/") + "/about" if "/about" not in url else url
            await page.goto(about_url, wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(3000)

            # Extract handle from URL
            if "/@" in url:
                handle = url.split("/@")[-1].split("/")[0].split("?")[0]
            elif "/channel/" in url:
                handle = url.split("/channel/")[-1].split("/")[0].split("?")[0]
            else:
                handle = url.rstrip("/").split("/")[-1].split("?")[0]

            name = handle
            bio = ""
            follower_count = 0

            # Get channel name
            name_el = await page.query_selector("yt-formatted-string#text.ytd-channel-name, #channel-name yt-formatted-string")
            if name_el:
                name = (await name_el.inner_text()).strip()

            # Get subscriber count
            sub_el = await page.query_selector("#subscriber-count, yt-formatted-string#subscriber-count")
            if sub_el:
                text = (await sub_el.inner_text()).strip()
                follower_count = self._parse_count(text)

            # Get description
            desc_el = await page.query_selector("#description-container, yt-formatted-string#description, [id='description']")
            if desc_el:
                bio = (await desc_el.inner_text()).strip()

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
            print(f"[YouTube] Error scraping profile '{url}': {e}")
            return None
        finally:
            await page.close()

    @staticmethod
    def _parse_count(text: str) -> int:
        """Parse text like '1.5M subscribers' into an integer."""
        text = text.strip().upper()
        match = re.search(r"([\d.]+)\s*([KMB])?", text)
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
