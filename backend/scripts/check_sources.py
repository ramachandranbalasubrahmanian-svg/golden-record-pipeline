"""
Run sql/source_contract.sql on the four source files and stop on a blocking failure. Needs no database.
Run: cd backend && python scripts/check_sources.py [folder with the four *_records.csv files]
Without a folder it checks freshly generated synthetic data.
"""
import csv
import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

SOURCES = ["crm", "kyc", "cbs", "risk"]


def check(raw: Path) -> list[tuple]:
    """Rows of (check, severity, source, failed, checked)."""
    db = sqlite3.connect(":memory:")
    for source in SOURCES:
        with open(raw / f"{source}_records.csv", encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            columns = next(reader)
            names = ", ".join('"' + c.replace('"', '""') + '"' for c in columns)
            db.execute(f"CREATE TABLE {source} ({names})")
            db.executemany(f"INSERT INTO {source} VALUES ({', '.join('?' * len(columns))})", reader)
    return db.execute((ROOT / "sql" / "source_contract.sql").read_text(encoding="utf-8")).fetchall()


def main() -> int:
    if len(sys.argv) > 1:
        rows = check(Path(sys.argv[1]))
    else:
        from scripts.evaluate_matching import make_source_records
        with tempfile.TemporaryDirectory() as tmp:
            make_source_records(Path(tmp))
            rows = check(Path(tmp))

    for name, severity, source, failed, checked in rows:
        print(f"{'FAIL' if failed else 'ok':<5}{severity:<6}{source:<5}{failed:>6} of {checked:<6} {name}")
    blocked = sum(1 for _, severity, _, failed, _ in rows if severity == "block" and failed)
    print(f"\n{len(rows)} checks, {blocked} blocking failures")
    return 1 if blocked else 0


if __name__ == "__main__":
    sys.exit(main())
