# 📈 Portfolio Deploy Agent

**Your investing plan, on autopilot in Telegram.** Tell it how much you invest each month, which stocks and ETFs you want (and in what %), and your money goal. Every payday it sends you exactly what to buy, explains why, enforces your rules, and keeps you from panic-selling when markets drop.

Free to run · works with any broker · any currency · any Yahoo Finance ticker (US, India, UK, Canada, Europe, crypto) · AI optional

[![CI](https://github.com/Nainil30/portfolio-deploy-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/Nainil30/portfolio-deploy-agent/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue) ![License](https://img.shields.io/badge/license-MIT-green) ![Tests](https://img.shields.io/badge/tests-151%20passing-brightgreen)

---

## Contents
1. [Why this exists](#1-why-this-exists)
2. [What it looks like](#2-what-it-looks-like-no-install-needed) (no install needed)
3. [Features](#3-features)
4. [Quick start](#4-quick-start-5-minutes) (5 minutes)
5. [Make it your plan](#5-make-it-your-plan)
6. [Connect Telegram](#6-connect-telegram)
7. [Daily use](#7-daily-use)
8. [Run it 24/7 for free](#8-run-it-247-for-free)
9. [How it works](#9-how-it-works)
10. [Project structure](#10-project-structure)
11. [Testing & quality](#11-testing--quality)
12. [FAQ](#12-faq)
13. [Docs, roadmap, license](#13-docs-roadmap-license)

### Cheat sheet (for when you forget)

| I want to… | Run |
|---|---|
| See it work, no setup | `pda demo` |
| Create **my** plan (tickers, %, monthly amount, goal) | `pda init` |
| Load what I already own | `pda import Positions.csv` (or send the file to the bot) |
| Check my setup, with fixes | `pda doctor` |
| Start the Telegram bot | `pda bot`, then `/plan`, `/deployed`, `/portfolio` in Telegram |
| Get this month's (or this week's) buy list | `/plan` · `/plan 500` |
| See how much I've put in this month | `/deployed` |
| Get told when a stock dips | `/watch NVDA -10%` · `/watch GOOGL 250` · `/watches` · `/unwatch NVDA` |
| Show it to someone **without** my numbers | `pda --demo bot` (see [Demo mode](#demo-it-without-showing-your-portfolio)) |
| Undo a mistake | `/undo` |

Every command also works in a terminal: `pda plan`, `pda deployed`, `pda portfolio` and so on.

---

## 1. Why this exists

Most long-term investors don't fail because they picked the wrong ETF. They fail because they:
- **skip months** or don't know how to split this month's money,
- **let the portfolio drift** (one hot stock ends up at 15%),
- **sell in a crash** and lock in the loss.

Portfolio Deploy Agent turns a written plan into a habit. It does the math, applies your rules the same way every month, and when the market falls it reminds you what the plan says (*keep buying*) instead of letting fear decide.

> **Core design idea: the rules decide, the AI explains.** Every dollar amount comes from deterministic, unit-tested code. The optional LLM only answers questions using that code's output, and it can't record anything without your tap.

---

## 2. What it looks like (no install needed)

All numbers below come from `pda demo`: a **made-up example plan** ("Core + satellites", $1,500/month toward $300k) on a made-up starting portfolio, priced with fixed demo prices. It isn't anyone's real portfolio. Your bot uses your own plan.

**Payday message:**
```
🗓 Monthly buy list: $1,500
Portfolio: $47,962

VTI      $625  ≈1.685 sh
AMZN     $200  ≈0.760 sh
XLV      $150  ≈0.794 sh
BND      $150  ≈2.125 sh
VXUS     $150  ≈1.847 sh
BRK.B    $150  ≈0.263 sh
GLD       $75  ≈0.211 sh
Why
• VTI: Monthly split (+$75 redirected)
• AMZN: Stock slot: 2.2% vs 3% target (0.8 pts below, furthest below of 5 candidates)
• XLV … GLD: Monthly split

🛡 Guardrails applied
• VTI is 1.4x QQQ (rule: at least 3x). $75 of the QQQ buy moved to VTI.

[ ✅ I bought these ]  [ ⏭ Skip ]
```

**The simplest plan** ("Three-fund", $500/month, starting from $0, auto mode):
```
🗓 Monthly buy list: $500
VTI      $300  ≈0.829 sh     • Gap fill: 0.0% vs 60% target
VXUS     $150  ≈1.854 sh     • Gap fill: 0.0% vs 30% target
BND       $50  ≈0.698 sh     • Gap fill: 0.0% vs 10% target
```

**`/guardrails`**: your rules checked against the real portfolio:
```
⚠️ Core ratio: VTI is only 1.4x QQQ (need 3x). QQQ buys go to VTI until about $17,800 more VTI is added.
⚠️ Position caps: Over cap: NVDA 9.8% (cap 5%), MSFT 5.6% (cap 5%), AAPL 4.5% (cap 3%).
   No new buys there. Don't sell: new money will shrink them over time.
✅ Never sell: 0 sells recorded. Keep it that way in a drop.
```

**`/goal`** and **`/stress`**:
```
🏁 Road to $300,000                       🌧 Stress test
Now: $47,962 · investing $1,500/mo        AI sell-off (2022-style)  -$12,135 (-25%)
   4%/yr → 124 mo (Mar 2037)              Broad bear market (-30%)  -$13,392 (-28%)
   7%/yr → 105 mo (Aug 2035)              In the worst case your $1,500 buys ~39% more shares.
  10%/yr → 92 mo (Jul 2034)               The plan in a drop: keep buying, don't sell.
```

**Chat like a person:**
```
You:  bought 400 of nvda          Bot: 📝 Recorded NVDA $400 (2.1164 sh @ $189.00). Wrong? /undo
You:  I got a 5k bonus            Bot: 💵 Extra-cash buy list: $5,000 (VTI $1,227, XLV $1,172, BND $938, …)
You:  should I sell everything?   Bot: 🛑 No selling. That's the one rule the plan depends on. (+ stress test)
```

Want to see it live? `pda demo` prints the full tour with an example plan. No accounts or keys needed.

---

## 3. Features

| | Feature | What it does for you |
|---|---|---|
| 🗓 | **Monthly buy list** | Sent on your payday: exact amounts per ticker, approximate shares, and a reason for each line |
| 🎯 | **Two plan styles** | **Auto**: list your targets and new money always goes to what's furthest below target. **Fixed**: a written dollar split plus an optional "stock slot" |
| 🛡 | **Guardrails** (all optional) | Max % per stock, per-ticker caps (e.g. your employer's stock), "fund A ≥ N× fund B", defensive "cushion" funds, and **never sell** |
| 🔔 | **Dip alerts** | `/watch NVDA -10%` or `/watch GOOGL 250`: one message when a stock you like falls that far, with how much room it has before your cap. Checked on start-up and hourly, so it suits a bot you only run now and then |
| 💵 | **Extra cash** | `/extra 5000`: a bonus or tax refund fills your biggest gaps first |
| ✅ | **One-tap tracking** | "I bought these" updates your holdings. Also `/bought`, `/undo`, and a broker CSV import |
| 🏁 | **Goal projection** | Months to your money goal at 4/7/10%/yr (or your own assumption) |
| 🧘 | **Hold-the-line alerts** | One calm message when you're 10/20/30% below your peak, plus a stress test on demand |
| ⚙️ | **Change settings from chat** | `/set monthly 3000`, `/set goal 250k`, `/set day 15` |
| 🤖 | **Optional AI** | Ask anything in plain English (free Groq/Gemini, or local Ollama). It's grounded in your real numbers and can never write without your confirmation |
| 🌍 | **Universal** | Any currency symbol, any timezone, any Yahoo ticker: `VOO`, `RELIANCE.NS`, `VOD.L`, `SHOP.TO`, `BTC-USD` |
| 🔒 | **Private** | Self-hosted: your holdings stay on your machine, and only your Telegram chat can talk to the bot |
| 💻 | **CLI + dashboard** | Everything also works from the terminal; there's an optional Streamlit dashboard |

---

## 4. Quick start (5 minutes)

**You need:** Python 3.11+ ([download](https://www.python.org/downloads/)) and Git. Telegram is only needed for the bot.

### Option A: one command
```bash
git clone https://github.com/Nainil30/portfolio-deploy-agent.git
cd portfolio-deploy-agent
bash scripts/setup.sh                                              # macOS / Linux
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1         # Windows
```
This installs everything, shows a demo, runs the setup wizard for **your** plan, and checks your setup.

### Option B: step by step
```bash
git clone https://github.com/Nainil30/portfolio-deploy-agent.git
cd portfolio-deploy-agent
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e .
pda demo                           # 1. see it work (example plan, demo prices)
pda init                           # 2. create YOUR plan (about a minute of questions)
pda plan                           # 3. this month's buy list with live prices
pda doctor                         # 4. check everything, with fixes
```

---

## 5. Make it your plan

### The easy way: `pda init`
```
📈 Portfolio Deploy Agent: set up your plan

Name for your plan [My plan]: Retirement
Currency symbol [$]: €
How much do you invest each month? [1000]: 800
Your money goal (portfolio value to reach) [100000]: 300k
Yearly return to assume for projections, in % [7]: 6
Day of the month for your buy reminder (1–28) [1]: 10
Your timezone [America/New_York]: Europe/Berlin

Start from:
  1) Three-fund: VTI 60 / VXUS 30 / BND 10 (simplest)
  2) Dividend income: SCHD, VIG, VYM + a few dividend stocks
  3) Core + satellites: total-market core, ETFs, bonds, gold, a few stocks, all guardrails
  4) India index (₹): Nifty 50, Next 50, Nasdaq 100, gold (NSE)
  5) Custom: type your own tickers and %
Choose [5]: 5

Enter your targets, one per line:  TICKER PERCENT [type]
  (0% so far) > VWCE.DE 70
  (70% so far) > AGGH.AS 20 bond
  (90% so far) > SAP.DE 10 stock
  (100% so far) >
Max % for any single stock (blank = no cap) [10]:

✅ Saved config/strategy.yaml
```
Targets that don't add up to 100% are scaled for you. Non-interactive use: `pda init --preset three_fund --monthly 500 --goal 100000 --yes`.

### Presets in [`examples/`](examples/)
| Preset | Style | Shows off |
|---|---|---|
| [`three_fund.yaml`](examples/three_fund.yaml) | auto, $500/mo | The minimum: 3 lines of targets |
| [`dividend_income.yaml`](examples/dividend_income.yaml) | auto, $1,000/mo | 5% stock cap, cushion funds |
| [`core_satellite.yaml`](examples/core_satellite.yaml) | fixed, $1,500/mo | Every guardrail: split, stock slot, core ratio, per-ticker caps |
| [`india_index.yaml`](examples/india_index.yaml) | auto, ₹25,000/mo | NSE tickers, ₹, Asia/Kolkata |

All presets are made-up starting points. Pick the closest one and replace the tickers, percentages and amounts with yours.

### The smallest valid plan
```yaml
goal:    { target_value: 100000 }
monthly: { amount: 500 }
targets: { VTI: 60, VXUS: 30, BND: 10 }
```
Everything else has sensible defaults. **Every field is documented in [docs/CONFIGURATION.md](docs/CONFIGURATION.md).** Run `pda validate` after editing; mistakes are reported in plain English.

### Load what you already own (optional)
```bash
pda import Portfolio_Positions.csv     # Fidelity, Schwab, Vanguard, Zerodha-style, or ticker,shares,avg_cost
pda import config/holdings.yaml        # see examples/holdings.example.yaml
```
Or just send the file to the bot. Starting from zero? Skip this; the plan works from $0.

### Where your plan lives (and why it never ends up on GitHub)
The repo ships **only made-up examples**. Everything about *your* money lives in files that git ignores:

| File | What's in it | Committed? |
|---|---|---|
| `config/strategy.yaml` | your plan: amount, goal, tickers, %, split, guardrails (written by `pda init`) | ❌ gitignored |
| `config/holdings.yaml` | your starting positions, if you import from YAML | ❌ gitignored |
| `data/pda.db` | your ledger: every buy, plan, snapshot and `/set` change | ❌ gitignored |
| `.env` | your Telegram token, chat id and AI key | ❌ gitignored |
| `examples/*.yaml`, `config/demo_prices.yaml` | made-up presets, holdings and prices for the demo and tests | ✅ |

So you can fork the repo, run your real portfolio on it, and push code changes without ever publishing your numbers. Someone who clones it gets the examples and the wizard, never your plan. Want to keep your files somewhere else entirely (a private folder or a synced drive)? Set `PDA_STRATEGY=/path/to/strategy.yaml` and `PDA_DB=/path/to/pda.db` (in `.env` or your shell). The Docker image is checked in CI to contain none of these files.

---

## 6. Connect Telegram

1. In Telegram, open **@BotFather** → send `/newbot` → choose a name → copy the **token** (looks like `123456789:AA…`).
2. `cp .env.example .env` and paste it: `TELEGRAM_BOT_TOKEN=123456789:AA…`
3. Run `pda bot`, open your new bot in Telegram, and send **/start**. It replies with your **chat id**.
4. Add `TELEGRAM_CHAT_ID=<that number>` to `.env` and restart `pda bot`. Now only your chat can use it, and the payday, daily and weekly messages are switched on.
5. *(Optional AI)* Get a free key at [console.groq.com](https://console.groq.com) → `GROQ_API_KEY=…` in `.env`. Or use Gemini (`LLM_PROVIDER=gemini`, `GEMINI_API_KEY`) or fully local Ollama (`LLM_PROVIDER=ollama`): free and private, since your holdings never leave the machine. Why and when that matters, and the plan to make it first-class: [docs/LOCAL_AI.md](docs/LOCAL_AI.md).

`pda doctor` checks each of these steps and tells you exactly what's missing.

### Demo it without showing your portfolio
Want to show the bot to a friend, in an interview or on a screen share? Add `--demo`:

```bash
pda --demo bot          # the bot, on a made-up plan and a made-up ~$46k portfolio
pda --demo plan         # same in the terminal
pda reset-demo          # wipe what you clicked during the demo
```

- Demo mode loads the example plan [`core_satellite.yaml`](examples/core_satellite.yaml) and keeps its own ledger (`data/demo.db`). Your `config/strategy.yaml` and `data/pda.db` are **never opened**, and nothing you do in the demo changes them.
- Works before you've set up anything of your own, so it's also the fastest way to try the bot.
- **Old messages:** with your normal bot, earlier real messages are still in that chat. For a clean demo chat, create a second bot with @BotFather and put its token in `.env` as `TELEGRAM_DEMO_BOT_TOKEN`. `pda --demo bot` then uses it automatically.

---

## 7. Daily use

| In Telegram | What happens |
|---|---|
| 📋 **Plan** / `/plan` / `/plan 500` | This month's buy list, scaled to any amount. Invest weekly (`/plan 500` four times) or in uneven slices (`/plan 1500`, then `/plan 500`) |
| `/watch NVDA -10%` · `/watch GOOGL 250` · or "alert me if nvda drops 10%" | A dip alert: fires once when the price falls 10% from today, or to $250. The alert shows the drop, the stock's share of your portfolio and the room left under its cap. `/watches` lists alerts with how far away each is; `/unwatch NVDA` removes one |
| 📆 **Deployed** / `/deployed` | This month so far: deployed vs your monthly amount, what's left, every buy (plan, extra, manual) and totals per ticker |
| ✅ **I bought these** | Records every line at the current price. It can't be recorded twice |
| `/extra 5000` or "got a 5k bonus" | One-off cash → biggest gaps first |
| 💼 **Portfolio** · 🎯 **Drift** | Value, gain, buckets vs target · every ticker vs target |
| 🛡 **Guardrails** | ✅/⚠️ for each of your rules, with numbers |
| 🏁 **Goal** · `/stress` | Months to your goal · bad-year scenarios |
| `/bought VTI 500` · `/bought NVDA 2 sh @ 180` | Record a buy by amount or shares |
| `/history` · `/undo` | Recent activity · undo the last record **or import** |
| ⚙️ **Settings** · `/set monthly 3000` · `/set goal 250k` · `/set day 15` · `/set reset` | View or change your plan from chat |
| *send a .csv / .yaml* | Replace holdings with your broker's numbers (undoable) |
| *anything else* | Rule-based parser first, then the AI assistant if configured |

**Automatic:** your buy list on your reminder day (skipped if already recorded) · a weekday after-close check that alerts only when a new drawdown level is crossed · a Sunday digest with a nudge if this month isn't done.

**The same from the terminal:** `pda plan`, `pda extra 5000`, `pda portfolio`, `pda drift`, `pda guardrails`, `pda goal`, `pda stress`, `pda bought VTI 500`, `pda history`, `pda undo`, `pda set monthly 3000`, `pda ask "…"`. Add `--offline` to use demo prices.

**Dashboard (optional):** `pip install -e ".[dashboard]"` then `streamlit run dashboard/app.py`.

---

## 8. Run it 24/7 for free

The bot uses Telegram long polling, so there's **no website, domain or open port** to set up. It just needs a machine that stays on.

| Where | How | Cost |
|---|---|---|
| **Your PC / laptop** | `pda bot` (Windows: Task Scheduler → "At log on"; macOS/Linux: `tmux`, or a `systemd --user` service) | $0 |
| **Raspberry Pi / old laptop** | `docker compose up -d` | $0 |
| **Always-free cloud VM** (Oracle Cloud Free Tier, Google Cloud e2-micro) | `git clone` → `pda init` → `docker compose up -d`. The ledger lives in `./data` | $0 |
| **Nothing always on** | Cron or Task Scheduler runs `pda send-plan` on payday; record buys with the CLI | $0 |

---

## 9. How it works

```mermaid
flowchart LR
    TG[Telegram<br/>commands · buttons · text · files] --> BOT[bot.py<br/>auth · handlers · jobs]
    CLI[pda CLI] --> SVC
    DASH[Streamlit] --> SVC
    BOT --> INT[intents.py<br/>rule-based NLU]
    BOT -. optional .-> LLM[llm.py<br/>tool-calling agent]
    INT --> SVC
    LLM -- read-only tools<br/>+ propose_buy --> SVC
    BOT --> SVC[service.py<br/>one facade for every interface]
    SVC --> ENG[engine.py<br/>auto · fixed · stock slot · gap fill]
    ENG --> GR[guardrails.py<br/>buy-only · caps · ratio · cushions]
    SVC --> LED[(ledger.py<br/>SQLite transactions)]
    SVC --> PX[prices.py<br/>Yahoo / demo]
    SVC --> INS[insights.py<br/>goal · drawdown · stress]
    CFG[strategy.yaml<br/>validated] --> SVC
```

**One month, step by step:**
1. **Load:** read `strategy.yaml` (validated), apply any `/set` overrides, replay the ledger to get holdings, fetch prices (cached, with international symbol handling).
2. **Plan:**
   - *auto mode*: each ticker's shortfall vs target is measured *after* adding this month's money, and the money is split in proportion to those shortfalls.
   - *fixed mode*: the written split (scaled to the amount), then the stock slot goes to the candidate furthest below target.
3. **Guardrails, in order:** clamp negatives (buy-only) → trim anything that would pass its cap (measured on the post-buy portfolio) → keep "A ≥ N× B" → keep cushions the largest defensive buys. Freed money goes to your core fund, and each change becomes a one-line explanation.
4. **Finalize:** whole amounts, tiny orders folded into the core fund, and a total that exactly equals what you invest.
5. **You buy at your broker and tap ✅:** each line is recorded at the current price; plans can't be recorded twice; `/undo` reverts.
6. **Watch:** a daily snapshot. A drawdown is measured on unrealized gain, so deposits don't hide losses, and the alert fires once per level per peak.

**Why the AI can't hurt you:** it only gets tools that *read* (portfolio, plan, guardrails, goal, stress) plus `propose_buy`, which shows a confirm button. No tool sells, edits the config or deletes anything. Without an AI key, the rule-based parser handles the common messages, so the whole product works for $0.

A deeper walkthrough of how it's built, with the reasoning behind each decision, is in **[docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md)**.

---

## 10. Project structure

```
portfolio-deploy-agent/
├── src/pda/
│   ├── config.py       strategy.yaml → typed Strategy; strict validation; ticker normalization
│   ├── models.py       Position, Snapshot, Plan, BuyLine, Adjustment, RuleCheck
│   ├── money.py        currency formatting (₹, €, $ …)
│   ├── prices.py       PriceProvider protocol: YahooPrices (cached, intl. symbols) / StaticPrices
│   ├── ledger.py       append-only SQLite: transactions, plans, snapshots, alerts, settings
│   ├── portfolio.py    holdings + prices → Snapshot with drift
│   ├── engine.py       monthly_plan (auto/fixed), pick_slot, gap_fill, extra_plan
│   ├── guardrails.py   apply_guardrails (moves money) · check_portfolio (status)
│   ├── insights.py     goal projection · drawdown · stress test
│   ├── importers.py    broker CSV / YAML import
│   ├── intents.py      rule-based natural-language parsing (no key needed)
│   ├── llm.py          OpenAI-compatible tool-calling agent (Groq / Gemini / Ollama)
│   ├── onboarding.py   pda init (wizard) · pda demo · pda doctor
│   ├── formatting.py   Telegram HTML + plain-text output
│   ├── service.py      facade shared by bot, CLI, AI tools and dashboard
│   ├── bot.py          Telegram handlers, buttons, scheduled jobs
│   └── __main__.py     the `pda` CLI
├── examples/           preset plans + example holdings
├── config/             demo_prices.yaml (your strategy.yaml / holdings.yaml are gitignored here)
├── tests/              151 offline tests
├── dashboard/app.py    optional Streamlit dashboard
├── scripts/            one-command setup (setup.sh / setup.ps1)
├── docs/               CONFIGURATION · HOW_IT_WORKS · INTERVIEW_GUIDE · LINKEDIN_POST
├── Dockerfile · docker-compose.yml · .github/workflows/ci.yml
```

---

## 11. Testing & quality

```bash
pip install -e ".[dev]"
pytest -q                 # 151 tests, no network, a few seconds
ruff check src tests
```
What's covered:
- **Money invariants:** totals are exact, nothing is ever negative, and no capped ticker ends above its cap at any amount.
- **Each guardrail:** including how they interact (two real bugs were caught this way).
- **Auto and fixed modes**, and every preset.
- **The setup wizard**, driven with scripted answers.
- **The ledger:** undo, undo of an import, average-cost sells.
- **Parsers:** CSVs from several brokers, plain-English messages.
- **Telegram handlers**, driven with fake updates.
- **The AI tool loop**, tested with a scripted fake model. It proves that `propose_buy` never writes.

CI runs lint, validates every preset, runs the demo and the tests on Python 3.11 and 3.12, renders the dashboard headlessly, and builds the Docker image (checking that no personal files end up inside it).

---

## 12. FAQ

**Does it place trades?** No. It tells you what to buy; you place the orders at your broker. That's deliberate: there are no broker credentials and no risk of a runaway bot.

**Which brokers?** Any. Import accepts Fidelity, Schwab and Vanguard positions CSVs, Zerodha-style exports, or a simple `ticker,shares,avg_cost` file. You can also record buys by hand.

**Which countries and tickers?** Anything on Yahoo Finance: `RELIANCE.NS` (India), `VOD.L` (UK), `SHOP.TO` (Canada), `VWCE.DE` (Germany), `BTC-USD` (crypto). Set `profile.currency` to your symbol.

**Will it ever tell me to sell?** No. The engine has no sell output. `/sold` exists only to keep your records in sync if you already sold, and it asks you to confirm.

**What does it cost?** $0: Telegram's bot API, Yahoo Finance data, SQLite, and optional free AI tiers. Most messages never touch the AI.

**Where is my data?** Your plan and ledger stay on your machine (`config/strategy.yaml`, `data/pda.db`, both gitignored). Three things do leave it:
- **Price lookups** send ticker symbols only to Yahoo Finance.
- **Telegram** delivers the bot's messages, so buy lists and balances pass through Telegram's servers. Bot chats are not end-to-end encrypted. Prefer the terminal (`pda plan`) if that matters to you.
- **The AI assistant**, if you turn it on, sends your question plus the numbers needed to answer it to the provider you chose. Use `LLM_PROVIDER=ollama` to keep AI fully local, or leave AI off.
- **Nothing else.** There are no accounts, analytics or telemetry, and the author never sees your data. The optional dashboard has Streamlit's usage statistics switched off (`.streamlit/config.toml`).

**I forked it. Can my numbers end up on GitHub?** Not by accident: the plan, holdings, ledger, `.env`, broker CSV/PDF/Excel exports and `*.db` files are gitignored; `pda doctor` fails if any of them is tracked by git; and CI fails a push that contains them. Only the made-up files in `examples/` are public.

**Can a friend use my copy?** Better for them to clone the repo and run `pda init`: every person gets their own plan, ledger and bot. Nothing of yours is in the repo, so they start from a clean slate.

**Is this financial advice?** No. It's a tool that follows the plan *you* write. Do your own research.

---

## 13. Docs, roadmap, license

| Doc | For |
|---|---|
| [docs/CONFIGURATION.md](docs/CONFIGURATION.md) | Every field in `strategy.yaml`, with examples |
| [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md) | Architecture and step-by-step build walkthrough |
| [docs/INTERVIEW_GUIDE.md](docs/INTERVIEW_GUIDE.md) | Presenting the project: pitch, decisions, Q&A |
| [docs/LINKEDIN_POST.md](docs/LINKEDIN_POST.md) | A ready-to-post announcement |
| [docs/LOCAL_AI.md](docs/LOCAL_AI.md) | Local/offline AI: why, where it helps, the design to make it first-class, and how it compares with cloud options such as Amazon Ergo on Bedrock |

**Roadmap:** read-only brokerage sync · look-through exposure (e.g. NVDA inside VTI/QQQ) · multi-user hosted version · tax-lot tracking · an evaluation set for comparing AI providers · first-class local/offline AI ([design](docs/LOCAL_AI.md)).

MIT licensed. Contributions welcome: open an issue with your plan style or broker CSV format.

*Personal planning tool. Not financial advice. Market data from Yahoo Finance may be delayed.*
