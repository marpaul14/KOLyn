"""Creator analysis and similarity matching using Claude."""

import anthropic

from kolyn.ai.memory import Memory
from kolyn.database import Database


class CreatorAnalyzer:
    """Analyzes creators and finds similar ones using Claude AI."""

    def __init__(self, api_key: str, db: Database, memory: Memory):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.db = db
        self.memory = memory

    def analyze_creator(self, creator: dict) -> str:
        """Analyze a creator's content style and approach using Claude."""
        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=800,
            messages=[
                {
                    "role": "user",
                    "content": f"""Analyze this creator/influencer profile and describe their:
1. Content style and tone
2. Target audience
3. Content themes/categories
4. Posting approach
5. Unique value proposition

Creator info:
- Platform: {creator.get('platform', 'unknown')}
- Handle: @{creator.get('handle', 'unknown')}
- Name: {creator.get('name', 'unknown')}
- Bio: {creator.get('bio', 'No bio available')}
- Followers: {creator.get('follower_count', 'unknown')}
- Niche: {creator.get('niche', 'unknown')}

Provide a concise analysis.""",
                }
            ],
        )

        analysis = response.content[0].text

        # Update the creator's content_style in the database
        if creator.get("platform") and creator.get("handle"):
            creator["content_style"] = analysis[:500]
            self.db.save_creator(creator)

        return analysis

    def find_similar(self, target_creator: dict, max_results: int = 5) -> str:
        """Find creators similar to the target from the database."""
        # Get all creators from the database
        all_creators = self.db.get_all_creators(limit=100)

        if not all_creators:
            return "No creators in the database yet. Use `/kolyn-scrape` to discover creators first, then I can find similar ones."

        # Build a comparison prompt for Claude
        creators_text = "\n".join(
            f"- @{c['handle']} on {c['platform']}: {c.get('name', 'N/A')} | "
            f"Followers: {c.get('follower_count', 'N/A')} | "
            f"Niche: {c.get('niche', 'N/A')} | "
            f"Style: {c.get('content_style', 'Not analyzed yet')[:150]}"
            for c in all_creators
            if not (c["platform"] == target_creator.get("platform")
                    and c["handle"] == target_creator.get("handle"))
        )

        if not creators_text:
            return "No other creators in the database to compare against."

        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1200,
            messages=[
                {
                    "role": "user",
                    "content": f"""I want to find creators similar to this target creator:

Target Creator:
- Platform: {target_creator.get('platform', 'unknown')}
- Handle: @{target_creator.get('handle', 'unknown')}
- Name: {target_creator.get('name', 'unknown')}
- Bio: {target_creator.get('bio', 'No bio')}
- Followers: {target_creator.get('follower_count', 'unknown')}
- Niche: {target_creator.get('niche', 'unknown')}
- Content Style: {target_creator.get('content_style', 'Not analyzed')}

Creators in our database:
{creators_text}

Rank the top {max_results} most similar creators and explain WHY they are similar
(content style, audience overlap, niche alignment, approach).
If none are very similar, say so and suggest what types of creators to look for.""",
                }
            ],
        )

        result = response.content[0].text

        # Save interaction
        self.memory.remember_conversation(
            user_id="system",
            user_message=f"Find creators similar to @{target_creator.get('handle')}",
            assistant_response=result[:300],
            command="similar",
        )

        return result
