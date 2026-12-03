"""Verify the report's reviewer agreement and chart values from aggregate data."""

import json
from math import isclose
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCES = ("experiment_original", "reviewer_a", "reviewer_b")


def agreement_metrics(confusion):
    labels = tuple(confusion)
    row_counts = {a: sum(confusion[a][b] for b in labels) for a in labels}
    column_counts = {b: sum(confusion[a][b] for a in labels) for b in labels}
    total = sum(row_counts.values())
    count = sum(confusion[label][label] for label in labels)
    observed = count / total
    expected = sum(row_counts[label] * column_counts[label] for label in labels) / total**2
    return total, count, observed, (observed - expected) / (1 - expected)


def check_value(actual, expected, name):
    if not isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12):
        raise ValueError(f"{name}: expected {expected}, calculated {actual}")


def difference(result):
    repeat = result["repeat"]
    paraphrase = result["paraphrase"]
    delta = (paraphrase["equivalent_rate"] - repeat["equivalent_rate"]) * 100
    lower = (paraphrase["min_rate"] - repeat["max_rate"]) * 100
    upper = (paraphrase["max_rate"] - repeat["min_rate"]) * 100
    check_value(delta, result["paraphrase_minus_repeat_pp"], "Paraphrase minus repeat")
    check_value(lower, result["uncertainty_bounds_pp"][0], "Lower uncertainty bound")
    check_value(upper, result["uncertainty_bounds_pp"][1], "Upper uncertainty bound")
    return delta


def main():
    agreement = json.loads((ROOT / "agreement.json").read_text())
    full = json.loads((ROOT / "summary.json").read_text())
    for stage, result in agreement["stages"].items():
        metrics = agreement_metrics(result["confusion"])
        for key, value in zip(("n", "agreement_count", "agreement", "cohens_kappa"), metrics):
            check_value(value, result[key], f"{stage}, {key}")
        n, count, observed, kappa = metrics
        print(f"{stage}: {count:,}/{n:,} ({observed:.1%}), kappa = {kappa:.3f}")

    round3 = agreement["stages"]["Round 3, full set"]
    check_value(full["n_pairs"], round3["n"], "Full-set pair count")
    n_flagged = full["n_flagged"]
    if not round3["n"] - round3["agreement_count"] <= n_flagged <= round3["n"]:
        raise ValueError("Round 3 flagged count must include all disagreements")
    batches = agreement["round_3_batches_per_reviewer"]
    print(f"Round 3 review sessions: {2 * batches} ({batches} per reviewer)")
    print(f"Round 3 flagged pairs: {n_flagged}")

    for title, summary in (("All eligible pairs", full), ("Correct reference only", full["correct_reference_subset"])):
        print(f"\n{title} · paraphrase minus repeat, percentage points")
        print("Source model      Original     GPT     Opus")
        for model in summary["experiment_original"]:
            values = [difference(summary[source][model]) for source in SOURCES]
            print(f"{model:17} {values[0]:+7.1f} {values[1]:+8.1f} {values[2]:+8.1f}")

    for trial, n_matched in agreement["deberta_match_counts"].items():
        n_reviewed = agreement["stages"][trial]["n"]
        print(f"DeBERTa match against {trial} labels: {n_matched}/{n_reviewed}")


if __name__ == "__main__":
    main()
