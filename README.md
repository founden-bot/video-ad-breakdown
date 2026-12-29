# video-ad-breakdown

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/founden-bot/video-ad-breakdown/blob/main/video_ad_breakdown.ipynb)
[![Web Tool](https://img.shields.io/badge/No--Code%20Web%20Tool-suprsonic.ai%2Fad--breakdown-004BE6)](https://suprsonic.ai/ad-breakdown?utm_source=video-ad-breakdown&utm_medium=github)
[![npm](https://img.shields.io/badge/npm-video--ad--breakdown-CB3837)](https://www.npmjs.com/package/video-ad-breakdown)
[![Hugging Face Space](https://img.shields.io/badge/HF%20Space-suprsonic%2Fvideo--ad--breakdown-FFD21E)](https://huggingface.co/spaces/suprsonic/video-ad-breakdown)

Bulk reverse-engineer competitor **TikTok, Instagram Reels, YouTube Shorts, YouTube, and Facebook video ads** into structured **hooks, clean scripts, timestamps, pacing metrics, and scene-by-scene storyboards**.

Built for performance-marketing agencies, UGC creative strategists, and e-commerce brands that want structured teardown spreadsheets (CSV, Markdown creative briefs, JSON) instead of rewatching ads manually or paying $150/month for seat-locked ad spy tools.

> **Prefer no-code in the browser?** Paste 1 to 100 ad URLs directly at **[suprsonic.ai/ad-breakdown](https://suprsonic.ai/ad-breakdown?utm_source=video-ad-breakdown&utm_medium=github)** (try 1 ad free with no account, or export bulk CSV / Markdown briefs).

## What comes back for every ad

- **Hook tear-down (0-3s):** `spoken_hook`, `visual_hook`, opening `on_screen_text`, `hook_type` (Pattern interrupt, Contrarian claim, Pain point callout, Curiosity gap, etc.), and `why_it_works`.
- **Script & CTA:** narrative `framework` (`Hook -> Problem -> Solution -> Proof -> CTA`), clean `spoken_script`, verbatim `on_screen_copy`, `key_claims`, and structured `cta` (`spoken`, `on_screen`, `offer`, `timestamp_seconds`).
- **Pacing metrics:** `scene_count`, `avg_scene_seconds`, `first_cut_seconds`, `words_per_minute`, and `energy_arc`.
- **Scene-by-scene storyboard:** chronological shots with `timestamp`, `beat`, `shot_type`, `visual`, `on_screen_text`, and `spoken` dialogue.
- **Full timestamped transcript + time-stamped frame contact sheets.**

## Quick start (CLI)

```bash
pip install git+https://github.com/founden-bot/video-ad-breakdown.git
export SUPRSONIC_API_KEY="omk_..."
```

Or use Suprsonic's official Python SDK directly from PyPI (`pip install suprsonic>=0.3.19` and call `client.ad_breakdown(url=...)`), or run zero-install in Node.js (`npx video-ad-breakdown <url>` via [npm](https://www.npmjs.com/package/video-ad-breakdown)).

Get a free API key with **25 free credits (3 full ad breakdowns, no card)** at [suprsonic.ai/get-api-key](https://suprsonic.ai/get-api-key?utm_source=video-ad-breakdown&utm_medium=github). After that, buy prepaid Stripe credit packs once ($9 for 500 credits = 62 ads, $29 for 2,500 credits = 312 ads, no subscription, valid for 12 months).

### Break down a single ad

```bash
video-ad-breakdown "https://www.tiktok.com/@brand/video/7400000000000000000"
```

### Bulk break down 20+ competitor ads to CSV + Notion Markdown

Put one URL per line in `ads.txt` (TikTok, Instagram Reels, YouTube, Facebook):

```bash
video-ad-breakdown \
  --file ads.txt \
  --context "DTC skincare brand comparing 3-second problem-agitation hooks" \
  --csv ad_teardowns.csv \
  --scenes-csv ad_scenes.csv \
  --md creative_briefs.md \
  --json ad_breakdowns.json
```

## Quick start (Python)

```python
from video_ad_breakdown import breakdown_url, breakdown_many, export_csv

ad = breakdown_url(
    "https://www.instagram.com/reel/Dgp13DsOpLr/",
    context="DTC supplement brand analyzing UGC hooks",
)
print(ad["hook"]["hook_type"], "->", ad["hook"]["spoken_hook"])
print(ad["pacing"])
for scene in ad["scenes"]:
    print(scene["timestamp"], scene["beat"], scene["visual"])
```

## Zero-install Google Colab notebook

Click **[Open in Colab](https://colab.research.google.com/github/founden-bot/video-ad-breakdown/blob/main/video_ad_breakdown.ipynb)** to paste competitor TikTok, Reels, or YouTube ad URLs in your browser and download `ad_teardowns.csv`, `ad_scenes.csv`, and `creative_briefs.md`.

## n8n & Make.com automation

Download 1-click workflow JSON templates for feeding competitor ad URLs from Airtable, Notion, or Google Sheets directly into Suprsonic:

- [n8n workflow JSON](https://suprsonic.ai/integrations/n8n?utm_source=video-ad-breakdown&utm_medium=github)
- [Make.com scenario blueprint](https://suprsonic.ai/integrations/make?utm_source=video-ad-breakdown&utm_medium=github)
- [REST API reference (`POST /v1/video/ad-breakdown`)](https://suprsonic.ai/apis/ad-breakdown?utm_source=video-ad-breakdown&utm_medium=github)

## Pricing

- **8 credits per ad breakdown** ($0 on failed downloads or private posts)
- **25 free credits on signup** (3 full ads, no card required)
- **One-time Stripe packs (no subscription):** [$9 Starter Pack (500 cr = 62 ads)](https://suprsonic.ai/get-api-key?buy_pack=starter_500&sent_by=ad_breakdown&utm_source=video-ad-breakdown&utm_medium=github) · [$29 Developer Pack (2,500 cr = 312 ads)](https://suprsonic.ai/get-api-key?buy_pack=dev_29&sent_by=ad_breakdown&utm_source=video-ad-breakdown&utm_medium=github) · [$290 Pro Annual Pass (24,000 cr = 3,000 ads, +17% bonus)](https://suprsonic.ai/get-api-key?buy_pack=annual_pro_290&sent_by=ad_breakdown&utm_source=video-ad-breakdown&utm_medium=github)
- **Zero-login live tester & briefs:** Try Suprsonic capabilities without signing up in the [Interactive API Playground](https://suprsonic.ai/playground?utm_source=video-ad-breakdown&utm_medium=github) or browse [Developer Briefs](https://suprsonic.ai/briefs?utm_source=video-ad-breakdown&utm_medium=github).

## License

MIT

## Run in Docker (`linux/amd64` & `linux/arm64`)

Run bulk video ad creative breakdowns anywhere (local Mac/Linux, CI, n8n, or cloud jobs) with zero Python setup:

```bash
docker run --rm \
  -v "$PWD:/work" \
  -e SUPRSONIC_API_KEY="omk_your_key" \
  suprsonicai/video-ad-breakdown https://www.youtube.com/watch?v=jNQXAC9IVRw --format markdown
```

- **Docker Hub:** `suprsonicai/video-ad-breakdown:latest`
- **GHCR:** `ghcr.io/founden-bot/video-ad-breakdown:latest`
- **No-code web tool:** [suprsonic.ai/ad-breakdown](https://suprsonic.ai/ad-breakdown?utm_source=dockerhub&utm_medium=video-ad-breakdown)
- **Free API key (25 credits, no card):** [suprsonic.ai/get-api-key](https://suprsonic.ai/get-api-key?utm_source=dockerhub&utm_medium=video-ad-breakdown)
- **Pro Annual Pass ($290 for 24,000 credits valid for 12 months, save $58):** [suprsonic.ai/get-api-key?buy_pack=annual_pro_290](https://suprsonic.ai/get-api-key?buy_pack=annual_pro_290&utm_source=dockerhub&utm_medium=video-ad-breakdown)

## 1-Click Login, Official MCP OCI Containers & Self-Serve Pricing

- **1-click terminal login (saves `~/.config/suprsonic/key`, 25 free credits, no card):** `uvx suprsonic login`
- **Multi-arch Docker & Official MCP Registry OCI:** `docker run --rm -i suprsonicai/video-mcp-server` (plus `suprsonicai/mcp-server`, `voice-mcp-server`, `video-mcp-server` with 1-click in-chat device login)
- **Scale on Stripe (failed calls cost $0):** [Start 7-day Pro trial ($0 today, then $29/mo)](https://suprsonic.ai/app/subscription?plan=pro&sent_by=video_ad_breakdown&screen_hint=signup) | [$9 Starter Pack (500 cr)](https://suprsonic.ai/get-api-key?buy_pack=starter_500&utm_source=github&utm_medium=video_ad_breakdown) | [$29 Developer Pack (2,500 cr)](https://suprsonic.ai/get-api-key?buy_pack=dev_29&utm_source=github&utm_medium=video_ad_breakdown) | [$290 Pro Annual Pass (24,000 cr)](https://suprsonic.ai/get-api-key?buy_pack=annual_pro_290&utm_source=github&utm_medium=video_ad_breakdown)
