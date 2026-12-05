import pytest

from llmeval.compare import bootstrap_ci, compare, mcnemar_exact, wilson
from llmeval.models import CaseResult


def res(cid, passed, tags=(), error=None):
    return CaseResult(cid, "out", 1.0 if passed else 0.0, passed, {}, tuple(tags), error=error)


def test_mcnemar_known_values():
    assert mcnemar_exact(0, 0) == 1.0
    assert mcnemar_exact(5, 5) == 1.0
    # 0 vs 6 discordant pairs: 2 * (1/64) = 0.03125
    assert mcnemar_exact(0, 6) == pytest.approx(0.03125)
    # 1 vs 9: 2 * (1 + 10) / 1024
    assert mcnemar_exact(1, 9) == pytest.approx(22 / 1024)
    assert mcnemar_exact(2, 3) == mcnemar_exact(3, 2)


def test_bootstrap_ci_contains_mean_and_is_seeded():
    diffs = [1.0] * 8 + [0.0] * 22
    lo, hi = bootstrap_ci(diffs)
    assert lo < sum(diffs) / len(diffs) < hi
    assert bootstrap_ci(diffs) == (lo, hi)
    assert bootstrap_ci([]) == (0.0, 0.0)
    assert bootstrap_ci([0.0] * 10) == (0.0, 0.0)


def test_wilson_bounds():
    lo, hi = wilson(8, 10)
    assert 0.4 < lo < 0.8 < hi < 1.0
    assert wilson(0, 0) == (0.0, 0.0)
    assert wilson(10, 10)[1] == 1.0


def test_significant_regression_fails_the_gate():
    a = [res(f"c{i}", True) for i in range(20)]
    b = [res(f"c{i}", i >= 8) for i in range(20)]  # 8 cases broke
    c = compare(a, b)
    assert (c.only_a, c.only_b) == (8, 0)
    assert c.verdict == "regression" and c.gate_failed
    assert c.p_value == pytest.approx(mcnemar_exact(8, 0))
    assert len(c.changes) == 8


def test_small_noise_is_not_a_regression():
    a = [res(f"c{i}", True) for i in range(20)]
    b = [res(f"c{i}", i != 3) for i in range(20)]  # one case flipped
    c = compare(a, b)
    assert c.verdict == "no significant change" and not c.gate_failed


def test_improvement_is_reported_and_passes_the_gate():
    a = [res(f"c{i}", i >= 10) for i in range(20)]
    b = [res(f"c{i}", True) for i in range(20)]
    c = compare(a, b)
    assert c.verdict == "improvement" and not c.gate_failed


def test_one_critical_case_is_enough():
    a = [res("c0", True, ["critical"])] + [res(f"c{i}", True) for i in range(1, 20)]
    b = [res("c0", False, ["critical"])] + [res(f"c{i}", True) for i in range(1, 20)]
    c = compare(a, b)
    assert c.verdict == "regression" and c.critical_regressions == ["c0"]


def test_errors_make_the_comparison_invalid_unless_allowed():
    a = [res("c0", True), res("c1", True)]
    b = [res("c0", True), res("c1", False, error="HTTP 503")]
    c = compare(a, b)
    assert c.verdict == "invalid" and c.gate_failed and c.skipped == ["c1"] and c.n == 1
    assert not compare(a, b, allow_errors=True).gate_failed


def test_missing_cases_are_skipped_and_disjoint_runs_raise():
    a = [res("c0", True), res("c1", True)]
    b = [res("c0", True)]
    assert compare(a, b, allow_errors=True).skipped == ["c1"]
    with pytest.raises(ValueError):
        compare([res("x", True)], [res("y", True)])
