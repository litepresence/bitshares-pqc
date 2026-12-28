#!/usr/bin/env python3
"""Refresh, score, and push free-model preferences to the llm-router admin API.

Workflow (mirrors the admin API's documented agent loop):
  1. GET  /admin/models?refresh=1          -> discover upstream models
  2. keep entries with free == true that are text/chat models
  3. score each by agentic coding ability:
       a. existing rows keep their current score (scores are the reference)
       b. new rows inherit the reference score for the same model
       c. OVERRIDES: explicit judgments for newly discovered models
       d. HEURISTIC: keyword fallback for unknown models
  4. PUT  /admin/models/preferences        -> persist scores (upsert)
  5. GET  /admin/models                    -> verify

Usage:
  python3 update_free_models.py [--dry-run] [--base URL] [--key KEY]

Scoring scale (matched to existing reference scores):
  9.0+ frontier agentic coder (claude-opus-4-5=9.2, gpt-6.2-astra=9.0)
  8.0-8.9 strong (grok-4.7=8.7, glm-5.4=8.4, deepseek-v4.1-flash=8.3)
  7.0-7.9 good (gpt-6-luna=7.8, qwen3.8-27b=7.3)
  6.0-6.9 mid (nemotron-super-vl=6.6, gpt-5.4-mini=6.7)
  <6.0    weak (gpt-4.1-mini=5.8, gemini-3.5-flash-lite=5.5)
"""

import argparse
import json
import re
import sys
import urllib.error
import urllib.request

DEFAULT_BASE = "http://192.168.0.7:9997"
DEFAULT_KEY = "admin"

# Models that are not text/chat and must never enter routing.
SKIP_PATTERNS = [
    r"embed", r"embedding", r"rerank", r"bge-", r"arctic-embed", r"gliner",
    r"image", r"whisper", r"tts", r"\basr\b", r"clip", r"nvclip", r"video",
    r"detector", r"calibration", r"guard", r"safety", r"safeguard",
    r"cosmos", r"decision-\d",
    r"pony", r"xl\b", r"sdxl", r"illustrious", r"anime", r"furry",
    r"dreamshaper", r"juggernaut", r"rev-animated", r"absolutereality",
    r"albedobase", r"anything-v5", r"deliberate", r"flat-2d", r"fustercluck",
    r"icbinp", r"index-homura", r"index-nailong", r"ntr-mix", r"prefect",
    r"quiet-goodnight", r"swamponyxl", r"tunix", r"wai-", r"manta-mini",
    r"voyage-", r"translate", r"decider", r"auto$",
]

