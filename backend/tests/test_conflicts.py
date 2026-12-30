"""Tests for the synthetic conflict injector."""
import pandas as pd

from data.generators.conflicts import inject_conflicts


def test_address_conflict_is_a_variant_of_the_crm_address(tmp_path):
    ids = ["c1", "c2"]
    pd.DataFrame({"customer_id": ids, "address_line1": ["1 Main Street"] * 2}).to_csv(
        tmp_path / "crm_records.csv", index=False)
    pd.DataFrame({"customer_id": ids, "address_line1": [None] * 2}).to_csv(
        tmp_path / "kyc_records.csv", index=False)

    inject_conflicts(str(tmp_path), n_conflicts=2)

    kyc = pd.read_csv(tmp_path / "kyc_records.csv")
    assert kyc["address_line1"].dropna().tolist() == ["1 Main St Apt 4"]
