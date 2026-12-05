"""SQLite store for runs and per-case results."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .models import CaseResult

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  label TEXT NOT NULL,
  suite TEXT NOT NULL,
  prompt_file TEXT NOT NULL,
  prompt_hash TEXT NOT NULL,
  provider TEXT NOT NULL,
  model TEXT NOT NULL,
  params TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS results (
  run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
  case_id TEXT NOT NULL,
  output TEXT NOT NULL,
  score REAL NOT NULL,
  passed INTEGER NOT NULL,
  details TEXT NOT NULL,
  tags TEXT NOT NULL,
  latency_ms INTEGER NOT NULL,
  input_tokens INTEGER,
  output_tokens INTEGER,
  cached INTEGER NOT NULL,
  error TEXT,
  PRIMARY KEY (run_id, case_id)
);
"""


@dataclass(frozen=True)
class RunInfo:
    id: int
    label: str
    suite: str
    prompt_file: str
    prompt_hash: str
    provider: str
    model: str
    params: dict[str, Any]
    created_at: str


class Store:
    def __init__(self, path: str | Path = "llmeval.db"):
        self.db = sqlite3.connect(str(path))
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(SCHEMA)

    def close(self) -> None:
        self.db.close()

    def add_run(self, *, label: str, suite: str, prompt_file: str, prompt_hash: str, provider: str,
                model: str, params: dict[str, Any], results: list[CaseResult]) -> int:
        with self.db:
            cur = self.db.execute(
                "INSERT INTO runs (label, suite, prompt_file, prompt_hash, provider, model, params,"
                " created_at) VALUES (?,?,?,?,?,?,?,?)",
                (label, suite, prompt_file, prompt_hash, provider, model, json.dumps(params),
                 datetime.now(UTC).isoformat(timespec="seconds")))
            run_id = int(cur.lastrowid or 0)
            self.db.executemany(
                "INSERT INTO results VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                [(run_id, r.case_id, r.output, r.score, int(r.passed), json.dumps(r.details),
                  json.dumps(r.tags), r.latency_ms, r.input_tokens, r.output_tokens, int(r.cached),
                  r.error) for r in results])
        return run_id

    def _info(self, row: sqlite3.Row) -> RunInfo:
        return RunInfo(row["id"], row["label"], row["suite"], row["prompt_file"], row["prompt_hash"],
                       row["provider"], row["model"], json.loads(row["params"]), row["created_at"])

    def runs(self) -> list[RunInfo]:
        return [self._info(r) for r in self.db.execute("SELECT * FROM runs ORDER BY id")]

    def find_run(self, ref: str) -> RunInfo:
        """A run by numeric id or by label (the most recent one with that label)."""
        if ref.isdigit():
            row = self.db.execute("SELECT * FROM runs WHERE id = ?", (int(ref),)).fetchone()
        else:
            row = self.db.execute("SELECT * FROM runs WHERE label = ? ORDER BY id DESC LIMIT 1",
                                  (ref,)).fetchone()
        if row is None:
            raise KeyError(f"no run {ref!r}")
        return self._info(row)

    def results(self, run_id: int) -> list[CaseResult]:
        out = []
        for r in self.db.execute("SELECT * FROM results WHERE run_id = ? ORDER BY case_id", (run_id,)):
            out.append(CaseResult(r["case_id"], r["output"], r["score"], bool(r["passed"]),
                                  json.loads(r["details"]), tuple(json.loads(r["tags"])),
                                  r["latency_ms"], r["input_tokens"], r["output_tokens"],
                                  bool(r["cached"]), r["error"]))
        return out