# Explicit agentic-coding judgments for newly discovered free models.
# Keyed by normalized model name (lowercase, no provider path, no :free).
OVERRIDES = {
    # --- frontier / strong families already anchored by reference scores ---
    "claude-haiku-5.5": 7.5,            # fast Claude, well below opus 9.2
    "claude-haiku-5-5": 7.5,            # unorouter spelling of the same model
    "gpt-6": 8.2,                       # plain gpt-6, under gpt-6.2-astra 9.0
    # --- kimi / deepseek / glm lineage ---
    "k2-horizon": 7.6,                  # K2 generation, kimi-k3 reference 8.2
    "deepseek-flash": 7.4,              # alias of deepseek-v4-flash 7.4
    # --- coding specialists ---
    "swe-1-6-slow": 7.8,                # SWE-specialized, slow tier
    "particle-1": 7.6,                  # software-engineering model
    "toolcall": 7.2,                    # tool-calling specialist, agent work
    "tagflow-code-27b": 6.9,
    "qwen2.5-coder-32b": 7.0,           # older coder, still solid
    "plamo-3.1-prime": 6.5,
    "plamo-3.0-prime": 6.2,
    "laguna-xs-2.1": 6.4,               # poolside = coding-focused, XS size
    # --- open / mid-size chat models ---
    "intellect-4": 7.0,
    "flint-v1.1": 6.8,
    "flint-latest": 6.8,
    "nova-3": 7.0,
    "cohere-command-a": 6.9,
    "mistral-small-4-119b-2603": 7.2,
    "mistral-small": 6.6,
    "gpt-oss-120b": 6.8,
    "gpt-oss-20b": 5.5,
    "gpt-4.1": 6.5,                     # gpt-4.1-mini reference 5.8
    "qwen-sea-lion-v5-397b-a17b-plus-nvfp4": 7.4,
    "qwen-sea-lion-v5-27b": 6.8,
    "qwen-sea-lion-v4.5-27b-it": 6.5,
    # --- gemma 4 / gemma 3 ---
    "gemma-4-31b-it": 6.8,
    "gemma-4-26b-a4b-it": 6.6,
    "gemma-4-26b": 6.6,
    # quant/finetune aliases of gemma-4-26b-a4b-it
    "gemma-4-26b-a4b-it-chimerax": 6.6,
    "gemma-4-26b-a4b-it-darksoul": 6.6,
    "gemma-4-26b-a4b-it-luminous": 6.6,
    "gemma-4-26b-a4b-it-meromero": 6.6,
    "gemma-4-26b-a4b-it-moonlight": 6.6,
    "gemma-4-12b": 5.9,
    "gemma-3-12b-it": 6.0,
    "gemma-3-4b-it": 4.8,
    # --- nemotron / nvidia small models ---
    "nemotron-3-nano-omni-30b-a3b-reasoning": 6.3,
    "nemotron-3.5-lightning-30b-a3b": 6.5,
    "nemotron-3.5-lightning": 6.5,
    "nemotron-3.5-bolt-e4b": 5.5,
    # --- inkling (coding-oriented small models) ---
    "inkling-2-small": 6.6,
    "inkling-2-mini": 6.0,
    # --- small / weak models (feed the cheap tier) ---
    "gpt-4.1-mini": 5.8,
    "granite-4.0-micro": 4.5,
    "lfm-3-1.7b": 4.5,
    "minicpm5-2b": 4.5,
    "allam-2-7b": 5.2,
    "sensenova-6.8-flash-lite": 5.5,
    "typhoon-v2.5-30b-a3b-instruct": 6.3,
    "starcoder2-15b": 5.0,              # old code model
    # --- older glm generation ---
    "glm-4.7-flash": 6.2,
    "glm-4.5-flash": 5.6,
    "glm-4.1v-thinking-flash": 4.7,
}

# Keyword fallback for models with no reference and no override.
HEURISTIC = [
    (r"coder|code\b|swe-|toolcall", 7.0),
    (r"opus", 9.0),
    (r"sonnet", 8.2),
    (r"haiku", 7.5),
    (r"astra|sol\b|luna", 8.0),
    (r"hydrogen|neon|argon|carbon|helium", 8.5),
    (r"grok-4\.[67]", 8.6),
    (r"kimi-k3", 8.2),
    (r"deepseek-v4\.1", 8.3),
    (r"deepseek-v4", 7.4),
    (r"glm-5\.4", 8.4),
    (r"glm-5\.3", 7.9),
    (r"glm-5", 7.5),
    (r"qwen4-max|qwen3\.[78]-max", 8.0),
    (r"qwen", 7.0),
    (r"flash-lite|flashx", 5.5),
    (r"flash", 7.2),
    (r"mini|micro|\b20b\b|\b7b\b|\b4b\b|\b2b\b|1\.7b", 5.5),
    (r"oss", 6.5),
]
HEURISTIC_DEFAULT = 6.0


def normalize(name: str) -> str:
    """Strip provider path, :free suffix, [1m] window tag, and -abl/-fast tags."""
    n = name.strip().lower()
    if "/" in n:
        n = n.split("/", 1)[1]
    n = re.sub(r"\[1m\]$", "", n)
    n = re.sub(r":free$", "", n)
    n = re.sub(r"-free$", "", n)
    n = re.sub(r"-abl$", "", n)
    n = re.sub(r"-1017$|-1214$|-0731$", "", n)
    return n


def skipped(name: str) -> bool:
    n = normalize(name)
    if n == "free":  # meta auto-routers: openrouter/free, orcarouter/free
        return True
    return any(re.search(p, n) for p in SKIP_PATTERNS)


