"""The community registry document lists exactly the references registered in code.

The table in `docs/community-registry.md` is hand-written prose about the
`REFERENCES` mapping in `math_trace.reference_check.registry`. This test pins
the names so the document cannot drift from the registry.
"""

from math_trace.constants import REPO_ROOT
from math_trace.reference_check import REFERENCES

REGISTRY_DOC = REPO_ROOT / "docs" / "community-registry.md"


def _table_reference_names(text: str) -> set[str]:
    """First cell of each body row of the markdown table."""
    rows = [line for line in text.splitlines() if line.startswith("|")]
    body = [row for row in rows if "---" not in row][1:]  # drop the header row
    return {row.split("|")[1].strip() for row in body}


def test_the_community_registry_lists_exactly_the_registered_references() -> None:
    names = _table_reference_names(REGISTRY_DOC.read_text(encoding="utf-8"))
    assert names == set(REFERENCES)
