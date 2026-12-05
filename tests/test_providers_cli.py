import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from llmeval import cli
from llmeval.providers import OpenAICompatProvider, ProviderError
from llmeval.providers.gemini import GeminiProvider
from llmeval.providers.http import post_json


class Handler(BaseHTTPRequestHandler):
    fails = 0
    seen: list = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Handler.seen.append((self.path, dict(self.headers), body))
        if Handler.fails > 0:
            Handler.fails -= 1
            self.send_response(503)
            self.end_headers()
            self.wfile.write(b'{"error":"busy"}')
            return
        if "chat/completions" in self.path:
            out = {"choices": [{"message": {"content": "pong"}}],
                   "usage": {"prompt_tokens": 3, "completion_tokens": 1}}
        elif self.path.startswith("/bad"):
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b"nope")
            return
        else:
            out = {"candidates": [{"content": {"parts": [{"text": "think", "thought": True},
                                                         {"text": "gem"}]}}],
                   "usageMetadata": {"promptTokenCount": 5, "candidatesTokenCount": 2}}
        data = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


@pytest.fixture
def server():
    Handler.fails, Handler.seen = 0, []
    srv = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


def test_openai_compat_parses_answer_and_usage(server):
    p = OpenAICompatProvider("m", base_url=server, api_key="k")
    c = p.complete("ping")
    assert c.text == "pong" and (c.input_tokens, c.output_tokens) == (3, 1)
    path, headers, body = Handler.seen[0]
    assert path == "/chat/completions" and headers["Authorization"] == "Bearer k"
    assert body["messages"][0]["content"] == "ping" and body["temperature"] == 0.0


def test_retry_on_503_then_success_and_no_retry_on_400(server, monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    Handler.fails = 2
    assert post_json(f"{server}/x", {}, {}, retries=3) == {
        "candidates": [{"content": {"parts": [{"text": "think", "thought": True}, {"text": "gem"}]}}],
        "usageMetadata": {"promptTokenCount": 5, "candidatesTokenCount": 2}}
    assert len(Handler.seen) == 3
    Handler.seen.clear()
    with pytest.raises(ProviderError, match="HTTP 400"):
        post_json(f"{server}/bad", {}, {}, retries=3)
    assert len(Handler.seen) == 1


def test_gives_up_after_retries(server, monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    Handler.fails = 99
    with pytest.raises(ProviderError, match="gave up"):
        post_json(f"{server}/x", {}, {}, retries=2)


def test_gemini_requires_key_and_skips_thought_parts(monkeypatch, server):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ProviderError, match="GOOGLE_API_KEY"):
        GeminiProvider("gemini-x")
    monkeypatch.setattr("llmeval.providers.gemini.ENDPOINT", server + "/models/{model}:generate")
    p = GeminiProvider("gemini-x", min_interval=0, api_key="secret")
    c = p.complete("hi")
    assert c.text == "gem" and c.input_tokens == 5
    assert {k.lower(): v for k, v in Handler.seen[0][1].items()}["x-goog-api-key"] == "secret"


def test_cli_run_compare_report_end_to_end(server, tmp_path, capsys):
    suite = tmp_path / "s.yaml"
    suite.write_text("name: t\nscorer: contains\ncases:\n"
                     + "".join(f"  - {{id: c{i}, vars: {{q: x{i}}}, expect: pong}}\n" for i in range(6)))
    prompt = tmp_path / "p.txt"
    prompt.write_text("Say pong. {{q}}")
    common = ["--db", str(tmp_path / "r.db"), "run", "--suite", str(suite), "--prompt", str(prompt),
              "--provider", "openai-compat", "--model", "m", "--base-url", server,
              "--cache-dir", str(tmp_path / "c"), "--recordings", ""]
    assert cli.main(common + ["--label", "a"]) == 0
    calls = len(Handler.seen)
    assert cli.main(common + ["--label", "b"]) == 0
    assert len(Handler.seen) == calls  # second run came from the cache
    assert cli.main(["--db", str(tmp_path / "r.db"), "compare", "a", "b"]) == 0
    out = tmp_path / "rep.html"
    assert cli.main(["--db", str(tmp_path / "r.db"), "report", "--run", "a", "--run", "b",
                     "--compare", "a:b", "--out", str(out)]) == 0
    html = out.read_text()
    assert "no significant change" in html and "<script" not in html and "http://" not in html
    assert cli.main(["--db", str(tmp_path / "r.db"), "list"]) == 0
    assert cli.main(["--db", str(tmp_path / "r.db"), "compare", "a", "zzz"]) == 2


def test_cli_replay_without_recording_fails_cleanly(tmp_path):
    suite = tmp_path / "s.yaml"
    suite.write_text("name: t\nscorer: exact\ncases:\n  - {id: c, vars: {q: x}, expect: y}\n")
    prompt = tmp_path / "p.txt"
    prompt.write_text("{{q}}")
    code = cli.main(["--db", str(tmp_path / "r.db"), "run", "--suite", str(suite), "--prompt",
                     str(prompt), "--model", "m", "--label", "x", "--replay", "--cache-dir",
                     str(tmp_path / "c"), "--recordings", ""])
    assert code == 1  # the case errored (no recording), and errors fail the run


def test_load_dotenv_sets_missing_and_keeps_existing(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("# comment\nLLMEVAL_A=one\nLLMEVAL_B='two'\nLLMEVAL_C=\nBAD LINE\n")
    monkeypatch.setenv("LLMEVAL_A", "kept")
    monkeypatch.delenv("LLMEVAL_B", raising=False)
    monkeypatch.delenv("LLMEVAL_C", raising=False)
    cli.load_dotenv(env)
    import os
    assert os.environ["LLMEVAL_A"] == "kept" and os.environ["LLMEVAL_B"] == "two"
    assert "LLMEVAL_C" not in os.environ
    monkeypatch.delenv("LLMEVAL_B")
