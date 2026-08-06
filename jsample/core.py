"""Core sampling helpers for JSONL datasets."""

from __future__ import annotations

import json
import random
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class SampleConfig:
    """Settings shared by the sampler and the report formatter."""

    n: int = 500
    seed: int = 42
    label_field: str = "label"
    split: float = 0.0

    def __post_init__(self) -> None:
        if self.n < 0:
            raise ValueError("--n must be zero or greater")
        if not 0.0 <= self.split < 1.0:
            raise ValueError("--split must be at least 0 and below 1")


@dataclass
class SampleResult:
    """Rows kept by the reservoir plus counters for the run."""

    rows: list[dict] = field(default_factory=list)
    seen: int = 0
    skipped: int = 0

    @property
    def kept(self) -> int:
        return len(self.rows)

    def balance(self, label_field: str) -> dict[str, int]:
        counter = Counter(str(row.get(label_field, "<missing>")) for row in self.rows)
        return dict(sorted(counter.items()))


def iter_records(path):
    """Yield ``(lineno, record)`` pairs; record is None when a line is unusable."""
    with Path(path).open("r", encoding="utf-8") as handle:
        for lineno, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                yield lineno, None
                continue
            if isinstance(payload, dict):
                yield lineno, payload
            else:
                yield lineno, None


def sample_file(path, config):
    """Reservoir-sample up to ``config.n`` rows from a JSONL file."""
    rng = random.Random(config.seed)
    result = SampleResult()
    for _, record in iter_records(path):
        if record is None:
            result.skipped += 1
            continue
        result.seen += 1
        if config.n == 0:
            continue
        if len(result.rows) < config.n:
            result.rows.append(record)
            continue
        swap = rng.randrange(result.seen)
        if swap < config.n:
            result.rows[swap] = record
    return result


def split_rows(rows, ratio, seed):
    """Shuffle with ``seed`` and cut a validation slice of ``ratio``."""
    shuffled = list(rows)
    random.Random(seed).shuffle(shuffled)
    cut = int(len(shuffled) * (1.0 - ratio))
    return shuffled[:cut], shuffled[cut:]


def write_jsonl(path, rows):
    """Write rows as sorted-key JSON lines, creating parent directories."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    return target


def format_report(result, config):
    """Render a plain-text summary with a label balance block."""
    lines = [
        f"seen: {result.seen}",
        f"kept: {result.kept}",
        f"skipped: {result.skipped}",
        f"seed: {config.seed}",
    ]
    balance = result.balance(config.label_field)
    if balance:
        lines.append("labels:")
        for label, count in balance.items():
            share = count / result.kept if result.kept else 0.0
            lines.append(f"  {label}: {count} ({share:.1%})")
    return "\n".join(lines)
