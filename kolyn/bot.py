"""KOLyn Slack Bot — main entry point and command routing."""

import asyncio
import logging
import threading

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from kolyn.config import settings
from kolyn.database import Database
from kolyn.ai.memory import Memory
from kolyn.ai.assistant import Assistant
from kolyn.ai.analyzer import CreatorAnalyzer
from kolyn.scraper.tiktok import TikTokScraper
from kolyn.scraper.instagram import InstagramScraper
from kolyn.scraper.youtube import YouTubeScraper
from kolyn.scraper.x import XScraper
from kolyn.utils.helpers import detect_platform, format_number, truncate

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("kolyn")

# Initialize components
db = Database(settings.database_path)
memory = Memory(db)
assistant = Assistant(api_key=settings.anthropic_api_key, memory=memory)
analyzer = CreatorAnalyzer(api_key=settings.anthropic_api_key, db=db, memory=memory)

SCRAPERS = {
    "tiktok": TikTokScraper,
    "instagram": InstagramScraper,
    "youtube": YouTubeScraper,
    "x": XScraper,
}

# Initialize Slack app
app = App(token=settings.slack_bot_token)


def run_async(coro):
    """Run an async coroutine from sync code."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


# --- Slash Commands ---


@app.command("/kolyn-scrape")
def handle_scrape(ack, command, respond):
    """Scrape creators by platform and niche.

    Usage: /kolyn-scrape tiktok beauty
    """
    ack()
    text = command.get("text", "").strip()
    parts = text.split(maxsplit=1)

    if len(parts) < 2:
        respond(
            "Usage: `/kolyn-scrape <platform> <niche>`\n"
            "Platforms: `tiktok`, `instagram`, `youtube`, `x`\n"
            "Example: `/kolyn-scrape tiktok beauty`"
        )
        return

    platform = parts[0].lower()
    niche = parts[1]

    if platform not in SCRAPERS:
        respond(
            f"Unknown platform: `{platform}`\n"
            f"Supported: `tiktok`, `instagram`, `youtube`, `x`"
        )
        return

    respond(f"Searching for *{niche}* creators on *{platform}*... This may take a moment.")

    try:
        scraper_class = SCRAPERS[platform]
        scraper = scraper_class()
        creators = run_async(scraper.scrape_by_niche(niche, max_results=10))
        run_async(scraper.close())

        if not creators:
            respond(f"No creators found for *{niche}* on *{platform}*. The platform may be blocking automated access. Try a different search term.")
            return

        # Save to database
        for creator in creators:
            db.save_creator(creator)

        # Create scrape job record
        job_id = db.create_scrape_job(platform, niche, command.get("user_id"))
        db.complete_scrape_job(job_id, len(creators))

        # Format results
        lines = [f"Found *{len(creators)}* creators for *{niche}* on *{platform}*:\n"]
        for i, c in enumerate(creators, 1):
            followers = format_number(c.get("follower_count"))
            lines.append(
                f"{i}. *{c.get('name', c['handle'])}* (@{c['handle']}) — "
                f"{followers} followers — <{c['profile_url']}|View Profile>"
            )

        # Save interaction
        memory.remember_conversation(
            user_id=command.get("user_id", "unknown"),
            user_message=f"/kolyn-scrape {text}",
            assistant_response=f"Found {len(creators)} creators",
            channel_id=command.get("channel_id"),
            command="scrape",
        )

        respond("\n".join(lines))

    except Exception as e:
        logger.error(f"Scrape error: {e}")
        respond(f"Error during scraping: {str(e)[:200]}")


@app.command("/kolyn-similar")
def handle_similar(ack, command, respond):
    """Find creators similar to a given profile.

    Usage: /kolyn-similar https://tiktok.com/@creator
    """
    ack()
    url = command.get("text", "").strip()

    if not url or not url.startswith("http"):
        respond(
            "Usage: `/kolyn-similar <profile_url>`\n"
            "Example: `/kolyn-similar https://www.tiktok.com/@charlidamelio`"
        )
        return

    platform = detect_platform(url)
    if not platform or platform not in SCRAPERS:
        respond("Could not detect the platform from that URL. Supported: TikTok, Instagram, YouTube, X.")
        return

    respond(f"Analyzing profile and finding similar creators... This may take a moment.")

    try:
        # Scrape the target profile
        scraper = SCRAPERS[platform]()
        target = run_async(scraper.scrape_profile(url))
        run_async(scraper.close())

        if not target:
            respond("Could not scrape that profile. The platform may be blocking access or the URL may be invalid.")
            return

        # Save to DB
        db.save_creator(target)

        # Analyze the creator's style
        analysis = analyzer.analyze_creator(target)

        # Find similar creators
        similar = analyzer.find_similar(target)

        respond(
            f"*Profile Analysis for @{target['handle']}*\n\n"
            f"{analysis}\n\n"
            f"---\n\n"
            f"*Similar Creators:*\n{similar}"
        )

    except Exception as e:
        logger.error(f"Similar error: {e}")
        respond(f"Error: {str(e)[:200]}")


@app.command("/kolyn-ask")
def handle_ask(ack, command, respond):
    """Ask KOLyn anything about KOL/influencer marketing.

    Usage: /kolyn-ask How should we approach tech influencers?
    """
    ack()
    question = command.get("text", "").strip()

    if not question:
        respond("Usage: `/kolyn-ask <your question>`\nExample: `/kolyn-ask What's the best way to vet micro-influencers?`")
        return

    respond("Thinking...")

    try:
        answer = assistant.ask(
            user_message=question,
            user_id=command.get("user_id", "unknown"),
            channel_id=command.get("channel_id"),
        )
        respond(answer)
    except Exception as e:
        logger.error(f"Ask error: {e}")
        respond(f"Error: {str(e)[:200]}")


@app.command("/kolyn-gaps")
def handle_gaps(ack, command, respond):
    """Identify strategy gaps and blockers.

    Usage: /kolyn-gaps
    """
    ack()
    respond("Analyzing your team's data and conversations to identify gaps...")

    try:
        analysis = assistant.analyze_gaps(user_id=command.get("user_id", "unknown"))
        respond(f"*KOLyn Gap Analysis*\n\n{analysis}")
    except Exception as e:
        logger.error(f"Gaps error: {e}")
        respond(f"Error: {str(e)[:200]}")


@app.command("/kolyn-creators")
def handle_creators(ack, command, respond):
    """List all discovered creators.

    Usage: /kolyn-creators [platform]
    """
    ack()
    platform = command.get("text", "").strip().lower() or None

    creators = db.search_creators(platform=platform, limit=20)

    if not creators:
        msg = "No creators in the database yet. Use `/kolyn-scrape <platform> <niche>` to discover some!"
        respond(msg)
        return

    lines = [f"*Discovered Creators* ({len(creators)} shown):\n"]
    for i, c in enumerate(creators, 1):
        followers = format_number(c.get("follower_count"))
        niche = c.get("niche", "—")
        lines.append(
            f"{i}. *{c.get('name', c['handle'])}* (@{c['handle']}) on {c['platform']} — "
            f"{followers} followers — niche: {niche}"
        )

    respond("\n".join(lines))


@app.command("/kolyn-help")
def handle_help(ack, command, respond):
    """Show all available KOLyn commands."""
    ack()
    respond(
        "*KOLyn — Your AI KOL Discovery & Team Assistant*\n\n"
        "*Available Commands:*\n"
        "`/kolyn-scrape <platform> <niche>` — Find creators by niche\n"
        "  Platforms: `tiktok`, `instagram`, `youtube`, `x`\n"
        "  Example: `/kolyn-scrape tiktok beauty`\n\n"
        "`/kolyn-similar <profile_url>` — Find similar creators\n"
        "  Example: `/kolyn-similar https://www.tiktok.com/@charlidamelio`\n\n"
        "`/kolyn-ask <question>` — Ask KOLyn anything\n"
        "  Example: `/kolyn-ask What's the best way to vet micro-influencers?`\n\n"
        "`/kolyn-gaps` — Identify strategy gaps & blockers\n\n"
        "`/kolyn-creators [platform]` — List discovered creators\n"
        "  Example: `/kolyn-creators tiktok`\n\n"
        "`/kolyn-help` — Show this help message\n\n"
        "_KOLyn learns from every interaction to give better advice over time._"
    )


# --- App mention handler (for @KOLyn messages) ---


@app.event("app_mention")
def handle_mention(event, say):
    """Handle @KOLyn mentions in channels."""
    text = event.get("text", "")
    # Remove the bot mention from the text
    # Format is typically "<@BOT_ID> actual message"
    parts = text.split(">", 1)
    question = parts[1].strip() if len(parts) > 1 else text

    if not question:
        say("Hey! Ask me anything about KOL/influencer marketing, or use `/kolyn-help` to see my commands.")
        return

    try:
        answer = assistant.ask(
            user_message=question,
            user_id=event.get("user", "unknown"),
            channel_id=event.get("channel"),
        )
        say(answer)
    except Exception as e:
        logger.error(f"Mention error: {e}")
        say(f"Sorry, I hit an error: {str(e)[:200]}")


@app.event("message")
def handle_message(event, say):
    """Handle direct messages to KOLyn."""
    # Only respond to DMs (no channel_type means it's a DM)
    if event.get("channel_type") != "im":
        return

    # Ignore bot messages to prevent loops
    if event.get("bot_id"):
        return

    text = event.get("text", "").strip()
    if not text:
        return

    try:
        answer = assistant.ask(
            user_message=text,
            user_id=event.get("user", "unknown"),
            channel_id=event.get("channel"),
        )
        say(answer)
    except Exception as e:
        logger.error(f"DM error: {e}")
        say(f"Sorry, I hit an error: {str(e)[:200]}")


def main():
    """Start the KOLyn Slack bot."""
    logger.info("Starting KOLyn...")
    logger.info(f"Database: {settings.database_path}")

    handler = SocketModeHandler(app, settings.slack_app_token)
    logger.info("KOLyn is online! Listening for commands...")
    handler.start()


if __name__ == "__main__":
    main()
