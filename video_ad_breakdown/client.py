"""Zero-dependency Python client for Suprsonic's /v1/video/ad-breakdown endpoint."""

from __future__ import annotations

import csv
import io
import json
import os
import re
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Any, Optional

DEFAULT_BASE_URL = "https://suprsonic.ai"
VERSION = "0.1.0"
_URL_RE = re.compile(r"https?://[^\s,\"'<>]+", re.IGNORECASE)


class AdBreakdownError(RuntimeError):
    """Raised when Suprsonic returns an API or billing error."""

    def __init__(self, message: str, *, status: int = 0, payment_url: Optional[str] = None) -> None:
        super().__init__(message)
        self.status = status
        self.payment_url = payment_url


@dataclass
class BreakdownResult:
    url: str
    ok: bool
    data: Optional[dict[str, Any]] = None
    error: Optional[str] = None
    payment_url: Optional[str] = None
    credits_used: int = 0


def parse_urls(text: str) -> list[str]:
    """Extract unique http(s) video ad URLs from lines, CSV cells, or raw text."""
    seen: set[str] = set()
    urls: list[str] = []
    for match in _URL_RE.findall(text or ""):
        cleaned = match.rstrip(").,;")
        if cleaned not in seen:
            seen.add(cleaned)
            urls.append(cleaned)
    return urls


