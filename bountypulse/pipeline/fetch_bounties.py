#!/usr/bin/env python3
"""
BountyPulse Multi-Source Aggregator & Anti-Spam Filter.

Fetches live open-source bounties from:
1. GitHub (verified maintainer-funded issues & Expensify Help Wanted)
2. Superteam Earn (live USDC/SOL bounties via official public listings API)

Outputs a normalized, anti-spam-vetted JSON feed to:
  bountypulse/public/data/bounties.json
"""

from __future__ import annotations

import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from bounty_radar import scan_bounties_with_stats  # noqa: E402

OUT_PATH = ROOT_DIR / "bountypulse" / "public" / "data" / "bounties.json"
NON_BOUNTY_KEYWORDS = ("internship", "internships", "hiring", "full-time role")


def fetch_superteam_bounties() -> tuple[list[dict[str, Any]], int]:
    """Fetch open bounties from Superteam Earn public API."""
    url = "https://earn.superteam.fun/api/listings?status=open&limit=50"
    req = urllib.request.Request(url, headers={"User-Agent": "BountyPulse/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            items = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        sys.stderr.write(f"[warn] Superteam fetch failed: {exc}\n")
        return [], 0

    now = datetime.now(timezone.utc)
    results: list[dict[str, Any]] = []
    filtered = 0

    for item in items:
        amt = float(item.get("rewardAmount") or item.get("maxRewardAsk") or 0)
        if amt < 100:
            filtered += 1
            continue
        dl_str = item.get("deadline") or ""
        try:
            dl = datetime.fromisoformat(dl_str.replace("Z", "+00:00"))
            days_left = (dl - now).total_seconds() / 86400.0
        except ValueError:
            days_left = -1
        if days_left < 0.25:
            filtered += 1
            continue

        title = (item.get("title") or "").strip()
        if any(kw in title.lower() for kw in NON_BOUNTY_KEYWORDS):
            filtered += 1
            continue

        subs = int((item.get("_count") or {}).get("Submission", 0))
        sponsor = item.get("sponsor") or {}
        verified = bool(sponsor.get("isVerified", False))
        ev = round(amt / max(subs + 1, 1), 1)
        slug = item.get("slug", "")

        results.append(
            {
                "id": f"superteam-{item.get('id', slug)}",
                "source": "Superteam Earn",
                "org": sponsor.get("name") or "Superteam",
                "title": (item.get("title") or "").strip(),
                "amount_usd": amt,
                "token": item.get("token") or "USDC",
                "language": "Solana / Web3",
                "competition_count": subs,
                "competition_label": f"{subs} submissions",
                "ev_usd": ev,
                "verified_payout": verified,
                "is_fresh": subs < 30,
                "updated_at": dl_str[:10] if dl_str else now.strftime("%Y-%m-%d"),
                "deadline_days": round(days_left, 1),
                "url": f"https://earn.superteam.fun/listing/{slug}",
                "tags": [item.get("type", "bounty"), "Verified Sponsor" if verified else "Community"],
            }
        )

    return results, filtered


def fetch_github_bounties() -> tuple[list[dict[str, Any]], int]:
    """Run our vetted GitHub Bounty Radar scanner and normalize results."""
    cands, filtered = scan_bounties_with_stats(
        min_stars=50, min_amount=50.0, max_age_days=60, check_prs_top_n=25
    )
    results: list[dict[str, Any]] = []

    for c in cands:
        # Exclude obvious spam-swamped repos (>40 competing PRs) from clean feed
        if c.linked_open_prs > 40:
            filtered += 1
            continue

        if "expensify" in c.signals:
            # Expensify hires the FIRST reasonable proposal; every ~3 comments ~= 1 competing proposal
            est_competitors = max(1, c.comments_count // 3)
            ev = round(c.amount_usd / (est_competitors + 1), 1)
        else:
            comp_total = c.linked_open_prs + max(0, c.comments_count // 6)
            ev = round(c.amount_usd / max(comp_total + 1, 1), 1)

        verified = ("expensify" in c.signals) or ("opire" in c.signals) or (c.repo_stars >= 1000)

        results.append(
            {
                "id": f"gh-{c.repo.replace('/', '-')}-{c.number}",
                "source": "GitHub",
                "org": c.repo,
                "title": c.title,
                "amount_usd": c.amount_usd,
                "token": "USD",
                "language": c.language,
                "competition_count": c.linked_open_prs if c.linked_open_prs > 0 else c.comments_count,
                "competition_label": (
                    f"{c.linked_open_prs} open PRs · {c.comments_count} comments"
                    if c.linked_open_prs > 0
                    else f"{c.comments_count} comments"
                ),
                "ev_usd": ev,
                "verified_payout": verified,
                "is_fresh": c.age_days <= 3.0 and c.linked_open_prs == 0 and c.comments_count <= 10,
                "updated_at": c.updated_at,
                "deadline_days": None,
                "url": c.url,
                "tags": list(dict.fromkeys(c.signals + [f"★ {c.repo_stars:,}"])),
            }
        )

    return results, filtered


def main() -> None:
    st_items, st_filtered = fetch_superteam_bounties()
    gh_items, gh_filtered = fetch_github_bounties()

    all_items = st_items + gh_items
    # Sort: verified first, then EV descending, then amount descending
    all_items.sort(key=lambda x: (x["verified_payout"], x["ev_usd"], x["amount_usd"]), reverse=True)

    total_pool = sum(x["amount_usd"] for x in all_items)
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "stats": {
            "active_count": len(all_items),
            "verified_count": sum(1 for x in all_items if x["verified_payout"]),
            "total_pool_usd": round(total_pool, 2),
            "spam_filtered_count": st_filtered + gh_filtered,
            "sources": ["GitHub Verified", "Expensify Help Wanted", "Superteam Earn"],
        },
        "bounties": all_items,
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"BountyPulse feed updated: {len(all_items)} vetted bounties "
        f"(${total_pool:,.0f} total pool) -> {OUT_PATH}"
    )


if __name__ == "__main__":
    main()
