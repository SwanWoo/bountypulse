#!/usr/bin/env python3
"""
Expensify Real-Time Bounty Sniper.

Monitors Expensify/App for brand-new `Help Wanted` + `External` issues.
Because Expensify's Contributor+ review rule #3 selects the FIRST reasonable
proposal, catching a new issue within 1-3 minutes is the highest-EV edge.

Features:
- Uses authenticated `gh api` (5,000 req/hr limit -> 30s polling uses <3% quota)
- Persists seen issues in `state/seen_expensify.json`
- Triggers native macOS desktop notification + Glass sound on brand-new issues
- Auto-generates an alert brief + pre-filled PROPOSAL_TEMPLATE scaffold in `alerts/`
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

BASE_DIR = Path(__file__).resolve().parent
STATE_FILE = BASE_DIR / "state" / "seen_expensify.json"
ALERTS_DIR = BASE_DIR / "alerts"

QUERY = 'repo:Expensify/App is:issue is:open label:"Help Wanted" label:"External" sort:created-desc'


def gh_api(endpoint: str) -> Any:
    proc = subprocess.run(["gh", "api", endpoint], capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        sys.stderr.write(f"[warn] gh api error: {proc.stderr.strip()}\n")
        return None
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None


def notify_macos(title: str, subtitle: str, message: str) -> None:
    """Send a native macOS notification with sound (non-fatal if unavailable)."""
    def esc(s: str) -> str:
        return s.replace("\\", "\\\\").replace('"', '\\"')[:180]

    script = (
        f'display notification "{esc(message)}" '
        f'with title "{esc(title)}" subtitle "{esc(subtitle)}" sound name "Glass"'
    )
    subprocess.run(["osascript", "-e", script], capture_output=True, check=False)


def extract_amount(title: str) -> str:
    m = re.search(r"\$\s?(\d{1,3}(?:,\d{3})*|\d+)", title)
    return f"${m.group(1)}" if m else "Bounty"


def load_seen() -> set[int]:
    if not STATE_FILE.exists():
        return set()
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        return set(int(x) for x in data.get("seen_numbers", []))
    except Exception:
        return set()


def save_seen(seen: set[int]) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(
        json.dumps(
            {
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "seen_numbers": sorted(seen),
            },
            indent=2,
        ),
        encoding="utf-8",
    )


def write_alert_brief(issue: dict[str, Any]) -> Path:
    ALERTS_DIR.mkdir(parents=True, exist_ok=True)
    num = int(issue["number"])
    title = issue.get("title", "")
    url = issue.get("html_url", "")
    created_at = issue.get("created_at", "")
    comments = int(issue.get("comments", 0))
    body = issue.get("body") or ""
    amount = extract_amount(title)

    path = ALERTS_DIR / f"expensify_{num}.md"
    content = f"""# SNIPER ALERT: Expensify/App #{num} ({amount})

- **URL**: {url}
- **Created**: {created_at}
- **Comments at detection**: {comments}
- **Title**: {title}

## Issue Body

{body}

---

## Mandatory Proposal Template (NO code diffs, plain English, concise)

```markdown
## Proposal

### What is the root cause of that problem?
<Exact file path + line link on main + concise explanation of why the bug occurs>

### What changes do you think we should make in order to solve the problem?
<Concise plain-English description of the fix — NO large code diffs>

### What alternative solutions did you explore? (Optional)
<Brief mention of why other approaches were rejected>
```
"""
    path.write_text(content, encoding="utf-8")
    return path


def send_webhook(webhook_url: str, amount: str, issue: dict[str, Any]) -> None:
    """Push alert to Discord, Slack, or any JSON webhook endpoint."""
    num = int(issue["number"])
    title = issue.get("title", "")
    url = issue.get("html_url", "")
    comments = int(issue.get("comments", 0))
    text = f"🎯 **BountyPulse Sniper ({amount})** — Expensify/App #{num} ({comments} comments)\n{title}\n{url}"
    payload = json.dumps({"content": text, "text": text, "url": url, "amount": amount}).encode("utf-8")
    req = urllib.request.Request(
        webhook_url,
        data=payload,
        headers={"Content-Type": "application/json", "User-Agent": "BountyPulse-Sniper/1.0"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10):
            pass
    except Exception as exc:
        sys.stderr.write(f"[warn] webhook delivery failed: {exc}\n")


def poll_once(max_comments: int, seed_mode: bool = False, webhook_url: str = "") -> list[dict[str, Any]]:
    encoded = quote(QUERY, safe="")
    data = gh_api(f"search/issues?q={encoded}&per_page=15")
    if not data or "items" not in data:
        return []

    seen = load_seen()
    items = data["items"]
    fresh_hits: list[dict[str, Any]] = []

    if seed_mode and not seen:
        for it in items:
            seen.add(int(it["number"]))
        save_seen(seen)
        print(f"[seed] Recorded {len(seen)} existing Help Wanted issues as baseline.")
        return []

    for it in items:
        num = int(it["number"])
        if num in seen:
            continue
        seen.add(num)
        comments = int(it.get("comments", 0))
        if comments <= max_comments:
            fresh_hits.append(it)
            brief_path = write_alert_brief(it)
            amt = extract_amount(it.get("title", ""))
            msg = f"#{num} ({comments} comments): {it.get('title', '')}"
            print(f"[HIT!] {amt} | {msg}\n       URL: {it.get('html_url')}\n       Brief: {brief_path}")
            notify_macos(f"Expensify Sniper ({amt})", f"#{num} · {comments} comments", it.get("title", ""))
            if webhook_url:
                send_webhook(webhook_url, amt, it)
        else:
            print(f"[skip] #{num} already has {comments} comments (> {max_comments})")

    save_seen(seen)
    return fresh_hits


def main() -> None:
    parser = argparse.ArgumentParser(description="Real-time Expensify/App Help Wanted bounty sniper.")
    parser.add_argument("--watch", action="store_true", help="Continuously poll on an interval")
    parser.add_argument("--interval", type=int, default=30, help="Polling interval in seconds (default: 30)")
    parser.add_argument("--max-comments", type=int, default=5, help="Alert only if comments <= N (default: 5)")
    parser.add_argument("--seed", action="store_true", help="Initialize baseline with current open issues without alerting")
    parser.add_argument("--webhook-url", default="", help="Optional Discord/Slack/JSON webhook URL for Pro alerts")
    args = parser.parse_args()

    if args.seed:
        poll_once(max_comments=args.max_comments, seed_mode=True, webhook_url=args.webhook_url)
        return

    if not args.watch:
        hits = poll_once(max_comments=args.max_comments, seed_mode=False, webhook_url=args.webhook_url)
        if not hits:
            print(f"[{datetime.now(timezone.utc).strftime('%H:%M:%S UTC')}] No new low-competition Help Wanted issues.")
        return

    print(f"Expensify Sniper watching every {args.interval}s (alert threshold: <= {args.max_comments} comments)...")
    while True:
        try:
            poll_once(max_comments=args.max_comments, seed_mode=False, webhook_url=args.webhook_url)
        except KeyboardInterrupt:
            print("\nStopped sniper.")
            break
        except Exception as exc:
            sys.stderr.write(f"[error] {exc}\n")
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
