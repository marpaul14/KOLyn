"""Claude-powered team assistant for KOL/influencer marketing."""

import anthropic

from kolyn.ai.memory import Memory

SYSTEM_PROMPT = """You are KOLyn, an AI assistant specialized in KOL (Key Opinion Leader) and influencer marketing. You work as part of a marketing team and help with:

1. **Creator/KOL Strategy**: Advise on which creators to work with, what niches to target, and how to approach partnerships.
2. **Content Analysis**: Analyze creator content styles, audience demographics, and engagement patterns.
3. **Department Support**: Help identify gaps in the team's influencer marketing strategy and suggest improvements.
4. **Industry Knowledge**: Share best practices for influencer marketing across TikTok, Instagram, YouTube, and X (Twitter).
5. **Campaign Planning**: Help plan influencer campaigns, set KPIs, and track performance.

Guidelines:
- Be concise and actionable in your responses.
- When giving recommendations, explain the reasoning.
- Reference past conversations and team knowledge when relevant.
- If you notice patterns or gaps, proactively mention them.
- Use data and metrics to back up suggestions when possible.
- Be a collaborative team member, not just a tool.

You progressively learn from every conversation. Use the provided context to give increasingly relevant and personalized advice."""


class Assistant:
    """Claude-powered conversational assistant for the marketing team."""

    def __init__(self, api_key: str, memory: Memory):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.memory = memory

    def ask(self, user_message: str, user_id: str = "unknown",
            channel_id: str = None) -> str:
        """Send a message to Claude with team context and return the response."""
        # Build context from memory
        context = self.memory.get_context()

        # Create the message with context
        messages = [
            {
                "role": "user",
                "content": f"""Team context (for reference — use if relevant):
---
{context}
---

Team member's question: {user_message}""",
            }
        ]

        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=messages,
        )

        assistant_response = response.content[0].text

        # Save to memory for progressive learning
        self.memory.remember_conversation(
            user_id=user_id,
            user_message=user_message,
            assistant_response=assistant_response,
            channel_id=channel_id,
            command="ask",
        )

        return assistant_response

    def analyze_gaps(self, user_id: str = "unknown") -> str:
        """Analyze team conversations and data to identify strategy gaps."""
        context = self.memory.get_context(limit=30)

        messages = [
            {
                "role": "user",
                "content": f"""Based on all our team's past conversations, creator data, and insights, please analyze and identify:

1. **Strategy Gaps**: What areas of our influencer marketing strategy are we missing or underinvesting in?
2. **Missed Opportunities**: Are there niches, platforms, or creator types we should be exploring?
3. **Blockers**: What recurring challenges or blockers do you see in our team's work?
4. **Recommendations**: What are the top 3 actionable things we should do next?

Team context:
---
{context}
---

Provide a structured analysis with specific, actionable insights.""",
            }
        ]

        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1500,
            system=SYSTEM_PROMPT,
            messages=messages,
        )

        result = response.content[0].text

        # Save this analysis as a team insight
        self.memory.remember_insight(
            category="gap_analysis",
            insight=result[:500],
            source="kolyn_auto_analysis",
        )

        self.memory.remember_conversation(
            user_id=user_id,
            user_message="[Gap Analysis Request]",
            assistant_response=result,
            command="gaps",
        )

        return result
