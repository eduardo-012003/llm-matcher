"""Metric definitions, including the empty-prediction cases."""

import pytest

from schema_matching_tool.metrics import macro_average, micro_average, score_matches


def test_perfect_match() -> None:
    gold = {("a.id", "b.id"), ("a.name", "b.full_name")}
    score = score_matches(set(gold), gold)
    assert score.true_positives == 2
    assert score.false_positives == 0
    assert score.false_negatives == 0
    assert score.precision == 1
    assert score.recall == 1
    assert score.f1 == 1


def test_partial_match_counts() -> None:
    gold = {("a.id", "b.id"), ("a.name", "b.full_name"), ("a.email", "b.email")}
    predicted = {("a.id", "b.id"), ("a.name", "b.phone")}
    score = score_matches(predicted, gold)
    assert score.true_positives == 1
    assert score.false_positives == 1
    assert score.false_negatives == 2
    assert score.precision == pytest.approx(0.5)
    assert score.recall == pytest.approx(1 / 3)
    assert score.f1 == pytest.approx(2 * 0.5 * (1 / 3) / (0.5 + 1 / 3))
    assert score.false_positive_pairs == (("a.name", "b.phone"),)
    assert ("a.email", "b.email") in score.false_negative_pairs


def test_empty_prediction_is_not_perfect_precision() -> None:
    score = score_matches(set(), {("a.id", "b.id")})
    assert score.precision == 0
    assert score.recall == 0
    assert score.f1 == 0


def test_both_empty_is_perfect() -> None:
    score = score_matches(set(), set())
    assert (score.precision, score.recall, score.f1) == (1, 1, 1)


def test_macro_f1_is_the_unweighted_mean_of_f1() -> None:
    perfect = score_matches({("a.id", "b.id")}, {("a.id", "b.id")})
    half = score_matches({("a.id", "b.id"), ("a.extra", "b.extra")}, {("a.id", "b.id")})
    macro = macro_average([perfect, half])
    assert half.f1 == pytest.approx(2 / 3)
    assert macro.f1 == pytest.approx((perfect.f1 + half.f1) / 2)


def test_micro_pools_counts_and_macro_averages_ratios() -> None:
    first = score_matches({("a.id", "b.id")}, {("a.id", "b.id")})
    second = score_matches(set(), {("c.id", "d.id"), ("c.name", "d.name")})
    micro = micro_average([first, second])
    macro = macro_average([first, second])
    assert micro.true_positives == 1
    assert micro.false_negatives == 2
    assert micro.precision == 1
    assert micro.recall == pytest.approx(1 / 3)
    assert macro.precision == pytest.approx(0.5)
    assert macro.recall == pytest.approx(0.5)
