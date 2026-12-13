"""Dip alerts: /watch NVDA -10%, /watch GOOGL 250."""

import asyncio
from types import SimpleNamespace

import pytest

from pda import intents
from pda.bot import Bot
from pda.formatting import fmt_watch_alert, fmt_watches
from pda.ledger import Ledger
from pda.service import ServiceError

CHAT = 42


@pytest.mark.parametrize("text, ticker, value, pct", [
    ("watch NVDA -10%", "NVDA", 10, True),
    ("/watch nvda 10 %", "NVDA", 10, True),
    ("watch GOOGL 250", "GOOGL", 250, False),
    ("watch googl $1,250.50", "GOOGL", 1250.5, False),
    ("watch BRK.B below 400", "BRK.B", 400, False),
    ("watch RELIANCE.NS -8%", "RELIANCE.NS", 8, True),
    ("alert me if nvda drops 10%", "NVDA", 10, True),
    ("tell me when AMD falls below $120", "AMD", 120, False),
    ("notify me if googl is down more than 15 percent", "GOOGL", 15, True),
])
def test_parse_watch(text, ticker, value, pct):
    i = intents.parse(text)
    assert i and i.name == "watch"
    assert i.args == {"ticker": ticker, "value": value, "pct": pct}


@pytest.mark.parametrize("text", ["watch", "watch NVDA", "watch the market", "bought 400 of nvda"])
def test_not_a_watch(text):
    i = intents.parse(text)
    assert not i or i.name != "watch"


def test_drop_watch_fires_once_with_cap_context(service):
    w, price = service.add_watch("nvda", 10, pct=True)
    assert price == 189.0 and w.level == pytest.approx(170.1)
    assert service.check_watches() == []          # not down yet

    service.prices.prices["NVDA"] = 165.0          # -12.7%
    [hit] = service.check_watches()
    assert hit.watch.ticker == "NVDA" and hit.price == 165.0
    assert hit.change_pct == pytest.approx(-12.7, abs=0.1)
    assert hit.cap_pct == 5 and hit.room == 0      # the example NVDA is already over its cap
    assert "Already at its 5% cap" in fmt_watch_alert(hit)
    assert service.check_watches() == []          # fires only once

    service.add_watch("NVDA", 10, pct=True)        # re-arm from the new price
    assert service.ledger.watches()[0].armed


def test_price_watch_and_room_before_cap(service):
    service.add_watch("MSFT", 300, pct=False)
    service.prices.prices["MSFT"] = 299.0
    [hit] = service.check_watches()
    assert hit.target_pct == 4 and hit.cap_pct == 5
    assert hit.room > 0
    assert "Room before its 5% cap" in fmt_watch_alert(hit)


def test_untargeted_ticker_is_allowed(service):
    service.add_watch("KO", 5, pct=True)
    service.prices.prices["KO"] = 60.0
    [hit] = service.check_watches()
    assert hit.target_pct is None and hit.cap_pct is None
    assert "isn't in your targets" in fmt_watch_alert(hit)


def test_rejections(service):
    with pytest.raises(ServiceError, match="already at"):
        service.add_watch("AAPL", 999, pct=False)
    with pytest.raises(ServiceError, match="between 1% and 99%"):
        service.add_watch("AAPL", 150, pct=True)
    with pytest.raises(ServiceError, match="No price"):
        service.add_watch("ZZZZ", 10, pct=True)


def test_status_list_and_remove(service):
    service.add_watch("NVDA", 10, pct=True)
    service.add_watch("GOOGL", 250, pct=False)
    html = fmt_watches(service.watch_status())
    assert "NVDA" in html and "GOOGL" in html and "away" in html
    assert service.remove_watch("nvda") is True
    assert service.remove_watch("NVDA") is False
    assert [w.ticker for w in service.ledger.watches()] == ["GOOGL"]


def test_watches_survive_restart(tmp_path, strategy, prices):
    from pda.service import Service
    db = tmp_path / "x.db"
    Service(strategy, Ledger(db), prices).add_watch("NVDA", 10, pct=True)
    assert [w.ticker for w in Ledger(db).watches()] == ["NVDA"]


# ── bot ───────────────────────────────────────────────────────────────
def _bot(service):
    b = Bot(service, "1:x", chat_id=CHAT)
    b.sent = []

    async def capture(update, html, markup=None):
        b.sent.append(html)

    b.send = capture
    return b


def _update(text=""):
    msg = SimpleNamespace(text=text, replies=[])

    async def reply_text(t, **kw):
        msg.replies.append(t)

    msg.reply_text = reply_text
    async def noop(*a, **kw):
        return None

    return SimpleNamespace(effective_chat=SimpleNamespace(id=CHAT, send_action=noop), effective_message=msg,
                           callback_query=None)


def test_bot_watch_command_and_plain_english(service):
    b = _bot(service)
    asyncio.run(b.cmd_watch(_update(), SimpleNamespace(args=["NVDA", "-10%"], chat_data={})))
    assert "Watching <b>NVDA</b>" in b.sent[-1]
    asyncio.run(b.on_text(_update("alert me if googl drops 8%"), SimpleNamespace(args=[], chat_data={})))
    assert "Watching <b>GOOGL</b>" in b.sent[-1]
    asyncio.run(b.cmd_watch(_update(), SimpleNamespace(args=[], chat_data={})))
    assert "Dip alerts" in b.sent[-1]


def test_bot_job_sends_alert(service):
    b = _bot(service)
    service.add_watch("NVDA", 10, pct=True)
    service.prices.prices["NVDA"] = 150.0
    sent = []

    async def send_message(chat_id, text, **kw):
        sent.append((chat_id, text))

    asyncio.run(b.job_watch(SimpleNamespace(bot=SimpleNamespace(send_message=send_message))))
    assert sent and sent[0][0] == CHAT and "Dip alert: NVDA" in sent[0][1]
