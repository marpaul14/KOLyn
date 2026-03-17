"""Instagram creator scraper."""

import re

from .base import BaseScraper


class InstagramScraper(BaseScraper):
    PLATFORM = "instagram"

    async def scrape_by_niche(self, niche: str, max_results: int = 10) -> list[dict]:
        """Search Instagram for creators by exploring hashtag pages."""
        page = await self._new_page()
        creators = []
        try:
            # Instagram doesn't have a direct user search page accessible without login,
            # so we explore the hashtag page to find creators posting in the niche
            tag = niche.replace(" ", "").lower()
            search_url = f"https://www.instagram.com/explore/tags/{tag}/"
            await page.goto(search_url, wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(3000)

            # Find post links from the hashtag page
            post_links = await page.query_selector_all('a[href*="/p/"], a[href*="/reel/"]')
            seen_handles = set()

            for link in post_links[:max_results * 3]:
                if len(creators) >= max_results:
                    break
                try:
                    href = await link.get_attribute("href")
                    if not href:
                        continue

                    # Visit the post to find the creator
                    post_page = await self._new_page()
                    try:
                        await post_page.goto(
                            f"https://www.instagram.com{href}",
                            wait_until="networkidle",
                            timeout=20000,
                        )
                        await post_page.wait_for_timeout(2000)

                        # Get the poster's handle
                        handle_el = await post_page.query_selector(
                            'a[class*="ProfileLink"], header a[href*="/"], article a[role="link"]'
                        )
                        if not handle_el:
                            continue

                        handle_href = await handle_el.get_attribute("href")
                        if not handle_href:
                            continue

                        handle = handle_href.strip("/").split("/")[-1]
                        if not handle or handle in seen_handles:
                            continue
                        seen_handles.add(handle)

                        creators.append({
                            "platform": self.PLATFORM,
                            "handle": handle,
                            "name": handle,
                            "bio": "",
                            "follower_count": 0,
                            "engagement_rate": None,
                            "niche": niche,
                            "content_style": None,
                            "profile_url": f"https://www.instagram.com/{handle}/",
                        })
                    finally:
                        await post_page.close()

                except Exception:
                    continue

        except Exception as e:
            print(f"[Instagram] Error scraping niche '{niche}': {e}")
        finally:
            await page.close()

        return creators

    async def scrape_profile(self, url: str) -> dict | None:
        """Scrape a specific Instagram profile."""
        page = await self._new_page()
        try:
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(3000)

            # Extract handle from URL
            handle = url.rstrip("/").split("/")[-1].split("?")[0]

            name = handle
            bio = ""
            follower_count = 0

            # Try to get the profile name
            name_el = await page.query_selector('header section span, meta[property="og:title"]')
            if name_el:
                tag_name = await name_el.evaluate("el => el.tagName")
                if tag_name == "META":
                    name = await name_el.get_attribute("content") or handle
                else:
                    name = (await name_el.inner_text()).strip() or handle

            # Try to get bio from meta description
            meta_desc = await page.query_selector('meta[name="description"], meta[property="og:description"]')
            if meta_desc:
                content = await meta_desc.get_attribute("content") or ""
                bio = content

                # Try to parse follower count from meta description
                # Format: "123K Followers, 456 Following, 789 Posts - ..."
                match = re.search(r"([\d,.]+)\s*([KkMmBb])?\s*Followers", content)
                if match:
                    num_str = match.group(1).replace(",", "")
                    num = float(num_str)
                    suffix = (match.group(2) or "").upper()
                    if suffix == "K":
                        num *= 1_000
                    elif suffix == "M":
                        num *= 1_000_000
                    elif suffix == "B":
                        num *= 1_000_000_000
                    follower_count = int(num)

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
            print(f"[Instagram] Error scraping profile '{url}': {e}")
            return None
        finally:
            await page.close()
