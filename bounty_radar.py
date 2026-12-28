#!/usr/bin/env python3
"""
Bounty Radar — Automated Open-Source Bounty Scanner & ROI Scorer.

Uses the authenticated `gh` CLI (GitHub REST & GraphQL APIs) to discover
real, funded, low-competition open-source bounties while filtering out
mirror/aggregator spam repositories.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

# Known aggregator / mirror / spam repo patterns to exclude
EXCLUDED_REPO_PATTERNS = (
    "bounty-board",
    "bounty-plaza",
    "bounty-hunter",
    "bounty-radar",
    "bounty-list",
    "bounty-aggregator",
    "bounty-index",
    "bounties-board",
    "awesome-bounties",
)

# Queries targeting real funded OSS bounties on GitHub
DEFAULT_QUERIES = [
    # Expensify paid OSS program: "Help Wanted" means actively accepting external proposals for cash payout!
    'is:issue is:open label:"Help Wanted" label:"External" repo:Expensify/App sort:updated-desc',
    # Opire actual reward commands (not casual mentions of the word "opire")
    'is:issue is:open "/reward" in:comments sort:updated-desc',
    # Common high-signal bounty labels
    'is:issue is:open label:"💎 Bounty" sort:updated-desc',
    'is:issue is:open label:"💵 Bounty" sort:updated-desc',
    'is:issue is:open label:"💰 Bounty" sort:updated-desc',
    'is:issue is:open label:"bounty" "$" sort:updated-desc',
    'is:issue is:open label:"Bounty" "$" sort:updated-desc',
    # Explicit USDC / USD bounties in title (will filter author_association)
    'is:issue is:open "bounty" in:title "$" in:title -proposal -inquiry sort:created-desc',
    'is:issue is:open "bounty" in:title "USDC" in:title -proposal -inquiry sort:created-desc',
]

TRUSTED_AUTHOR_ASSOCIATIONS = {"OWNER", "MEMBER", "COLLABORATOR"}
SPAM_TITLE_KEYWORDS = (
    "proposal",
    "inquiry",
    "bounty request",
    "suggest bounty",
    "[question]",
    "internship",
)

# Regex to extract dollar or USDC amounts (e.g., $250, $1,500, 500 USDC, USD 300)
AMOUNT_PATTERNS = [
    re.compile(r"\$\s?(\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?(?:\s?(?:USD|USDC|USDT))?", re.IGNORECASE),
    re.compile(r"(\d{1,3}(?:,\d{3})+|\d+)\s?(?:USD|USDC|USDT)\b", re.IGNORECASE),
    re.compile(r"(?:USD|USDC|USDT)\s?(\d{1,3}(?:,\d{3})+|\d+)\b", re.IGNORECASE),
    re.compile(r"/bounty\s+\$?(\d{1,3}(?:,\d{3})+|\d+)", re.IGNORECASE),
    re.compile(r"/reward\s+\$?(\d{1,3}(?:,\d{3})+|\d+)", re.IGNORECASE),
]


@dataclass
class BountyCandidate:
    repo: str
    number: int
    title: str
    url: str
    amount_usd: float
    repo_stars: int
    language: str
    created_at: str
    updated_at: str
    comments_count: int
    assignees_count: int
    linked_open_prs: int
    labels: list[str] = field(default_factory=list)
    signals: list[str] = field(default_factory=list)
    roi_score: float = 0.0
    age_days: float = 0.0


def run_gh_api(endpoint: str) -> Any:
    """Call `gh api` and parse JSON output."""
    cmd = ["gh", "api", endpoint]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        sys.stderr.write(f"[warn] gh api failed for {endpoint}: {proc.stderr.strip()}\n")
        return None
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None


def is_excluded_repo(repo_full_name: str) -> bool:
    lower = repo_full_name.lower()
    return any(pat in lower for pat in EXCLUDED_REPO_PATTERNS)


def extract_max_amount(text: str) -> float:
    """Extract the highest plausible bounty amount in USD from text."""
    if not text:
        return 0.0
    amounts: list[float] = []
    for pat in AMOUNT_PATTERNS:
        for match in pat.finditer(text):
            raw = match.group(1).replace(",", "")
            try:
                val = float(raw)
                # Filter out obvious non-bounty numbers (like $0 or $10000000)
                if 10 <= val <= 50000:
                    amounts.append(val)
            except ValueError:
                continue
    return max(amounts) if amounts else 0.0


def search_issues(query: str, per_page: int = 25) -> list[dict[str, Any]]:
    encoded = quote(query, safe="")
    data = run_gh_api(f"search/issues?q={encoded}&per_page={per_page}")
    if not data or "items" not in data:
        return []
    return data["items"]


def get_repo_meta(repo: str, cache: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if repo in cache:
        return cache[repo]
    data = run_gh_api(f"repos/{repo}")
    meta = {
        "stars": data.get("stargazers_count", 0) if data else 0,
        "language": (data.get("language") or "Unknown") if data else "Unknown",
        "archived": data.get("archived", False) if data else True,
        "pushed_at": data.get("pushed_at", "") if data else "",
    }
    cache[repo] = meta
    return meta


def count_linked_open_prs(repo: str, issue_number: int) -> int:
    """Estimate competition by searching open PRs referencing this issue number."""
    q = quote(f"repo:{repo} is:pr is:open {issue_number}", safe="")
    data = run_gh_api(f"search/issues?q={q}&per_page=10")
    if not data or "total_count" not in data:
        return 0
    return int(data["total_count"])


def compute_roi_score(
    amount_usd: float,
    repo_stars: int,
    assignees_count: int,
    linked_open_prs: int,
    comments_count: int,
    age_days: float,
) -> float:
    """
    Higher is better:
    - Rewards higher payout (log-scaled + linear component)
    - Rewards legitimate popular repos (log10(stars))
    - Heavily penalizes assigned issues or issues with open competing PRs
    - Prefers fresher issues (less likely to be stale/abandoned)
    """
    payout_score = (amount_usd / 100.0) * 15.0 + math.log10(max(amount_usd, 10.0)) * 10.0
    legitimacy_bonus = math.log10(max(repo_stars, 10)) * 8.0
    freshness_bonus = max(0.0, 20.0 - min(age_days, 60.0) * 0.35)

    competition_penalty = (
        assignees_count * 35.0
        + linked_open_prs * 30.0
        + max(0, comments_count - 3) * 2.5
    )

    return round(payout_score + legitimacy_bonus + freshness_bonus - competition_penalty, 2)


def scan_bounties_with_stats(
    min_stars: int = 50,
    min_amount: float = 50.0,
    max_age_days: int = 90,
    check_prs_top_n: int = 25,
) -> tuple[list[BountyCandidate], int]:
    now = datetime.now(timezone.utc)
    seen_urls: set[str] = set()
    raw_items: list[dict[str, Any]] = []

    for q in DEFAULT_QUERIES:
        items = search_issues(q, per_page=25)
        for item in items:
            url = item.get("html_url", "")
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            raw_items.append(item)

    repo_cache: dict[str, dict[str, Any]] = {}
    preliminary: list[BountyCandidate] = []
    filtered_count = 0

    for item in raw_items:
        repo_url = item.get("repository_url", "")
        if "/repos/" not in repo_url:
            filtered_count += 1
            continue
        repo = repo_url.split("/repos/", 1)[1]
        if is_excluded_repo(repo):
            filtered_count += 1
            continue

        title = item.get("title", "")
        title_lower = title.lower()
        if any(kw in title_lower for kw in SPAM_TITLE_KEYWORDS):
            filtered_count += 1
            continue

        body = item.get("body") or ""
        labels = [lb.get("name", "") for lb in item.get("labels", [])]
        label_text = " ".join(labels)
        author_assoc = (item.get("author_association") or "NONE").upper()

        # Verify bounty legitimacy: must be created by repo maintainer/member/collaborator,
        # OR be an Expensify Help Wanted External issue, OR carry an explicit maintainer bounty label.
        is_expensify_hw = repo.lower() == "expensify/app" and "Help Wanted" in labels
        has_official_bounty_label = any(
            lb.lower() in {"💎 bounty", "💵 bounty", "💰 bounty", "bounty", "funded"}
            for lb in labels
        )
        if not (author_assoc in TRUSTED_AUTHOR_ASSOCIATIONS or is_expensify_hw or has_official_bounty_label):
            filtered_count += 1
            continue

        amount = max(
            extract_max_amount(title),
            extract_max_amount(label_text),
            extract_max_amount(body[:2500]),
        )
        if amount < min_amount:
            filtered_count += 1
            continue

        updated_str = item.get("updated_at", "")
        created_str = item.get("created_at", "")
        try:
            updated_dt = datetime.fromisoformat(updated_str.replace("Z", "+00:00"))
            age_days = (now - updated_dt).total_seconds() / 86400.0
        except ValueError:
            age_days = 999.0

        if age_days > max_age_days:
            filtered_count += 1
            continue

        meta = get_repo_meta(repo, repo_cache)
        if meta["archived"] or meta["stars"] < min_stars:
            filtered_count += 1
            continue

        signals: list[str] = []
        lower_blob = f"{title} {label_text} {body[:1000]}".lower()
        if "opire" in lower_blob or "/reward" in lower_blob:
            signals.append("opire")
        if "algora" in lower_blob or "/bounty" in lower_blob:
            signals.append("algora/bot")
        if "expensify" in repo.lower():
            signals.append("expensify")
        if "usdc" in lower_blob or "usdt" in lower_blob:
            signals.append("crypto-usdc")
        if not signals:
            signals.append("direct-label")

        cand = BountyCandidate(
            repo=repo,
            number=int(item["number"]),
            title=title.strip(),
            url=item["html_url"],
            amount_usd=amount,
            repo_stars=meta["stars"],
            language=meta["language"],
            created_at=created_str[:10],
            updated_at=updated_str[:10],
            comments_count=int(item.get("comments", 0)),
            assignees_count=len(item.get("assignees", [])),
            linked_open_prs=0,
            labels=labels,
            signals=signals,
            age_days=round(age_days, 1),
        )
        cand.roi_score = compute_roi_score(
            cand.amount_usd,
            cand.repo_stars,
            cand.assignees_count,
            0,
            cand.comments_count,
            cand.age_days,
        )
        preliminary.append(cand)

    # Sort preliminarily and check open PR competition on top candidates
    preliminary.sort(key=lambda c: c.roi_score, reverse=True)
    top_candidates = preliminary[:check_prs_top_n]

    for cand in top_candidates:
        cand.linked_open_prs = count_linked_open_prs(cand.repo, cand.number)
        cand.roi_score = compute_roi_score(
            cand.amount_usd,
            cand.repo_stars,
            cand.assignees_count,
            cand.linked_open_prs,
            cand.comments_count,
            cand.age_days,
        )

    top_candidates.sort(key=lambda c: c.roi_score, reverse=True)
    return top_candidates, filtered_count


def scan_bounties(
    min_stars: int = 50,
    min_amount: float = 50.0,
    max_age_days: int = 90,
    check_prs_top_n: int = 25,
) -> list[BountyCandidate]:
    cands, _ = scan_bounties_with_stats(min_stars, min_amount, max_age_days, check_prs_top_n)
    return cands


def render_markdown(candidates: list[BountyCandidate]) -> str:
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        f"# Bounty Radar Report ({now_str})",
        "",
        f"Found **{len(candidates)}** vetted open-source bounty candidates (mirrors/spam filtered, repo stars >= threshold).",
        "",
        "| Rank | ROI | Bounty | Repo (★) | Lang | Assignees | Open PRs | Comments | Updated | Issue |",
        "|---:|---:|---:|---|---|---:|---:|---:|---|---|",
    ]
    for idx, c in enumerate(candidates, 1):
        safe_title = c.title.replace("|", "\\|")
        if len(safe_title) > 65:
            safe_title = safe_title[:62] + "..."
        lines.append(
            f"| {idx} | **{c.roi_score}** | **${c.amount_usd:,.0f}** | "
            f"`{c.repo}` ({c.repo_stars:,}) | {c.language} | {c.assignees_count} | "
            f"{c.linked_open_prs} | {c.comments_count} | {c.updated_at} | "
            f"[#{c.number} {safe_title}]({c.url}) |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Scan GitHub for high-ROI open-source bounties.")
    parser.add_argument("--min-stars", type=int, default=50, help="Minimum repository stars (default: 50)")
    parser.add_argument("--min-amount", type=float, default=50.0, help="Minimum bounty USD (default: 50)")
    parser.add_argument("--max-age-days", type=int, default=60, help="Max days since last update (default: 60)")
    parser.add_argument("--top", type=int, default=25, help="Number of top candidates to inspect for open PRs")
    parser.add_argument("--out-dir", type=Path, default=Path("reports"), help="Output directory")
    args = parser.parse_args()

    candidates = scan_bounties(
        min_stars=args.min_stars,
        min_amount=args.min_amount,
        max_age_days=args.max_age_days,
        check_prs_top_n=args.top,
    )

    args.out_dir.mkdir(parents=True, exist_ok=True)
    md_path = args.out_dir / "latest_bounties.md"
    json_path = args.out_dir / "latest_bounties.json"

    md_content = render_markdown(candidates)
    md_path.write_text(md_content, encoding="utf-8")
    json_path.write_text(
        json.dumps([asdict(c) for c in candidates], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(md_content)
    print(f"\nSaved report to {md_path} and {json_path}")


if __name__ == "__main__":
    main()
