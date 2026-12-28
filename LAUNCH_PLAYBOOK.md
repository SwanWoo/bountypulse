# Make-Money Dual-Track Launch Playbook

Two active monetization engines built in this workspace:

---

## Track 1: Immediate Cashflow — Expensify Real-Time Bounty Sniper

Expensify's Contributor+ rule #3 picks the **first reasonable proposal** (often within 1–3 minutes).

### Run the Sniper
```bash
# Continuous 30-second watcher (macOS popup + Glass sound on brand-new <=5 comment Help Wanted issues)
python3 expensify_sniper.py --watch --interval 30 --max-comments 5
```

When an alert fires:
1. Open the auto-generated brief in `alerts/expensify_<number>.md`.
2. Paste the issue number to Antigravity immediately -> locate exact root cause on `main` -> post clean plain-English proposal (NO code diffs) within 3 minutes.
3. Once hired, submit PR -> receive **$250–$1,000** payout via Upwork/Expensify.

---

## Track 2: Long-Term Compounding Micro-SaaS — BountyPulse ($19/mo)

**Positioning**: *Algora Bounties shut down in mid-2026 and 90% of GitHub bounty search is mirror spam / fake `[Bounty Proposal]` issues. BountyPulse filters out spam, computes real EV (Payout / Competition), and sells 30-second sniper alerts.*

### 1. Run Locally & Refresh Data
```bash
# Refresh live GitHub + Superteam Earn vetted feed
python3 bountypulse/pipeline/fetch_bounties.py

# Start web app + subscription API (http://127.0.0.1:8787)
STRIPE_CHECKOUT_URL="https://buy.stripe.com/YOUR_LINK" python3 bountypulse/server.py
```

### 2. Wire Up Real Payments (5 Minutes)
1. Create a **$19/mo** recurring **Stripe Payment Link** (or LemonSqueezy checkout link) for `BountyPulse Pro Sniper`.
2. Set `STRIPE_CHECKOUT_URL` in your environment — `POST /api/subscribe` automatically records the lead in `bountypulse/data/subscribers.jsonl` and redirects straight to checkout.
3. Deploy to **Cloudflare Workers / Railway / Fly.io / VPS** with a 5-minute cron running `fetch_bounties.py` and `expensify_sniper.py` pushing to a private Pro Discord/Telegram webhook.

### 3. First-100-Users Distribution Copy (Show HN / X / Reddit)

**Show HN / Reddit Title:**
> `Show HN: BountyPulse – Anti-spam open-source bounty radar ranked by EV (after Algora shut down)`

**Short Post:**
> After Algora's bounty board shut down, searching `label:bounty` on GitHub became 90% mirror-repo spam and fake `[Bounty Proposal]` issues filed by bots.
>
> I built **BountyPulse** to verify maintainer/sponsor payout signals across GitHub (including Expensify Help Wanted) and Superteam Earn, strip out clone boards, and rank every live bounty by **Expected Value (Payout / Competition)**.
>
> Free daily vetted feed is live — Pro ($19/mo) sends 30-second Discord/Telegram sniper alerts so you actually see new bounties before 40 bots comment. Feedback welcome!