def score(model: str, reference: dict):
    """Return (score, source) for a free model."""
    n = normalize(model)
    if n in reference:
        return reference[n], "reference"
    if n in OVERRIDES:
        return OVERRIDES[n], "override"
    for pattern, value in HEURISTIC:
        if re.search(pattern, n):
            return value, "heuristic"
    return HEURISTIC_DEFAULT, "heuristic-default"


def request(method: str, url: str, key: str, payload=None):
    body = None
    headers = {"Authorization": f"Bearer {key}"}
    if payload is not None:
        body = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode()[:500]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=DEFAULT_BASE)
    ap.add_argument("--key", default=DEFAULT_KEY)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    status, data = request("GET", f"{args.base}/admin/models?refresh=1", args.key)
    if status != 200:
        print(f"GET /admin/models failed: {status} {data}")
        return 1
    models = data["models"]
    errors = data.get("provider_errors") or {}
    for slug, err in errors.items():
        print(f"[provider error] {slug}: {err}")

    # Reference = current configured preferences, keyed by normalized name.
    # Median across rows so one odd provider row does not steer the family.
    buckets = {}
    for m in models:
        if m["configured"] and m["preference"] is not None:
            buckets.setdefault(normalize(m["model"]), []).append(m["preference"])
    reference = {}
    for name, values in buckets.items():
        values.sort()
        reference[name] = values[len(values) // 2]

    scored, skipped_names = [], []
    for m in models:
        if not m["free"]:
            continue
        if skipped(m["model"]):
            skipped_names.append(f"{m['provider']}/{m['model']}")
            continue
        # An already-configured row keeps its score: existing scores are the
        # reference, and rewriting them would churn routing for no new signal.
        if m["configured"] and m["preference"] is not None:
            value, source = m["preference"], "existing"
        else:
            value, source = score(m["model"], reference)
        scored.append({
            "provider": m["provider"],
            "model": m["model"],
            "preference": round(float(value), 1),
            "source": source,
            "was": m["preference"],
        })

    scored.sort(key=lambda r: (-r["preference"], r["provider"], r["model"]))
    new_rows = [r for r in scored if r["was"] is None]
    changed = [r for r in scored if r["was"] is not None and r["was"] != r["preference"]]

    print(f"\nfree models discovered: {sum(1 for m in models if m['free'])}")
    print(f"scored for routing:     {len(scored)}  (new: {len(new_rows)}, rescored: {len(changed)})")
    print(f"skipped non-chat:       {len(skipped_names)}")

    print("\n== scores (top 30) ==")
    for r in scored[:30]:
        mark = "*" if r["was"] is None else ("~" if r["was"] != r["preference"] else " ")
        print(f"{mark} {r['preference']:>4}  {r['provider']:<14} {r['model']:<45} {r['source']}")

    if changed:
        print("\n== rescored vs previous ==")
        for r in changed:
            print(f"   {r['was']} -> {r['preference']}  {r['provider']}/{r['model']} ({r['source']})")

    if args.dry_run:
        print("\n[dry-run] no PUT issued")
        return 0

    payload = {"models": [
        {"provider": r["provider"], "model": r["model"], "preference": r["preference"]}
        for r in scored
    ]}
    status, resp = request("PUT", f"{args.base}/admin/models/preferences", args.key, payload)
    if status != 200:
        print(f"\nPUT failed: {status} {resp}")
        return 1
    print(f"\nPUT ok: {len(resp.get('updated', []))} rows updated")

    status, verify = request("GET", f"{args.base}/admin/models", args.key)
    if status != 200:
        print(f"verify GET failed: {status}")
        return 1
    unconfigured = [
        f"{m['provider']}/{m['model']}" for m in verify["models"]
        if m["free"] and not m["configured"]
        and not skipped(m["model"])
    ]
    print(f"verify: {sum(1 for m in verify['models'] if m['configured'])} configured rows")
    if unconfigured:
        print(f"verify: free chat models still unconfigured: {unconfigured}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
