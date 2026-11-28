"""Characterization tests for arXiv source-archive resolution.

WorkItem: WI-RM-MATH-TRACE-COVERAGE-EXTRACTOR. These tests pin the *current*
behaviour of ``download_and_extract_equations`` for multi-file TeX sources,
nested directory entries, and corrupted archives. They are hermetic: every
archive is built in memory and the HTTP download is mocked.
"""

from __future__ import annotations

import io
import tarfile
import tempfile
from pathlib import Path
from unittest import mock

import pytest

from math_trace.arxiv_extractor import download_and_extract_equations


def _archive(files: dict[str, str]) -> bytes:
    """Build an in-memory gzipped source archive from a name -> TeX mapping."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for name, content in files.items():
            payload = content.encode("utf-8")
            info = tarfile.TarInfo(name=name)
            info.size = len(payload)
            tar.addfile(info, io.BytesIO(payload))
    return buffer.getvalue()


def _extract(archive: bytes) -> tuple[str, list]:
    """Run extraction against a mocked arXiv download; no network is used."""
    with mock.patch("math_trace.arxiv_extractor.requests.get") as get:
        response = mock.Mock()
        response.content = archive
        get.return_value = response
        return download_and_extract_equations("2610.23820")


def test_largest_top_level_tex_file_wins_when_archive_has_multiple_files() -> None:
    """With several top-level .tex files, the largest one supplies text and equations."""
    archive = _archive(
        {
            "main.tex": "\\documentclass{article}\n% main-marker\n\\[ \\int_0^1 x^2\\,dx = 1/3 \\]\n",
            "notes.tex": "% secondary-marker\n\\[ y = 2 + 2 \\]\n",
        }
    )

    tex, equations = _extract(archive)

    assert "main-marker" in tex
    assert "secondary-marker" not in tex
    assert any("x^2" in eq.latex for eq in equations)
    assert not any("y = 2 + 2" in eq.latex for eq in equations)


def test_nested_directory_entries_do_not_override_top_level_main() -> None:
    """Nested files unpack safely but are not resolved through \\input: only top-level .tex is scanned."""
    archive = _archive(
        {
            "main.tex": "% main-marker\n\\input{chapters/appendix}\n\\[ a = 1 + 1 \\]\n",
            "chapters/appendix.tex": "% appendix-marker\n\\[ z = 9 + 9 \\]\n",
            "chapters/README.md": "not TeX",
        }
    )

    tex, equations = _extract(archive)

    assert "main-marker" in tex
    assert "appendix-marker" not in tex
    assert not any("z = 9 + 9" in eq.latex for eq in equations)


def test_archive_with_only_nested_tex_is_reported_as_having_no_tex_files() -> None:
    """Current behaviour: .tex files below the archive root are not discovered."""
    archive = _archive({"paper/section.tex": "% nested-only\n\\[ q = 3 + 3 \\]\n"})

    with pytest.raises(FileNotFoundError, match=r"No \.tex files"):
        _extract(archive)


def test_truncated_gzip_archive_raises_eof_error() -> None:
    """A truncated gzip stream fails during decompression, before any equations are produced."""
    with tempfile.TemporaryDirectory() as tmpdir:
        valid = _archive({"main.tex": "% marker\n\\[ b = 4 + 4 \\]\n"})
        truncated = Path(tmpdir) / "truncated.tar.gz"
        truncated.write_bytes(valid[: len(valid) // 2])

        with pytest.raises(EOFError):
            _extract(truncated.read_bytes())


def test_non_gzip_payload_raises_tar_read_error() -> None:
    """Arbitrary bytes in place of an arXiv tarball are refused."""
    with pytest.raises(tarfile.TarError):
        _extract(b"this is not a tar archive\x00\x01\x02")
