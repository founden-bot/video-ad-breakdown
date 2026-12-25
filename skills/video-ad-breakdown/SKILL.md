---
name: video-ad-breakdown
description: Reverse-engineer competitor TikTok, Instagram Reels, and YouTube video ads into structured hooks, scripts, transcripts, pacing metrics, and scene-by-scene storyboards via Suprsonic.
---

# Video Ad Breakdown Skill

Use this skill when a user asks to tear down, reverse-engineer, or analyze competitor TikTok, Instagram Reels, YouTube, or Facebook video ads into hooks, scripts, pacing metrics, or scene-by-scene UGC briefs.

## Preferred execution

1. Install if missing: `pip install git+https://github.com/founden-bot/video-ad-breakdown.git` (or `pip install suprsonic>=0.3.19`)
2. Ensure `SUPRSONIC_API_KEY` is set (50 free credits = 6 ads at `https://suprsonic.ai/get-api-key`).
3. Run:

```bash
video-ad-breakdown \
  "<ad_url_1>" "<ad_url_2>" \
  --context "<brand/category>" \
  --csv ad_teardowns.csv \
  --scenes-csv ad_scenes.csv \
  --md creative_briefs.md
```

Or call `POST https://suprsonic.ai/v1/video/ad-breakdown` directly with `Authorization: Bearer $SUPRSONIC_API_KEY` and `{"url": "...", "frames": 24}`.