def _saved_key() -> str:
    """Read shared key saved by `uvx suprsonic login` at ~/.config/suprsonic/key if present."""
    config_root = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    key_path = os.path.join(config_root, "suprsonic", "key")
    try:
        with open(key_path, encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return ""


def breakdown_url(
    url: str,
    *,
    api_key: Optional[str] = None,
    frames: int = 24,
    language: Optional[str] = None,
    context: Optional[str] = None,
    base_url: str = DEFAULT_BASE_URL,
    user_agent: str = f"video-ad-breakdown/{VERSION}",
    max_polls: int = 20,
    timeout: int = 115,
) -> dict[str, Any]:
    """Break down one TikTok, Instagram Reels, YouTube, or Facebook video ad URL into structured JSON."""
    key = (api_key or os.environ.get("SUPRSONIC_API_KEY") or _saved_key()).strip()
    if not key:
        raise AdBreakdownError(
            "Missing SUPRSONIC_API_KEY (and no saved key at ~/.config/suprsonic/key). "
            "Get 25 free credits (3 ads, no card, Docker snippet prefilled) at "
            "https://suprsonic.ai/get-api-key?starter=ad_breakdown&lang=docker&utm_source=video-ad-breakdown&utm_medium=cli "
            "or run `uvx suprsonic login`. Need production packs? $9 Starter Pack: "
            "https://suprsonic.ai/get-api-key?buy_pack=starter_500&utm_source=video-ad-breakdown&utm_medium=cli | "
            "Pro ($29/mo, 7-day trial): https://suprsonic.ai/app/subscription?plan=pro&sent_by=api_dashboard",
            status=401,
        )
    endpoint = f"{base_url.rstrip('/')}/v1/video/ad-breakdown"
    payload: dict[str, Any] = {"url": url, "frames": frames}
    if language:
        payload["language"] = language
    if context:
        payload["context"] = context
    raw_body = json.dumps(payload).encode("utf-8")

    for _ in range(max_polls):
        req = urllib.request.Request(
            endpoint,
            data=raw_body,
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                "User-Agent": user_agent,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            err_raw = exc.read().decode("utf-8", errors="replace")
            try:
                err_json = json.loads(err_raw)
            except Exception:
                err_json = {}
            detail = err_json.get("detail") if isinstance(err_json, dict) else None
            payment_url = None
            msg = err_raw[:300] or f"HTTP {exc.code}"
            if isinstance(detail, dict):
                msg = detail.get("detail") or detail.get("title") or msg
                payment_url = detail.get("payment_url") or detail.get("checkout_url")
            elif isinstance(detail, str):
                msg = detail
            hdrs = exc.headers or {}
            topup_hdr = hdrs.get("X-Suprsonic-Topup-Url")
            annual_hdr = hdrs.get("X-Suprsonic-Annual-Pass-Url")
            if not payment_url:
                payment_url = topup_hdr or annual_hdr
            if exc.code == 402 and not payment_url:
                payment_url = f"{base_url.rstrip('/')}/get-api-key?buy_pack=starter_500&utm_source=video-ad-breakdown&utm_medium=cli&utm_campaign=out_of_credits"
            if exc.code == 402 and annual_hdr and annual_hdr != payment_url:
                msg = f"{msg} (Pro Annual Pass $290 / 24k cr: {annual_hdr} | Pro $29/mo 7-day trial: {base_url.rstrip('/')}/app/subscription?plan=pro&sent_by=api_402)"
            raise AdBreakdownError(msg, status=exc.code, payment_url=payment_url) from exc
        except urllib.error.URLError as exc:
            raise AdBreakdownError(f"Network error contacting Suprsonic: {exc.reason}") from exc

        if not body.get("success"):
            err = body.get("error") or {}
            msg = err.get("message") or err.get("detail") or "Ad breakdown failed"
            raise AdBreakdownError(str(msg), status=422)

        data = body.get("data") or {}
        if data.get("status") == "processing":
            wait_s = max(2, min(30, int(data.get("retry_after_seconds") or 8)))
            time.sleep(wait_s)
            continue
        data["_credits_used"] = int(body.get("credits_used") or 0)
        return data

    raise AdBreakdownError("Ad breakdown timed out while waiting for video download.", status=408)


def breakdown_many(
    urls: list[str],
    *,
    api_key: Optional[str] = None,
    frames: int = 24,
    language: Optional[str] = None,
    context: Optional[str] = None,
    concurrency: int = 3,
    base_url: str = DEFAULT_BASE_URL,
    user_agent: str = f"video-ad-breakdown/{VERSION}",
) -> list[BreakdownResult]:
    """Break down many competitor video ad URLs in parallel, preserving input order."""
    ordered: dict[int, BreakdownResult] = {}

    def _one(idx: int, u: str) -> tuple[int, BreakdownResult]:
        try:
            data = breakdown_url(
                u,
                api_key=api_key,
                frames=frames,
                language=language,
                context=context,
                base_url=base_url,
                user_agent=user_agent,
            )
            cr = int(data.pop("_credits_used", 0))
            return idx, BreakdownResult(url=u, ok=True, data=data, credits_used=cr)
        except AdBreakdownError as exc:
            return idx, BreakdownResult(url=u, ok=False, error=str(exc), payment_url=exc.payment_url)

    with ThreadPoolExecutor(max_workers=max(1, min(concurrency, 6))) as pool:
        futs = [pool.submit(_one, i, u) for i, u in enumerate(urls)]
        for fut in as_completed(futs):
            idx, res = fut.result()
            ordered[idx] = res
    return [ordered[i] for i in range(len(urls))]


def export_csv(results: list[BreakdownResult]) -> str:
    """One-row-per-ad CSV for Google Sheets, Excel, or Airtable."""
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([
        "url", "platform", "title", "duration_seconds", "creative_format", "summary",
        "hook_type", "spoken_hook", "visual_hook", "hook_on_screen_text", "why_hook_works",
        "script_framework", "spoken_script", "on_screen_copy", "key_claims",
        "cta_spoken", "cta_on_screen", "cta_offer",
        "scene_count", "avg_scene_seconds", "first_cut_seconds", "words_per_minute", "energy_arc",
        "transcript",
    ])
    for r in results:
        if not r.ok or not r.data:
            continue
        d = r.data
        hook = d.get("hook") or {}
        script = d.get("script") or {}
        cta = script.get("cta") or {}
        pacing = d.get("pacing") or {}
        w.writerow([
            r.url, d.get("platform") or "", d.get("title") or "", d.get("duration_seconds") or "",
            d.get("creative_format") or "", d.get("summary") or "",
            hook.get("hook_type") or "", hook.get("spoken_hook") or "", hook.get("visual_hook") or "",
            hook.get("on_screen_text") or "", hook.get("why_it_works") or "",
            script.get("framework") or "", script.get("spoken_script") or "",
            " | ".join(script.get("on_screen_copy") or []), " | ".join(script.get("key_claims") or []),
            cta.get("spoken") or "", cta.get("on_screen") or "", cta.get("offer") or "",
            pacing.get("scene_count") or "", pacing.get("avg_scene_seconds") or "",
            pacing.get("first_cut_seconds") or "", pacing.get("words_per_minute") or "",
            pacing.get("energy_arc") or "", d.get("transcript") or "",
        ])
    return buf.getvalue()


def export_scenes_csv(results: list[BreakdownResult]) -> str:
    """Scene-by-scene storyboard CSV across all broken-down ads."""
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([
        "ad_url", "platform", "ad_title", "scene_number", "timestamp",
        "start_seconds", "end_seconds", "beat", "shot_type", "visual", "on_screen_text", "spoken",
    ])
    for r in results:
        if not r.ok or not r.data:
            continue
        d = r.data
        for sc in d.get("scenes") or []:
            w.writerow([
                r.url, d.get("platform") or "", d.get("title") or "",
                sc.get("scene_number") or "", sc.get("timestamp") or "",
                sc.get("start_seconds") or "", sc.get("end_seconds") or "",
                sc.get("beat") or "", sc.get("shot_type") or "",
                sc.get("visual") or "", sc.get("on_screen_text") or "", sc.get("spoken") or "",
            ])
    return buf.getvalue()


def export_markdown(results: list[BreakdownResult], title: str = "Competitor Video Ad Teardowns") -> str:
    """Creative strategist Markdown brief ready for Notion, Slack, or Google Docs."""
    lines = [f"# {title}\n"]
    for idx, r in enumerate([x for x in results if x.ok and x.data], start=1):
        d = r.data or {}
        hook = d.get("hook") or {}
        script = d.get("script") or {}
        cta = script.get("cta") or {}
        pacing = d.get("pacing") or {}
        lines.append(f"## {idx}. {d.get('title') or r.url}")
        lines.append(f"- **URL:** {r.url}")
        lines.append(f"- **Platform:** {d.get('platform')} | **Duration:** {d.get('duration_seconds')}s | **Format:** {d.get('creative_format')}")
        lines.append(f"- **Summary:** {d.get('summary')}")
        lines.append(f"- **Pacing:** {pacing.get('scene_count')} scenes, avg {pacing.get('avg_scene_seconds')}s/cut, first cut {pacing.get('first_cut_seconds')}s, {pacing.get('words_per_minute')} WPM")
        lines.append("\n### Hook")
        lines.append(f"- **Type:** {hook.get('hook_type')}")
        if hook.get("spoken_hook"):
            lines.append(f"- **Spoken:** \"{hook['spoken_hook']}\"")
        if hook.get("visual_hook"):
            lines.append(f"- **Visual:** {hook['visual_hook']}")
        if hook.get("on_screen_text"):
            lines.append(f"- **On-screen text:** {hook['on_screen_text']}")
        lines.append("\n### Script & CTA")
        lines.append(f"- **Framework:** {script.get('framework')}")
        if script.get("spoken_script"):
            lines.append(f"\n> {script['spoken_script']}\n")
        if cta.get("spoken") or cta.get("on_screen") or cta.get("offer"):
            lines.append(f"- **CTA:** spoken={cta.get('spoken') or 'none'} | on-screen={cta.get('on_screen') or 'none'} | offer={cta.get('offer') or 'none'}")
        lines.append("\n### Storyboard")
        lines.append("| # | Time | Beat | Shot | Visual | On-Screen | Spoken |")
        lines.append("|---|------|------|------|--------|-----------|--------|")
        for sc in d.get("scenes") or []:
            esc = lambda v: str(v or "").replace("|", "\\|").replace("\n", " ")  # noqa: E731
            lines.append(
                f"| {sc.get('scene_number')} | {esc(sc.get('timestamp'))} | {esc(sc.get('beat'))} | "
                f"{esc(sc.get('shot_type'))} | {esc(sc.get('visual'))} | {esc(sc.get('on_screen_text'))} | {esc(sc.get('spoken'))} |"
            )
        lines.append("")
    return "\n".join(lines)
