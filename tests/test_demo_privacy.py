"""Demo mode never touches real data, and the doctor catches private files committed to git."""

import shutil
import subprocess

import pytest

import pda.__main__ as cli
from pda.ledger import Ledger
from pda.onboarding import tracked_private_files


@pytest.fixture
def demo_db(tmp_path, monkeypatch):
    db = tmp_path / "demo.db"
    monkeypatch.setattr(cli, "DEMO_DB", db)
    monkeypatch.delenv("PDA_DEMO", raising=False)
    monkeypatch.delenv("TELEGRAM_DEMO_BOT_TOKEN", raising=False)
    return db


def test_demo_seeds_example_holdings_and_leaves_real_ledger_alone(demo_db, tmp_path, capsys):
    real = tmp_path / "real.db"
    assert cli.main(["--demo", "--offline", "--db", str(real), "portfolio"]) == 0
    out = capsys.readouterr()
    assert "DEMO MODE" in out.err
    assert "Portfolio" in out.out
    assert not real.exists()
    assert "VTI" in Ledger(demo_db).holdings()


def test_demo_records_go_to_demo_ledger_and_reset_restores_examples(demo_db):
    cli.main(["--demo", "--offline", "bought", "KO", "100", "--price", "70"])
    assert "KO" in Ledger(demo_db).holdings()
    import gc
    gc.collect()  # Windows can't delete a SQLite file while a connection is still open
    assert cli.main(["reset-demo"]) == 0
    assert not demo_db.exists()
    cli.main(["--demo", "--offline", "portfolio"])
    assert "KO" not in Ledger(demo_db).holdings()


def test_demo_refuses_init(demo_db, capsys):
    assert cli.main(["--demo", "init", "--yes"]) == 1
    assert "without --demo" in capsys.readouterr().err


def test_demo_uses_separate_demo_bot_token(demo_db, monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "111:real")
    monkeypatch.setenv("TELEGRAM_DEMO_BOT_TOKEN", "222:demo")
    args = cli.argparse.Namespace(strategy="x", db="y", cmd="bot")
    cli.enter_demo(args)
    import os
    assert os.environ["TELEGRAM_BOT_TOKEN"] == "222:demo"
    assert args.db == str(demo_db)


@pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")
def test_doctor_flags_private_files_tracked_by_git(tmp_path):
    def git(*a):
        subprocess.run(["git", *a], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "strategy.yaml").write_text("x")
    (tmp_path / "README.md").write_text("x")
    git("add", "README.md")
    assert tracked_private_files(tmp_path) == []
    git("add", "-f", "config/strategy.yaml")
    assert tracked_private_files(tmp_path) == ["config/strategy.yaml"]


def test_not_a_git_checkout_is_not_an_error(tmp_path):
    assert tracked_private_files(tmp_path) is None
