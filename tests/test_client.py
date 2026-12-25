"""Unit tests for video-ad-breakdown client and exports."""

import json
from unittest.mock import MagicMock, patch

from video_ad_breakdown.client import breakdown_many, export_csv, export_markdown, export_scenes_csv, parse_urls


def test_parse_urls_dedupes():
    raw = "https://www.tiktok.com/@a/video/1, https://www.instagram.com/reel/abc/\nhttps://www.tiktok.com/@a/video/1."
    assert parse_urls(raw) == ["https://www.tiktok.com/@a/video/1", "https://www.instagram.com/reel/abc/"]


def test_breakdown_many_polls_and_exports():
    processing = json.dumps({"success": True, "data": {"status": "processing", "retry_after_seconds": 0}}).encode()
    done = json.dumps({
        "success": True,
        "credits_used": 8,
        "data": {
            "status": "done",
            "platform": "TikTok",
            "title": "Test Ad",
            "duration_seconds": 25.0,
            "creative_format": "UGC talking head",
            "summary": "Skincare UGC ad.",
            "hook": {
                "hook_type": "Contrarian claim",
                "spoken_hook": "Stop using harsh cleansers.",
                "visual_hook": "Creator tosses bottle.",
                "on_screen_text": "STOP USING THIS",
                "why_it_works": "Instant pattern interrupt.",
            },
            "script": {
                "framework": "Hook -> Problem -> CTA",
                "spoken_script": "Stop using harsh cleansers. Try ours.",
                "on_screen_copy": ["STOP USING THIS"],
                "key_claims": ["Gentle pH"],
                "cta": {"spoken": "Tap below", "on_screen": "SHOP NOW", "offer": "20% off", "timestamp_seconds": 22.0},
            },
            "pacing": {"scene_count": 1, "avg_scene_seconds": 25.0, "first_cut_seconds": 2.0, "words_per_minute": 140, "energy_arc": "Fast"},
            "scenes": [{"scene_number": 1, "start_seconds": 0.0, "end_seconds": 2.0, "timestamp": "0:00-0:02", "beat": "Hook", "shot_type": "Close-up", "visual": "Bottle drop", "on_screen_text": "STOP USING THIS", "spoken": "Stop using harsh cleansers."}],
            "transcript": "[0:00] Stop using harsh cleansers.",
        },
    }).encode()

    resp1 = MagicMock()
    resp1.read.return_value = processing
    resp1.__enter__.return_value = resp1
    resp2 = MagicMock()
    resp2.read.return_value = done
    resp2.__enter__.return_value = resp2

    with patch("urllib.request.urlopen", side_effect=[resp1, resp2]), patch("time.sleep"):
        results = breakdown_many(["https://www.tiktok.com/@a/video/1"], api_key="omk_test")

    assert len(results) == 1 and results[0].ok and results[0].credits_used == 8
    assert "STOP USING THIS" in export_csv(results)
    assert "Bottle drop" in export_scenes_csv(results)
    assert "### Storyboard" in export_markdown(results)
