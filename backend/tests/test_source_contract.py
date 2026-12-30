"""Each check in sql/source_contract.sql passes on good records and fails on the fault it is there for."""
import csv
import sys

import pytest

from scripts import check_sources

GOOD = {
    "crm": {"external_id": "CRM-1", "source_system": "CRM", "first_name": "Anna", "last_name": "Müller", "country": "DE"},
    "kyc": {"external_id": "KYC-1", "source_system": "KYC", "first_name": "Anna", "last_name": "Müller", "country": "DEU",
            "date_of_birth": "1985-03-15", "kyc_status": "VERIFIED", "kyc_expiry_at": "2999-01-01T00:00:00",
            "is_sanctioned": "True", "sanctions_list": "OFAC_SDN"},
    "cbs": {"external_id": "CBS-1", "source_system": "CBS", "first_name": "ANNA", "last_name": "MÜLLER", "country": "DE",
            "date_of_birth": "15/03/1985"},
    "risk": {"external_id": "RISK-1", "source_system": "RISK", "first_name": "Anna", "last_name": "Müller",
             "date_of_birth": "1985-03-15"},
}


def _write(folder, source="crm", **fault):
    """Write one good record per source, and a second one with the fault."""
    for name, good in GOOD.items():
        rows = [good] + ([{**good, "external_id": "X-2", **fault}] if name == source else [])
        with open(folder / f"{name}_records.csv", "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(good))
            writer.writeheader()
            writer.writerows(rows)


def _failed(folder):
    return [(name, severity, source, failed) for name, severity, source, failed, _ in check_sources.check(folder) if failed]


def test_good_records_pass(tmp_path):
    _write(tmp_path)
    assert _failed(tmp_path) == []


@pytest.mark.parametrize("source, fault, check, severity", [
    ("crm", {"external_id": "CRM-1"}, "record id is present and unique", "block"),
    ("crm", {"external_id": ""}, "record id is present and unique", "block"),
    ("risk", {"last_name": ""}, "first and last name are present", "block"),
    ("cbs", {"date_of_birth": "31/13/1985"}, "birth date is a real date", "block"),
    ("cbs", {"date_of_birth": "1985-03-15"}, "birth date is a real date", "block"),
    ("kyc", {"date_of_birth": ""}, "birth date is a real date", "block"),
    ("kyc", {"country": "DE"}, "country code has the agreed length", "block"),
    ("kyc", {"sanctions_list": ""}, "a sanctioned customer names the sanctions list", "block"),
    ("kyc", {"kyc_expiry_at": "2020-01-01T00:00:00"}, "a verified customer has an identity check that is still valid", "warn"),
    ("risk", {"date_of_birth": "2999-01-01"}, "customer is 18 or older", "warn"),
])
def test_fault_fails_only_its_check(tmp_path, source, fault, check, severity):
    _write(tmp_path, source, **fault)
    assert _failed(tmp_path) == [(check, severity, source.upper(), 1)]


@pytest.mark.parametrize("fault, exit_code", [({"country": "DE"}, 1), ({"kyc_expiry_at": "2020-01-01T00:00:00"}, 0)])
def test_only_a_blocking_failure_stops_the_pipeline(tmp_path, monkeypatch, fault, exit_code):
    _write(tmp_path, "kyc", **fault)
    monkeypatch.setattr(sys, "argv", ["check_sources.py", str(tmp_path)])
    assert check_sources.main() == exit_code
