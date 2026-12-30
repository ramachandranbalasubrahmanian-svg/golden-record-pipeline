"""Tests that records of one customer are matched across the four source systems."""
import pytest

from app.pipeline import entity_resolution as er
from scripts.evaluate_matching import score

# One customer as each source system stores it: see data/generators/source_systems.py.
CRM = {"external_id": "CRM-1", "source_system": "CRM", "first_name": "Anna", "last_name": "Müller",
       "email": "anna.muller@example.com", "phone": "(555) 123-4567", "city": "Berlin", "country": "DE"}
KYC = {"external_id": "KYC-1", "source_system": "KYC", "first_name": "Anna", "last_name": "Müller",
       "date_of_birth": "1985-03-15", "country": "DEU"}
CBS = {"external_id": "CBS-1", "source_system": "CBS", "first_name": "ANNA", "last_name": "MÜLLER",
       "date_of_birth": "15/03/1985", "phone": "+1-555-123-4567", "city": "Berlin", "country": "DE"}


@pytest.fixture(autouse=True)
def rules_only(monkeypatch, tmp_path):
    """Test the rules even where a trained model file exists."""
    monkeypatch.setattr(er, "MODEL_PATH", tmp_path / "no_model.pkl")


def _clusters(*records):
    clusters = er.run_entity_resolution(list(records))["clusters"]
    return sorted(sorted(ids) for ids in clusters.values())


def test_crm_matches_cbs_by_phone():
    assert _clusters(CRM, CBS) == [["CBS-1", "CRM-1"]]


def test_name_in_capitals_matches():
    assert _clusters(KYC, CBS) == [["CBS-1", "KYC-1"]]


def test_crm_reaches_kyc_through_cbs():
    assert _clusters(CRM, KYC, CBS) == [["CBS-1", "CRM-1", "KYC-1"]]


def test_same_phone_other_name_not_matched():
    assert _clusters(CRM, {**CBS, "last_name": "SCHMIDT"}) == []


def test_household_sharing_a_phone_not_matched():
    father = {**CBS, "external_id": "CBS-2", "first_name": "HANS", "date_of_birth": "02/07/1950"}
    assert _clusters(CBS, father) == []


def test_same_birth_date_other_name_not_matched():
    # Same first three letters, so the two records are compared.
    other = {**KYC, "external_id": "KYC-2", "last_name": "Mülhausen"}
    assert len(er.generate_candidate_pairs([KYC, other])) == 1
    assert _clusters(KYC, other) == []


@pytest.mark.parametrize("phone", [None, "", "n/a", "12345"])
def test_missing_or_short_phone_makes_no_pair(phone):
    a = {**CRM, "email": None, "phone": phone}
    assert er.generate_candidate_pairs([a, {**a, "external_id": "CRM-2"}]) == []


def test_score_counts_pairs_against_true_customer():
    records = [
        {"external_id": "a", "source_system": "CRM", "customer_id": "1"},
        {"external_id": "b", "source_system": "CBS", "customer_id": "1"},
        {"external_id": "c", "source_system": "KYC", "customer_id": "1"},
        {"external_id": "d", "source_system": "KYC", "customer_id": "2"},
    ]
    # a-b is right, a-d and b-d are wrong, a-c and b-c are missed.
    rows, n_clusters = score(records, {"a": ["a", "b", "d"]})
    total = rows[0]
    assert (total["true"], total["found"], total["correct"]) == (3, 3, 1)
    assert total["precision"] == total["recall"] == total["f1"] == pytest.approx(1 / 3)
    assert n_clusters == 2
    crm_cbs = next(r for r in rows if r["pair"] == "CRM-CBS")
    assert crm_cbs["precision"] == crm_cbs["recall"] == 1.0
