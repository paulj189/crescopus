"""Housekeeping: old one-off patch scripts and their backups stay out of the repository."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_no_apply_scripts_or_backups():
    leftovers = [p.name for p in ROOT.iterdir() if p.name.startswith(("apply_", "_backup_apply_"))]
    leftovers += ["apply/"] if (ROOT / "apply").exists() else []
    assert leftovers == []


def test_first_plan_save_is_version_one():
    # Every save_plan definition must keep a plan's first save at version 1.
    for path in ("sql/migration_plan_version_one.sql", "sql/migration_nov_fixes.sql",
                 "sql/New design/migration_plan_ledger.sql"):
        sql = open(path).read()
        assert "case when v_first then version else version + 1 end" in sql, path
