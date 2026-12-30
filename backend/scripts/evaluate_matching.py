"""
Measure matching quality on the synthetic customers. Needs no database.
Run: cd backend && python scripts/evaluate_matching.py
With a trained model the scores are not independent: it is trained on the same seeded customers.
"""
import csv
import sys
import tempfile
from collections import Counter, defaultdict
from itertools import combinations, combinations_with_replacement
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.pipeline.entity_resolution import MODEL_PATH, run_entity_resolution
from data.generators import conflicts, customers, duplicates, source_systems

SOURCES = ["CRM", "KYC", "CBS", "RISK"]


def make_source_records(raw: Path) -> list[dict]:
    """Same steps and sizes as data/generate_all.py, without the transactions."""
    customers.generate(n=5000, output_path=str(raw / "customers_master.csv"))
    source_systems.split_to_sources(str(raw / "customers_master.csv"), str(raw))
    duplicates.inject_duplicates(str(raw), n_duplicates=500)
    conflicts.inject_conflicts(str(raw), n_conflicts=1000)

    records = []
    for source in SOURCES:
        with open(raw / f"{source.lower()}_records.csv", encoding="utf-8") as f:
            records.extend(csv.DictReader(f))
    return records


def count_pairs(groups: dict) -> Counter:
    """Count record pairs that share a group, per pair of source systems."""
    counts = Counter()
    for sources in groups.values():
        counts.update(combinations(sorted(sources, key=SOURCES.index), 2))
    return counts


def score(records: list[dict], clusters: dict[str, list[str]]) -> tuple[list[dict], int]:
    """Compare clusters with the true customer_id. Returns score rows and the cluster count."""
    cluster_of = {rid: root for root, ids in clusters.items() for rid in ids}
    by_customer, by_cluster, by_both = defaultdict(list), defaultdict(list), defaultdict(list)
    for r in records:
        # A record the matcher never linked is a cluster of its own.
        cluster = cluster_of.get(r["external_id"], r["external_id"])
        by_customer[r["customer_id"]].append(r["source_system"])
        by_cluster[cluster].append(r["source_system"])
        by_both[r["customer_id"], cluster].append(r["source_system"])

    true, found, correct = count_pairs(by_customer), count_pairs(by_cluster), count_pairs(by_both)

    def row(name, t, f, c):
        return {
            "pair": name, "true": t, "found": f, "correct": c,
            "precision": c / f if f else 0.0,
            "recall": c / t if t else 0.0,
            "f1": 2 * c / (t + f) if t + f else 0.0,
        }

    rows = [row("ALL", true.total(), found.total(), correct.total())]
    for p in combinations_with_replacement(SOURCES, 2):
        if true[p] or found[p]:
            rows.append(row("-".join(p), true[p], found[p], correct[p]))
    return rows, len(by_cluster)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        records = make_source_records(Path(tmp))

    hidden = [{k: v for k, v in r.items() if k != "customer_id"} for r in records]
    result = run_entity_resolution(hidden)
    rows, n_clusters = score(records, result["clusters"])

    print(f"\nMatcher: {'trained model' if MODEL_PATH.exists() else 'rules'}")
    print(f"{'Sources':<10} {'True':>7} {'Found':>7} {'Correct':>8} {'Precision':>10} {'Recall':>8} {'F1':>8}")
    print("-" * 64)
    for r in rows:
        print(f"{r['pair']:<10} {r['true']:>7} {r['found']:>7} {r['correct']:>8} "
              f"{r['precision']:>10.4f} {r['recall']:>8.4f} {r['f1']:>8.4f}")
    print(f"\nSource records: {len(records)}")
    print(f"Clusters: {n_clusters} | True customers: {len({r['customer_id'] for r in records})}")


if __name__ == "__main__":
    main()
