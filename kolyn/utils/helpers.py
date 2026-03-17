"""Shared utility functions for KOLyn."""

import re
from urllib.parse import urlparse


def detect_platform(url: str) -> str | None:
    """Detect the social media platform from a URL."""
    domain_map = {
        "tiktok.com": "tiktok",
        "instagram.com": "instagram",
        "youtube.com": "youtube",
        "youtu.be": "youtube",
        "twitter.com": "x",
        "x.com": "x",
    }
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname or ""
        for domain, platform in domain_map.items():
            if domain in hostname:
                return platform
    except Exception:
        pass
    return None


def extract_handle(url: str) -> str | None:
    """Extract a creator handle/username from a profile URL."""
    parsed = urlparse(url)
    path = parsed.path.strip("/")

    if not path:
        return None

    # TikTok: /@username
    if "tiktok.com" in (parsed.hostname or ""):
        match = re.match(r"@?([\w.]+)", path)
        return match.group(1) if match else None

    # Instagram: /username/
    if "instagram.com" in (parsed.hostname or ""):
        parts = path.split("/")
        return parts[0] if parts[0] not in ("p", "reel", "stories", "explore") else None

    # YouTube: /@username or /channel/... or /c/...
    if "youtube.com" in (parsed.hostname or ""):
        match = re.match(r"@?([\w.-]+)", path)
        if match:
            return match.group(1)
        parts = path.split("/")
        if len(parts) >= 2 and parts[0] in ("channel", "c", "user"):
            return parts[1]
        return None

    # X/Twitter: /username
    if any(d in (parsed.hostname or "") for d in ("twitter.com", "x.com")):
        parts = path.split("/")
        return parts[0] if parts[0] not in ("search", "explore", "settings", "i") else None

    return None


def format_number(n: int | float | None) -> str:
    """Format a number for display (e.g., 1500000 → 1.5M)."""
    if n is None:
        return "N/A"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(int(n))


def truncate(text: str, max_length: int = 200) -> str:
    """Truncate text to a maximum length."""
    if not text or len(text) <= max_length:
        return text or ""
    return text[: max_length - 3] + "..."
