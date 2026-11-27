"""Precision, recall, and F1 for one-to-one schema matches.

A prediction is a true positive when its ``(source_column, target_column)`` pair
is in the ground truth. Extra predictions are false positives. Ground-truth
pairs the provider missed are false negatives.

Empty predictions score precision 0 when the ground truth is non-empty, so a
provider that returns nothing is not treated as perfectly precise. When both
sides are empty, precision, recall, and F1 are 1.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Score:
    true_positives: int
    false_positives: int
    false_negatives: int
    precision: float
    recall: float
    f1: float
    false_positive_pairs: tuple[tuple[str, str], ...]
    false_negative_pairs: tuple[tuple[str, str], ...]

    def as_dict(self) -> dict[str, object]:
        return {
            "true_positives": self.true_positives,
            "false_positives": self.false_positives,
            "false_negatives": self.false_negatives,
            "precision": self.precision,
            "recall": self.recall,
            "f1": self.f1,
            "false_positive_pairs": [list(pair) for pair in self.false_positive_pairs],
            "false_negative_pairs": [list(pair) for pair in self.false_negative_pairs],
        }


def score_matches(
    predicted: set[tuple[str, str]],
    gold: set[tuple[str, str]],
) -> Score:
    true = predicted & gold
    false_positive = predicted - gold
    false_negative = gold - predicted
    tp = len(true)
    fp = len(false_positive)
    fn = len(false_negative)
    precision = _ratio(tp, tp + fp, empty_value=1.0 if fn == 0 else 0.0)
    recall = _ratio(tp, tp + fn, empty_value=1.0 if fp == 0 else 0.0)
    return Score(
        true_positives=tp,
        false_positives=fp,
        false_negatives=fn,
        precision=precision,
        recall=recall,
        f1=_f1(precision, recall),
        false_positive_pairs=tuple(sorted(false_positive)),
        false_negative_pairs=tuple(sorted(false_negative)),
    )


def macro_average(scores: list[Score]) -> Score:
    """Unweighted mean of precision, recall, and F1. Counts are summed."""

    if not scores:
        raise ValueError("macro_average requires at least one score")
    precision = sum(item.precision for item in scores) / len(scores)
    recall = sum(item.recall for item in scores) / len(scores)
    f1 = sum(item.f1 for item in scores) / len(scores)
    return _pooled(scores, precision, recall, f1)


def micro_average(scores: list[Score]) -> Score:
    """Precision, recall, and F1 from pooled true and false counts."""

    if not scores:
        raise ValueError("micro_average requires at least one score")
    tp = sum(item.true_positives for item in scores)
    fp = sum(item.false_positives for item in scores)
    fn = sum(item.false_negatives for item in scores)
    precision = _ratio(tp, tp + fp, empty_value=1.0 if fn == 0 else 0.0)
    recall = _ratio(tp, tp + fn, empty_value=1.0 if fp == 0 else 0.0)
    return _pooled(scores, precision, recall, _f1(precision, recall))


def _pooled(scores: list[Score], precision: float, recall: float, f1: float) -> Score:
    return Score(
        true_positives=sum(item.true_positives for item in scores),
        false_positives=sum(item.false_positives for item in scores),
        false_negatives=sum(item.false_negatives for item in scores),
        precision=precision,
        recall=recall,
        f1=f1,
        false_positive_pairs=tuple(
            pair for item in scores for pair in item.false_positive_pairs
        ),
        false_negative_pairs=tuple(
            pair for item in scores for pair in item.false_negative_pairs
        ),
    )


def _ratio(numerator: int, denominator: int, empty_value: float) -> float:
    if denominator == 0:
        return empty_value
    return numerator / denominator


def _f1(precision: float, recall: float) -> float:
    if precision + recall == 0:
        return 0.0
    return 2 * precision * recall / (precision + recall)
