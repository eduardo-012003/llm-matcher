"""The naive ensemble keeps a pair only when both models agree and the mean confidence clears the threshold."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks"))

import sotab_sm


def test_average_keeps_an_agreed_pair_above_the_threshold() -> None:
    gemini = {("1", "4"): 0.9, ("2", "2"): 0.4}
    groq = {("1", "4"): 0.7, ("2", "2"): 0.5, ("0", "0"): 0.99}
    assert sotab_sm.average_agreed(gemini, groq, 0.5) == {("1", "4")}


def test_average_rejects_a_mean_equal_to_the_threshold() -> None:
    assert sotab_sm.average_agreed({("1", "1"): 0.5}, {("1", "1"): 0.5}, 0.5) == set()


def test_old_cache_entries_without_confidence_are_missing() -> None:
    assert sotab_sm._cached_confidences([["0", "1"], ["2", "2"]]) is None


def test_confidence_cache_entries_round_trip() -> None:
    parsed = sotab_sm._cached_confidences(
        [{"source": "0", "target": "1", "confidence": 0.8}]
    )
    assert parsed == {("0", "1"): 0.8}
