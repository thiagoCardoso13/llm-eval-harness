import pytest

from llmeval.scorers import constraints, extract_json, json_fields, last_number, numeric, score


def test_extract_json_plain_fenced_and_embedded():
    assert extract_json('{"a": 1}') == {"a": 1}
    assert extract_json('```json\n{"a": 2}\n```') == {"a": 2}
    assert extract_json('Sure! Here it is: {"a": {"b": 3}} hope it helps') == {"a": {"b": 3}}
    with pytest.raises(ValueError):
        extract_json("no json here")


def test_last_number_handles_commas_and_text():
    assert last_number("The answer is 1,250.50 dollars") == 1250.5
    assert last_number("3 apples + 4 = 7") == 7
    assert last_number("none") is None
    assert last_number("-12") == -12


def test_numeric_tolerance_and_missing():
    assert numeric("so 42", 42, {}).passed
    assert not numeric("so 43", 42, {}).passed
    assert numeric("3.14", 3.1416, {"tolerance": 0.01}).passed
    assert not numeric("no digits", 5, {}).passed


def test_json_fields_partial_credit_and_case_insensitive():
    s = json_fields('{"category": "Billing", "urgency": "low"}',
                    {"category": "billing", "urgency": "high"}, {})
    assert s.value == 0.5 and not s.passed
    assert s.details["wrong"]["urgency"] == {"expected": "high", "got": "low"}
    assert json_fields('{"category": "BILLING"}', {"category": "billing"}, {}).passed
    assert json_fields("oops", {"a": 1}, {}).value == 0.0


def test_constraints():
    ok = constraints("hello there friend", [{"check": "exact_words", "value": 3},
                                            {"check": "lowercase"}], {})
    assert ok.passed and ok.value == 1.0
    bad = constraints("Hello, there", [{"check": "lowercase"}, {"check": "no_commas"},
                                       {"check": "contains", "value": "there"}], {})
    assert bad.value == pytest.approx(1 / 3)
    assert bad.details["failed"] == ["lowercase", "no_commas"]
    assert constraints("- a\n- b", [{"check": "bullets", "value": 2}], {}).passed
    assert constraints('{"x":1}', [{"check": "json_keys", "value": ["x"]}], {}).passed
    with pytest.raises(ValueError):
        constraints("x", [{"check": "nope"}], {})


def test_contains_and_regex_and_exact():
    assert score("Paris is the capital", ["paris", "capital"], {"type": "contains"}).passed
    assert score("Paris", ["paris", "lyon"], {"type": "contains"}).value == 0.5
    assert score("order #1234", r"#\d{4}", {"type": "regex"}).passed
    assert score("  Yes ", "yes", {"type": "exact"}).passed


def test_judge_parses_clamps_and_needs_a_judge():
    judge = lambda p: '{"score": 5, "reason": "good"}'  # noqa: E731
    s = score("ans", "be good", {"type": "llm_judge"}, judge=judge, task="t")
    assert s.passed and s.value == 1.0
    low = score("ans", "r", {"type": "llm_judge", "pass_at": 4}, judge=lambda p: '{"score": 3}')
    assert not low.passed and low.value == 0.5
    wild = score("ans", "r", {"type": "llm_judge"}, judge=lambda p: '{"score": 99}')
    assert wild.value == 1.0
    garbage = score("ans", "r", {"type": "llm_judge"}, judge=lambda p: "I refuse")
    assert not garbage.passed and "error" in garbage.details
    with pytest.raises(RuntimeError):
        score("ans", "r", {"type": "llm_judge"}, judge=None)
