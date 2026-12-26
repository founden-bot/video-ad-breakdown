/**
 * Video Ad Creative Breakdown API client & exporters for Node.js (TikTok, Instagram Reels, YouTube, Facebook).
 * Zero runtime dependencies: runs on Node 18+ fetch with no proxies, no ffmpeg, and no headless browser.
 */

import { readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";

export const VERSION = "0.1.2";
export const DEFAULT_BASE_URL = "https://suprsonic.ai";
export const KEY_URL =
  "https://suprsonic.ai/get-api-key?utm_source=video-ad-breakdown&utm_medium=npm";
export const OUT_OF_CREDITS_URL =
  "https://suprsonic.ai/get-api-key?utm_source=video-ad-breakdown&utm_medium=npm&utm_campaign=out_of_credits";

const USER_AGENT = `video-ad-breakdown/${VERSION}`;

function savedKey() {
  try {
    const root = (process.env.XDG_CONFIG_HOME || "").trim() || join(homedir(), ".config");
    return readFileSync(join(root, "suprsonic", "key"), "utf8").trim();
  } catch {
    return "";
  }
}

function resolveKey(apiKey) {
  const key = (apiKey ?? process.env.SUPRSONIC_API_KEY ?? savedKey()).trim();
  if (!key) {
    throw new Error(
      `Run \`npx suprsonic-ai-sdk login\` or \`uvx suprsonic login\` (25 free credits, 3 full ad breakdowns, no card, saves ~/.config/suprsonic/key), set SUPRSONIC_API_KEY, or pass { apiKey }. Key page: ${KEY_URL}`,
    );
  }
  return key;
}

function normalizeBase(baseUrl) {
  return (baseUrl ?? DEFAULT_BASE_URL).replace(/\/+$/, "");
}

async function sleep(ms) {
  await new Promise((resolve) => setTimeout(resolve, ms));
}

async function postJson(endpoint, body, { apiKey, baseUrl, fetchImpl = globalThis.fetch } = {}) {
  const key = resolveKey(apiKey);
  const url = `${normalizeBase(baseUrl)}${endpoint}`;
  const response = await fetchImpl(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${key}`,
      "Content-Type": "application/json",
      "User-Agent": USER_AGENT,
    },
    body: JSON.stringify(body),
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok || !payload?.success) {
    const err = payload?.error ?? payload?.detail ?? {};
    const errObj = typeof err === "object" && err !== null ? err : { message: String(err) };
    const baseMsg = errObj.message || errObj.detail || errObj.title || `HTTP ${response.status}`;
    const payUrl = errObj.payment_url || (response.status === 402 ? OUT_OF_CREDITS_URL : null);
    let message = baseMsg;
    if (payUrl && !message.includes(payUrl)) {
      message = `${message} (${payUrl})`;
    }
    const error = new Error(message);
    error.status = response.status;
    error.code = errObj.code ?? null;
    error.paymentUrl = payUrl;
    throw error;
  }
  return payload;
}

/**
 * Break down one public TikTok, Instagram Reels, YouTube, or Facebook video ad into structured hook, script,
 * transcript, on-screen text, CTA, pacing metrics, and scene-by-scene storyboard (8 credits; 0 on failure).
 * Automatically polls when Suprsonic is still downloading or analyzing the video.
 */
export async function breakDownAd(url, options = {}) {
  const trimmed = String(url ?? "").trim();
  if (!trimmed) {
    throw new Error("Pass a public TikTok, Instagram Reels, YouTube, or Facebook video ad URL.");
  }
  const {
    frames = 24,
    context,
    language,
    maxWaitMs = 10 * 60 * 1000,
    apiKey,
    baseUrl,
    fetchImpl = globalThis.fetch,
    sleepImpl = sleep,
  } = options;

  const body = { url: trimmed, frames };
  if (context) body.context = context;
  if (language) body.language = language;

  let payload = await postJson("/v1/video/ad-breakdown", body, { apiKey, baseUrl, fetchImpl });
  let data = payload.data ?? {};
  const deadline = Date.now() + maxWaitMs;

  while (data.status === "processing") {
    if (Date.now() >= deadline) {
      throw new Error(`Ad breakdown timed out while processing (${trimmed})`);
    }
    const waitSeconds = Number(data.retry_after_seconds ?? 8);
    await sleepImpl(Math.max(0, Math.min(waitSeconds * 1000, deadline - Date.now())));
    payload = await postJson("/v1/video/ad-breakdown", body, { apiKey, baseUrl, fetchImpl });
    data = payload.data ?? {};
  }

  return {
    ...data,
    url: data.url ?? trimmed,
    creditsUsed: payload.credits_used ?? 0,
  };
}

/**
 * Break down a list of video ad URLs with bounded concurrency. Returns one entry per URL:
 * `{ ok: true, url, breakdown }` or `{ ok: false, url, error }`.
 */
export async function breakDownAds(urls, options = {}) {
  const cleaned = [];
  const seen = new Set();
  for (const raw of Array.isArray(urls) ? urls : []) {
    const u = String(raw ?? "").trim();
    if (u && !seen.has(u)) {
      seen.add(u);
      cleaned.push(u);
    }
  }
  const concurrency = Math.max(1, Math.min(Number(options.concurrency ?? 3), 6));
  const results = new Array(cleaned.length);
  let nextIdx = 0;

  async function worker() {
    while (nextIdx < cleaned.length) {
      const idx = nextIdx++;
      const url = cleaned[idx];
      try {
        const breakdown = await breakDownAd(url, options);
        results[idx] = { ok: true, url, breakdown };
      } catch (err) {
        results[idx] = { ok: false, url, error: err instanceof Error ? err.message : String(err) };
      }
    }
  }

  await Promise.all(Array.from({ length: Math.min(concurrency, cleaned.length) }, () => worker()));
  return results;
}

function csvCell(value) {
  const s = value === null || value === undefined ? "" : String(value);
  return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

function csvRow(cells) {
  return cells.map(csvCell).join(",");
}

/** Format an array of breakdown objects (or `breakDownAds` results) as a one-row-per-ad CSV. */
export function toCsv(items) {
  const headers = [
    "url",
    "platform",
    "title",
    "duration_seconds",
    "hook_type",
    "spoken_hook",
    "visual_hook",
    "hook_text_overlay",
    "framework",
    "cta_text",
    "scene_count",
    "avg_scene_seconds",
    "first_cut_seconds",
    "words_per_minute",
    "summary",
  ];
  const rows = [csvRow(headers)];
  for (const item of Array.isArray(items) ? items : []) {
    const b = item?.breakdown ?? item;
    if (!b || item?.ok === false) continue;
    rows.push(
      csvRow([
        b.url ?? "",
        b.platform ?? "",
        b.title ?? "",
        b.duration_seconds ?? "",
        b.hook?.hook_type ?? "",
        b.hook?.spoken_hook ?? "",
        b.hook?.visual_hook ?? "",
        b.hook?.on_screen_text ?? "",
        b.script?.framework ?? "",
        b.cta?.cta_text ?? "",
        b.pacing?.scene_count ?? "",
        b.pacing?.avg_scene_seconds ?? "",
        b.pacing?.first_cut_seconds ?? "",
        b.pacing?.words_per_minute ?? "",
        b.summary ?? "",
      ]),
    );
  }
  return `${rows.join("\n")}\n`;
}

/** Format an array of breakdowns as a scene-by-scene storyboard CSV (one row per scene). */
export function toScenesCsv(items) {
  const headers = [
    "url",
    "title",
    "scene_number",
    "start_seconds",
    "end_seconds",
    "role",
    "shot_type",
    "visual",
    "spoken",
    "on_screen_text",
  ];
  const rows = [csvRow(headers)];
  for (const item of Array.isArray(items) ? items : []) {
    const b = item?.breakdown ?? item;
    if (!b || item?.ok === false) continue;
    for (const s of Array.isArray(b.scenes) ? b.scenes : []) {
      rows.push(
        csvRow([
          b.url ?? "",
          b.title ?? "",
          s.scene_number ?? "",
          s.start_seconds ?? "",
          s.end_seconds ?? "",
          s.role ?? "",
          s.shot_type ?? "",
          s.visual ?? "",
          s.spoken ?? "",
          s.on_screen_text ?? "",
        ]),
      );
    }
  }
  return `${rows.join("\n")}\n`;
}

/** Format one or more breakdowns as a shareable Markdown Creative Brief. */
export function toMarkdown(items) {
  const list = Array.isArray(items) ? items : [items];
  const parts = ["# Video Ad Creative Breakdown\n"];
  for (const item of list) {
    const b = item?.breakdown ?? item;
    if (!b || item?.ok === false) continue;
    parts.push(`## ${b.title || b.url || "Ad"}\n`);
    parts.push(`- **URL:** ${b.url ?? ""}`);
    if (b.platform) parts.push(`- **Platform:** ${b.platform}`);
    if (b.duration_seconds) parts.push(`- **Duration:** ${b.duration_seconds}s`);
    if (b.summary) parts.push(`\n${b.summary}\n`);
    if (b.hook) {
      parts.push("### Hook (First 3s)\n");
      if (b.hook.hook_type) parts.push(`- **Type:** ${b.hook.hook_type}`);
      if (b.hook.spoken_hook) parts.push(`- **Spoken:** ${b.hook.spoken_hook}`);
      if (b.hook.visual_hook) parts.push(`- **Visual:** ${b.hook.visual_hook}`);
      if (b.hook.on_screen_text) parts.push(`- **On-screen text:** ${b.hook.on_screen_text}`);
      if (b.hook.why_it_works) parts.push(`- **Why it works:** ${b.hook.why_it_works}`);
      parts.push("");
    }
    if (b.pacing) {
      parts.push("### Pacing\n");
      parts.push(
        `Scenes: ${b.pacing.scene_count ?? "?"} | Avg cut: ${b.pacing.avg_scene_seconds ?? "?"}s | First cut: ${b.pacing.first_cut_seconds ?? "?"}s | WPM: ${b.pacing.words_per_minute ?? "?"}\n`,
      );
    }
    if (Array.isArray(b.scenes) && b.scenes.length) {
      parts.push("### Scene-by-Scene Storyboard\n");
      parts.push("| # | Time | Role | Visual | Spoken | On-screen text |");
      parts.push("| --- | --- | --- | --- | --- | --- |");
      for (const s of b.scenes) {
        const clean = (v) => String(v ?? "").replace(/\|/g, "\\|").replace(/\n+/g, " ");
        parts.push(
          `| ${s.scene_number ?? ""} | ${s.start_seconds ?? 0}s-${s.end_seconds ?? 0}s | ${clean(s.role)} | ${clean(s.visual)} | ${clean(s.spoken)} | ${clean(s.on_screen_text)} |`,
        );
      }
      parts.push("");
    }
  }
  return parts.join("\n");
}
