"""Progressive learning — stores and retrieves conversation history and team insights."""

from kolyn.database import Database


class Memory:
    """Manages KOLyn's progressive learning by storing and retrieving past interactions."""

    def __init__(self, db: Database):
        self.db = db

    def remember_conversation(self, user_id: str, user_message: str,
                              assistant_response: str, channel_id: str = None,
                              command: str = None):
        """Store a conversation for future reference."""
        self.db.save_conversation(
            slack_user_id=user_id,
            user_message=user_message,
            assistant_response=assistant_response,
            slack_channel_id=channel_id,
            command=command,
        )

    def remember_insight(self, category: str, insight: str, source: str = None):
        """Store a team insight or learning."""
        self.db.save_insight(category=category, insight=insight, source=source)

    def get_context(self, limit: int = 15) -> str:
        """Build a context string from recent conversations and insights for Claude."""
        parts = []

        # Recent conversations
        convos = self.db.get_recent_conversations(limit=limit)
        if convos:
            parts.append("=== Recent Team Conversations ===")
            for c in convos:
                parts.append(f"User asked: {c['user_message']}")
                parts.append(f"KOLyn answered: {c['assistant_response'][:200]}")
                parts.append("")

        # Team insights
        insights = self.db.get_insights(limit=10)
        if insights:
            parts.append("=== Team Knowledge Base ===")
            for i in insights:
                parts.append(f"[{i['category']}] {i['insight']}")

        # Creator stats
        creators = self.db.get_all_creators(limit=10)
        if creators:
            parts.append(f"\n=== {len(creators)} creators in database ===")
            for c in creators:
                parts.append(f"- {c['name']} (@{c['handle']}) on {c['platform']} — {c.get('niche', 'unknown')} niche")

        return "\n".join(parts) if parts else "No previous context available yet."
