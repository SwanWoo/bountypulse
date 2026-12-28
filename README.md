# Make-Money: Open-Source Bounty Radar & Delivery Engine

Automated system for discovering, scoring, and executing high-ROI open-source bounties.

## Quick Start

```bash
python3 bounty_radar.py --min-stars 50 --min-amount 50 --max-age-days 60
```

Outputs:
- `reports/latest_bounties.md` — Ranked Markdown table of vetted, low-competition bounties
- `reports/latest_bounties.json` — Structured JSON for downstream triage or productization
