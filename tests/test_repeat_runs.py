"""The repeated-run report scores saved calls without touching the network."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "benchmarks" / "data" / "sotab_sm_v100"
CACHE = ROOT / "reports" / "sotab_sm_predictions"
sys.path.insert(0, str(ROOT / "benchmarks"))

pytestmark = pytest.mark.skipif(
    not (DATA / "test").is_dir() or not (CACHE / "gemini.json").is_file(),
    reason="SOTAB-SM data and the confidence cache are not present",
)


def test_quota_reset_parses_groq_wait_times() -> None:
    import repeat_runs

    assert repeat_runs.quota_reset_seconds("Please try again in 17m11.616s. Need more tokens") == pytest.approx(1031.616)
    assert repeat_runs.quota_reset_seconds("try again in 1h2m3s") == 3723
    assert repeat_runs.quota_reset_seconds("try again in 4.5s") == 4.5
    assert repeat_runs.quota_reset_seconds("quota exceeded") is None


def _fake_run(run_dir: Path, name: str) -> None:
    cached = json.loads((CACHE / f"{name}.json").read_text(encoding="utf-8"))
    calls = {
        case_id: {
            "case_id": case_id,
            "ok": True,
            "error": None,
            "attempts": 1,
            "attempt_log": [],
            "latency_seconds": 1.5,
            "api_seconds": 1.5,
            "wait_seconds": 0.0,
            "total_seconds": 1.5,
            "raw": None,
            "matches": entry,
            "warnings": [],
        }
        for case_id, entry in cached.items()
    }
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / f"{name}.json").write_text(json.dumps({"provider": name, "model": name, "calls": calls}), encoding="utf-8")


def test_saved_calls_score_the_same_as_the_single_run(tmp_path) -> None:
    import repeat_runs
    import sotab_sm

    pairs = sotab_sm.load_split(DATA, "test")
    tables = sotab_sm.Tables(DATA, "test")
    for name in ("gemini", "groq"):
        _fake_run(tmp_path / "run_01", name)
    scored = repeat_runs.score_run(tmp_path / "run_01", pairs, tables)
    assert scored is not None
    saved = {
        row["method"]: row["test"]
        for row in json.loads((ROOT / "reports" / "sotab_sm.json").read_text(encoding="utf-8"))["rows"]
    }
    for name in ("gemini", "groq", "naive_average"):
        got = scored["scores"][name]
        assert (got["tp"], got["fp"], got["fn"]) == (saved[name]["tp"], saved[name]["fp"], saved[name]["fn"])
    report = repeat_runs.render({1: scored}, 10)
    assert "1 of 10 runs complete" in report
    assert "Mean latency" in report
