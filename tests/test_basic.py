"""Basic smoke tests for KOLyn."""

import os
import sys
import tempfile

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kolyn.database import Database
from kolyn.utils.helpers import detect_platform, extract_handle, format_number


def test_database():
    """Test database creation and basic operations."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    try:
        db = Database(db_path)

        # Test save creator
        creator_id = db.save_creator({
            "platform": "tiktok",
            "handle": "testcreator",
            "name": "Test Creator",
            "bio": "I make test content",
            "follower_count": 100000,
            "niche": "testing",
        })
        assert creator_id > 0

        # Test search
        results = db.search_creators(platform="tiktok")
        assert len(results) == 1
        assert results[0]["handle"] == "testcreator"

        # Test niche search
        results = db.search_creators(niche="testing")
        assert len(results) == 1

        # Test upsert (same platform+handle updates instead of inserting)
        db.save_creator({
            "platform": "tiktok",
            "handle": "testcreator",
            "name": "Updated Name",
            "follower_count": 200000,
        })
        results = db.search_creators(platform="tiktok")
        assert len(results) == 1
        assert results[0]["name"] == "Updated Name"
        assert results[0]["follower_count"] == 200000

        # Test conversation
        db.save_conversation("U123", "hello", "Hi there!", slack_channel_id="C456", command="ask")
        convos = db.get_recent_conversations()
        assert len(convos) == 1

        # Test insights
        db.save_insight("strategy", "We need more tech creators", "team_meeting")
        insights = db.get_insights()
        assert len(insights) == 1

        print("  Database tests: PASSED")
    finally:
        os.unlink(db_path)


def test_detect_platform():
    """Test platform detection from URLs."""
    assert detect_platform("https://www.tiktok.com/@user") == "tiktok"
    assert detect_platform("https://www.instagram.com/user/") == "instagram"
    assert detect_platform("https://www.youtube.com/@channel") == "youtube"
    assert detect_platform("https://youtu.be/abc123") == "youtube"
    assert detect_platform("https://x.com/user") == "x"
    assert detect_platform("https://twitter.com/user") == "x"
    assert detect_platform("https://example.com") is None
    print("  Platform detection tests: PASSED")


def test_extract_handle():
    """Test handle extraction from URLs."""
    assert extract_handle("https://www.tiktok.com/@charlidamelio") == "charlidamelio"
    assert extract_handle("https://www.instagram.com/therock/") == "therock"
    assert extract_handle("https://www.youtube.com/@MrBeast") == "MrBeast"
    assert extract_handle("https://x.com/elonmusk") == "elonmusk"
    print("  Handle extraction tests: PASSED")


def test_format_number():
    """Test number formatting."""
    assert format_number(500) == "500"
    assert format_number(1500) == "1.5K"
    assert format_number(1500000) == "1.5M"
    assert format_number(None) == "N/A"
    print("  Number formatting tests: PASSED")


if __name__ == "__main__":
    print("Running KOLyn tests...\n")
    test_database()
    test_detect_platform()
    test_extract_handle()
    test_format_number()
    print("\nAll tests passed!")
