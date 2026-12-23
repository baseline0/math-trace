"""JSONL IO for formula records.

## Specification Map

| Rule or Invariant | Authority | Enforcement |
|---|---|---|
| JSONL output is deterministic: one sorted-key JSON object per line, UTF-8, trailing newline | IO contract | `records_to_jsonl`, `write_records_jsonl`; `tests/unit/test_formula_records.py::test_build_records_from_tex_and_roundtrip` |
| `write_records_jsonl` creates parent directories | IO contract | `write_records_jsonl`; `tests/unit/test_formula_records.py::test_build_records_from_tex_and_roundtrip` |
| `read_records_jsonl` ignores blank lines and parses each line via `FormulaRecord.from_dict` | IO contract | `read_records_jsonl`; `tests/unit/test_formula_records.py::test_read_records_jsonl_ignores_blank_lines` |
| A malformed line is refused with its file and line number, never a bare decoder or attribute error | IO contract | `read_records_jsonl`; `tests/unit/test_formula_records.py::test_read_records_jsonl_names_the_file_and_line_of_a_bad_line` |
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

from .models import FormulaRecord


def records_to_jsonl(records: Iterable[FormulaRecord]) -> str:
    """One sorted-key JSON object per record, each line newline-terminated, UTF-8 safe."""
    return "".join(json.dumps(r.to_dict(), sort_keys=True, ensure_ascii=False) + "\n" for r in records)


def write_records_jsonl(records: Iterable[FormulaRecord], output: Path) -> Path:
    """Write the records as JSONL to `output`, creating its parent directory, and return the path."""
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(records_to_jsonl(records), encoding="utf-8")
    return output


def read_records_jsonl(path: Path) -> list[FormulaRecord]:
    """Parse a JSONL file into records, skipping blank lines and naming the file and line of a bad one."""
    records: list[FormulaRecord] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            raw = json.loads(line)
        except json.JSONDecodeError as error:
            raise ValueError(f"{path}:{number}: line is not JSON ({error.msg})") from error
        if not isinstance(raw, dict):
            raise ValueError(f"{path}:{number}: line must be a JSON object, got {type(raw).__name__}")
        try:
            records.append(FormulaRecord.from_dict(raw))
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            raise ValueError(f"{path}:{number}: line is not a formula record ({error})") from error
    return records
