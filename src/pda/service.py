"""Service facade: the one object the bot, CLI, LLM tools and dashboard talk to.

Keeping every interface on the same facade means "what Telegram shows" and
"what the CLI prints" can never disagree.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from pda.config import SETTABLE, Strategy, normalize_ticker
from pda.engine import extra_plan, monthly_plan
from pda.guardrails import check_portfolio
from pda.importers import parse_file
from pda.insights import Drawdown, Projection, StressResult, project, stress_test
from pda.ledger import Ledger, LedgerError, Tx, Watch
from pda.models import Plan, RuleCheck, Snapshot
from pda.money import money, set_currency
from pda.portfolio import build_snapshot
from pda.prices import PriceProvider


class ServiceError(ValueError):
    """User-facing error with a message safe to show in chat."""


@dataclass
class Recorded:
    batch: str
    rows: list[tuple[str, float, float, float]]  # ticker, shares, price, amount
    warnings: list[str]


@dataclass
class DeployEntry:
    day: str          # YYYY-MM-DD
    source: str       # plan | extra | manual
    amount: float
    tickers: list[str]


@dataclass
class MonthSummary:
    month: str        # YYYY-MM
    target: float     # the monthly amount
    total: float      # everything bought this month
    entries: list[DeployEntry]
    by_ticker: dict[str, float]

    @property
    def remaining(self) -> float:
        return max(self.target - self.total, 0.0)


@dataclass
class WatchHit:
    """A dip alert that just fired, with what it means for the plan."""
    watch: Watch
    price: float
    weight_pct: float          # share of the portfolio now
    target_pct: float | None   # None = not in the plan's targets
    cap_pct: float | None      # None = no cap applies
    room: float | None         # money it can take before hitting the cap (None = uncapped)

    @property
    def change_pct(self) -> float:
        ref = self.watch.ref_price
        return (self.price / ref - 1) * 100 if ref else 0.0


class Service:
    def __init__(self, strategy: Strategy, ledger: Ledger, prices: PriceProvider):
        self.base_strategy = strategy
        self.ledger = ledger
        self.prices = prices
        self.strategy = strategy.with_overrides(ledger.settings())
        set_currency(strategy.currency)

    # ── settings (/set monthly 3000) ───────────────────────────────────
    ALIASES = {"monthly": "monthly_amount", "amount": "monthly_amount", "goal": "goal_value",
               "day": "reminder_day", "payday": "reminder_day", "return": "expected_return"}

    def set_setting(self, key: str, raw: str) -> tuple[str, float]:
        key = self.ALIASES.get(key.lower(), key.lower())
        if key not in SETTABLE:
            raise ServiceError("You can set: monthly, goal, day, return. Example: /set monthly 3000")
        try:
            value = float(str(raw).replace(",", "").replace("$", "").rstrip("%kK")) * (
                1000 if str(raw).lower().endswith("k") else 1)
        except ValueError as exc:
            raise ServiceError(f"{raw!r} isn't a number") from exc
        if key == "expected_return" and value > 1:
            value /= 100  # "7" means 7%
        if key == "reminder_day" and not 1 <= value <= 28:
            raise ServiceError("Day must be 1–28 so it exists every month.")
        if key in ("monthly_amount", "goal_value") and value <= 0:
            raise ServiceError("Must be positive.")
        if key == "expected_return" and not -0.5 < value < 0.5:
            raise ServiceError("Use something like 7 (for 7%).")
        self.ledger.set_setting(key, str(value))
        self.strategy = self.base_strategy.with_overrides(self.ledger.settings())
        return key, value

    def reset_settings(self) -> None:
        self.ledger.clear_settings()
        self.strategy = self.base_strategy

    # ── read side ──────────────────────────────────────────────────────
    def snapshot(self, save: bool = True) -> Snapshot:
        holdings = self.ledger.holdings()
        tickers = sorted(set(self.strategy.targets) | set(holdings))
        snap = build_snapshot(holdings, self.strategy, self.prices.get_prices(tickers))
        if save and snap.total_value > 0 and not snap.missing_prices:
            self.ledger.save_snapshot(date.today(), snap.total_value, snap.total_cost)
        return snap

    def guardrails(self, snap: Snapshot | None = None) -> list[RuleCheck]:
        return check_portfolio(snap or self.snapshot(), self.strategy, self.ledger.sell_count())

    def goal(self, snap: Snapshot | None = None, monthly: float | None = None) -> list[Projection]:
        snap = snap or self.snapshot()
        return project(
            snap.total_value, monthly or self.strategy.monthly_amount,
            self.strategy.goal_value, self.strategy.expected_return,
        )

    def stress(self, snap: Snapshot | None = None) -> list[StressResult]:
        return stress_test(snap or self.snapshot())

    def history(self, limit: int = 15) -> list[Tx]:
        return self.ledger.recent(limit)

    def drawdown(self, snap: Snapshot) -> Drawdown | None:
        peak = self.ledger.peak()
        if not peak:
            return None
        return Drawdown(peak[0], peak[1], snap.gain)

    def new_drawdown_alert(self, snap: Snapshot) -> tuple[float, Drawdown] | None:
        """Return (level, drawdown) the first time a drawdown level is crossed since the last peak."""
        dd = self.drawdown(snap)
        if not dd or dd.dollars <= 0:
            return None
        pct = dd.pct(snap.total_cost)
        crossed = [lvl for lvl in self.strategy.drawdown_levels if pct >= lvl]
        if not crossed:
            return None
        level = max(crossed)
        key = f"dd:{dd.peak_day}:{level:g}"
        if self.ledger.alert_sent(key):
            return None
        self.ledger.mark_alert(key)
        return level, dd

    # ── dip alerts ─────────────────────────────────────────────────────
    MAX_WATCHES = 25

    def _price(self, ticker: str) -> float:
        price = self.prices.get_prices([ticker]).get(ticker)
        if price is None:
            raise ServiceError(f"No price for {ticker}. Check the symbol on finance.yahoo.com.")
        return price

    def add_watch(self, ticker: str, value: float, pct: bool) -> tuple[Watch, float]:
        """pct=True: alert when it drops `value`% from today's price. Otherwise: when it's at or below `value`."""
        ticker = normalize_ticker(ticker)
        value = abs(float(value))
        existing = {w.ticker for w in self.ledger.watches()}
        if ticker not in existing and len(existing) >= self.MAX_WATCHES:
            raise ServiceError(f"You already have {self.MAX_WATCHES} alerts. Remove one with /unwatch TICKER.")
        price = self._price(ticker)
        if pct:
            if not 0 < value < 100:
                raise ServiceError("Use a drop between 1% and 99%, e.g. /watch NVDA -10%")
            w = Watch(ticker, "drop", value, price, datetime.now().isoformat(timespec="seconds"))
        else:
            if value <= 0:
                raise ServiceError("The price must be above 0.")
            if price <= value:
                raise ServiceError(f"{ticker} is already at {money(price)}, at or below {money(value)}. "
                                   f"Pick a lower price, or a % drop like /watch {ticker} -10%")
            w = Watch(ticker, "below", value, price, datetime.now().isoformat(timespec="seconds"))
        self.ledger.save_watch(w)
        return w, price

    def remove_watch(self, ticker: str) -> bool:
        return self.ledger.delete_watch(normalize_ticker(ticker))

    def watch_status(self) -> list[tuple[Watch, float | None]]:
        ws = self.ledger.watches()
        prices = self.prices.get_prices([w.ticker for w in ws]) if ws else {}
        return [(w, prices.get(w.ticker)) for w in ws]

    def check_watches(self) -> list[WatchHit]:
        """Fire every armed watch whose price is at or below its level. Each fires once."""
        armed = [w for w in self.ledger.watches() if w.armed]
        if not armed:
            return []
        prices = self.prices.get_prices([w.ticker for w in armed])
        fired = [(w, prices[w.ticker]) for w in armed
                 if prices.get(w.ticker) is not None and prices[w.ticker] <= w.level]
        if not fired:
            return []
        snap = self.snapshot(save=False)
        total = snap.total_value
        hits: list[WatchHit] = []
        for w, price in fired:
            self.ledger.mark_watch_triggered(w.ticker, price)
            w.triggered_at, w.trigger_price = datetime.now().isoformat(timespec="seconds"), price
            spec = self.strategy.spec(w.ticker)
            cap = self.strategy.guardrails.cap_for(spec, w.ticker)
            held = snap.value_of(w.ticker)
            weight = held / total * 100 if total else 0.0
            room = None
            if cap is not None:
                # largest buy B with (held + B) / (total + B) <= cap
                room = max(0.0, (cap / 100 * total - held) / (1 - cap / 100)) if cap < 100 else None
            hits.append(WatchHit(w, price, weight, spec.pct if spec else None, cap, room))
        return hits

    def month_summary(self, month: str | None = None) -> MonthSummary:
        """Every buy recorded this month (plan taps, /extra, manual /bought), grouped by batch."""
        month = month or datetime.now().strftime("%Y-%m")
        kinds = self.ledger.plan_kinds_by_batch()
        entries: dict[str, DeployEntry] = {}
        by_ticker: dict[str, float] = {}
        for tx in self.ledger.buys_in_month(month):
            source = {"monthly": "plan", "extra": "extra"}.get(kinds.get(tx.batch, ""), "manual")
            e = entries.setdefault(tx.batch, DeployEntry(tx.ts[:10], source, 0.0, []))
            e.amount += tx.amount
            e.tickers.append(tx.ticker)
            by_ticker[tx.ticker] = by_ticker.get(tx.ticker, 0.0) + tx.amount
        total = sum(e.amount for e in entries.values())
        return MonthSummary(month, self.strategy.monthly_amount, total, list(entries.values()), by_ticker)

    def month_deployed(self) -> float:
        """Dollars put in this month so far (e.g. /plan 1500 then /plan 500 = 2000)."""
        return self.month_summary().total

    def month_done(self) -> bool:
        return self.month_deployed() >= self.strategy.monthly_amount - 0.5

    # ── plans ──────────────────────────────────────────────────────────
    def plan(self, amount: float | None = None) -> tuple[Plan, Snapshot]:
        snap = self.snapshot()
        plan = monthly_plan(snap, self.strategy, amount)
        self.ledger.save_plan(plan)
        return plan, snap

    def extra(self, cash: float) -> tuple[Plan, Snapshot]:
        snap = self.snapshot()
        plan = extra_plan(snap, self.strategy, cash)
        self.ledger.save_plan(plan)
        return plan, snap

    def execute_plan(self, plan_id: int) -> Recorded:
        found = self.ledger.get_plan(plan_id)
        if not found:
            raise ServiceError("That plan no longer exists. Send /plan for a fresh one.")
        plan, status = found
        if status == "executed":
            raise ServiceError("Already recorded. Use /undo if that was a mistake.")
        rec = self.record_buys([(ln.ticker, ln.amount, None) for ln in plan.lines], note=f"plan #{plan_id}")
        self.ledger.set_plan_status(plan_id, "executed", rec.batch)
        return rec

    def skip_plan(self, plan_id: int) -> None:
        self.ledger.set_plan_status(plan_id, "skipped")

    # ── write side ─────────────────────────────────────────────────────
    def record_buys(
        self, items: list[tuple[str, float, float | None]], note: str = "", shares_mode: bool = False
    ) -> Recorded:
        """items: (ticker, dollars-or-shares, price or None for live price)."""
        warnings: list[str] = []
        tickers = [normalize_ticker(t) for t, _, _ in items]
        live = self.prices.get_prices([t for (t, (_, _, p)) in zip(tickers, items, strict=True) if p is None])
        rows, out = [], []
        for t, (_, qty, price) in zip(tickers, items, strict=True):
            if qty <= 0:
                raise ServiceError(f"{t}: amount must be positive.")
            px = price or live.get(t)
            if not px:
                raise ServiceError(f"No price for {t}. Add it: /bought {t} {qty:g} @ <price>")
            shares = qty if shares_mode else qty / px
            rows.append((t, "buy", shares, px))
            out.append((t, shares, px, shares * px))
            if t not in self.strategy.targets:
                warnings.append(f"{t} isn't in your strategy targets; tracked but never auto-bought.")
        try:
            batch = self.ledger.record(rows, note=note)
        except LedgerError as exc:
            raise ServiceError(str(exc)) from exc
        return Recorded(batch, out, warnings)

    def record_sell(self, ticker: str, shares: float, price: float | None) -> Recorded:
        t = normalize_ticker(ticker)
        px = price or self.prices.get_prices([t]).get(t)
        if not px:
            raise ServiceError(f"No price for {t}; include one: /sold {t} {shares:g} @ <price>")
        try:
            batch = self.ledger.record([(t, "sell", shares, px)], note="manual sell")
        except LedgerError as exc:
            raise ServiceError(str(exc)) from exc
        return Recorded(batch, [(t, -shares, px, -shares * px)], [])

    def undo(self) -> list[Tx]:
        return self.ledger.undo_last()

    def import_holdings(self, filename: str, content: bytes | str) -> list[tuple[str, float, float]]:
        try:
            rows = parse_file(filename, content)
        except ValueError as exc:
            raise ServiceError(str(exc)) from exc
        self.ledger.replace_with_import(rows, note=f"import {filename}")
        return rows
