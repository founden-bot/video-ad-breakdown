"""CLI entrypoint for `video-ad-breakdown`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .client import VERSION, breakdown_many, export_csv, export_markdown, export_scenes_csv, parse_urls


def main(argv: list[str] | None = None, *, via: str = f"video-ad-breakdown/{VERSION}") -> int:
    parser = argparse.ArgumentParser(
        prog="video-ad-breakdown",
        description="Reverse-engineer TikTok, Instagram Reels, and YouTube ads into hooks, scripts, pacing, and scenes.",
    )
    parser.add_argument("urls", nargs="*", help="One or more competitor video ad URLs.")
    parser.add_argument("-f", "--file", help="Path to a .txt or .csv file containing ad URLs.")
    parser.add_argument("-c", "--context", help="Optional creative strategy context (category, buyer, angle).")
    parser.add_argument("--frames", type=int, default=24, help="Visual frames sampled per ad (4-48, default 24).")
    parser.add_argument("--language", help="Spoken language code (e.g. en, es). Auto-detected if omitted.")
    parser.add_argument("--concurrency", type=int, default=3, help="Parallel breakdowns (1-6, default 3).")
    parser.add_argument("--csv", dest="csv_out", help="Write one-row-per-ad CSV to this path.")
    parser.add_argument("--scenes-csv", dest="scenes_out", help="Write scene-by-scene storyboard CSV to this path.")
    parser.add_argument("--md", dest="md_out", help="Write Markdown creative brief to this path.")
    parser.add_argument("--json", dest="json_out", help="Write raw structured JSON to this path.")
    parser.add_argument("--api-key", help="Suprsonic API key (or set SUPRSONIC_API_KEY).")
    args = parser.parse_args(argv)

    collected: list[str] = list(args.urls)
    if args.file:
        collected.extend(parse_urls(Path(args.file).read_text(encoding="utf-8")))
    urls = parse_urls("\n".join(collected))
    if not urls:
        parser.print_help(sys.stderr)
        return 2

    results = breakdown_many(
        urls,
        api_key=args.api_key,
        frames=args.frames,
        language=args.language,
        context=args.context,
        concurrency=args.concurrency,
        user_agent=via,
    )

    ok_count = sum(1 for r in results if r.ok)
    for r in results:
        if r.ok and r.data:
            hook = r.data.get("hook") or {}
            pacing = r.data.get("pacing") or {}
            print(f"[OK] {r.data.get('platform')} | {r.data.get('title') or r.url}")
            print(f"     Hook ({hook.get('hook_type')}): {hook.get('spoken_hook') or hook.get('visual_hook')}")
            print(f"     Pacing: {pacing.get('scene_count')} scenes, {pacing.get('avg_scene_seconds')}s avg cut, {pacing.get('words_per_minute')} WPM")
        else:
            print(f"[FAIL] {r.url}: {r.error}", file=sys.stderr)
            if r.payment_url:
                print(f"       Top up credits on Stripe: {r.payment_url}", file=sys.stderr)

    if args.csv_out:
        Path(args.csv_out).write_text(export_csv(results), encoding="utf-8")
    if args.scenes_out:
        Path(args.scenes_out).write_text(export_scenes_csv(results), encoding="utf-8")
    if args.md_out:
        Path(args.md_out).write_text(export_markdown(results), encoding="utf-8")
    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps([{"url": r.url, "ok": r.ok, "data": r.data, "error": r.error} for r in results], indent=2),
            encoding="utf-8",
        )
    if not any([args.csv_out, args.scenes_out, args.md_out, args.json_out]) and ok_count == 1:
        print("\n" + export_markdown(results))

    return 0 if ok_count == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
