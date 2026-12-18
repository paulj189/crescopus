"""Housekeeping: old one-off patch scripts and their backups stay out of the repository."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_no_apply_scripts_or_backups():
    leftovers = [p.name for p in ROOT.iterdir() if p.name.startswith(("apply_", "_backup_apply_"))]
    leftovers += ["apply/"] if (ROOT / "apply").exists() else []
    assert leftovers == []
