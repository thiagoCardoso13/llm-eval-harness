import json

import pytest

from llmeval.cache import CachedProvider, cache_key
from llmeval.providers import MockProvider, ProviderError
from llmeval.runner import run_suite
from llmeval.store import Store
from llmeval.suite import SuiteError, load_suite, prompt_hash, render

SUITE = """
name: demo
scorer: exact
cases:
  - {id: a, vars: {q: "2+2"}, expect: "4", tags: [math]}
  - {id: b, vars: {q: "3+3"}, expect: "6", tags: [math, critical]}
"""


@pytest.fixture
def suite(tmp_path):
    p = tmp_path / "s.yaml"
    p.write_text(SUITE)
    return load_suite(p)


def test_load_suite_and_errors(tmp_path, suite):
    assert [c.id for c in suite.cases] == ["a", "b"] and suite.cases[1].tags == ("math", "critical")
    bad = tmp_path / "bad.yaml"
    bad.write_text("cases:\n  - {id: x, expect: 1}\n")
    with pytest.raises(SuiteError, match="no scorer"):
        load_suite(bad)
    dup = tmp_path / "dup.yaml"
    dup.write_text("scorer: exact\ncases:\n  - {id: x, expect: 1}\n  - {id: x, expect: 2}\n")
    with pytest.raises(SuiteError, match="duplicate"):
        load_suite(dup)


def test_render_fails_loudly_on_missing_variable():
    assert render("Q: {{ q }}", {"q": "hi"}) == "Q: hi"
    with pytest.raises(SuiteError, match="no such variable"):
        render("Q: {{q}} {{z}}", {"q": "hi"})
    assert prompt_hash("a") != prompt_hash("b")


def test_run_suite_scores_and_isolates_provider_errors(suite):
    def script(prompt):
        if "3+3" in prompt:
            raise ProviderError("HTTP 503")
        return "4"

    out = run_suite(suite, "Q: {{q}}", MockProvider(script))
    assert out[0].passed and out[0].case_id == "a"
    assert out[1].error and not out[1].passed  # the failure is recorded, the run goes on


def test_cache_hit_avoids_second_call_and_replay_blocks_misses(suite, tmp_path):
    mock = MockProvider(lambda p: "4")
    cached = CachedProvider(mock, cache_dir=tmp_path / "c", recordings_dir=None)
    first = cached.complete("hello")
    second = cached.complete("hello")
    assert not first.cached and second.cached and mock.calls == 1
    replay = CachedProvider(MockProvider(lambda p: "x"), cache_dir=tmp_path / "c", recordings_dir=None,
                            replay=True)
    assert replay.complete("hello").text == "4"
    with pytest.raises(ProviderError, match="replay mode"):
        replay.complete("never seen")


def test_cache_key_depends_on_model_and_params():
    a, b = MockProvider(lambda p: "", model="m1"), MockProvider(lambda p: "", model="m2")
    c = MockProvider(lambda p: "", model="m1", params={"temperature": 0.7})
    assert len({cache_key(a, "p"), cache_key(b, "p"), cache_key(c, "p")}) == 3


def test_recordings_are_read_before_cache(tmp_path):
    mock = MockProvider(lambda p: "fresh")
    rec = tmp_path / "rec"
    writer = CachedProvider(mock, cache_dir=tmp_path / "c", recordings_dir=None, write_dir=rec)
    writer.complete("q")
    assert len(list(rec.glob("*.json"))) == 1
    reader = CachedProvider(MockProvider(lambda p: "other"), cache_dir=tmp_path / "empty",
                            recordings_dir=rec, replay=True)
    assert reader.complete("q").text == "fresh"
    assert json.loads(next(rec.glob("*.json")).read_text())["model"] == "mock"


def test_store_roundtrip_and_lookup_by_label(suite, tmp_path):
    out = run_suite(suite, "Q: {{q}}", MockProvider(lambda p: "4"))
    store = Store(tmp_path / "t.db")
    rid = store.add_run(label="v1", suite="demo", prompt_file="p.txt", prompt_hash="h",
                        provider="mock", model="mock", params={"temperature": 0}, results=out)
    rid2 = store.add_run(label="v1", suite="demo", prompt_file="p.txt", prompt_hash="h",
                         provider="mock", model="mock", params={}, results=out)
    assert store.find_run("v1").id == rid2 and store.find_run(str(rid)).id == rid
    back = store.results(rid)
    assert [r.case_id for r in back] == ["a", "b"] and back[0].passed and not back[1].passed
    assert back[1].tags == ("math", "critical")
    with pytest.raises(KeyError):
        store.find_run("missing")
