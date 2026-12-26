"""Typed environment settings for math-trace."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    """Environment-backed configuration for math-trace."""

    typst_strict: bool = False
    github_actions: bool = False
    hermes_bin: str | None = None
    elan_home: Path = Path.home() / ".elan"
    lean_hardness_probe_root: Path | None = None
    fleet_port: int = 8080

    @classmethod
    def from_env(cls) -> Settings:
        """Load settings from process environment variables."""
        elan_raw = os.environ.get("ELAN_HOME")
        probe_raw = os.environ.get("LEAN_HARDNESS_PROBE_ROOT")
        return cls(
            typst_strict=bool(os.environ.get("MATH_TRACE_TYPST_STRICT")),
            github_actions=bool(os.environ.get("GITHUB_ACTIONS")),
            hermes_bin=os.environ.get("HERMES_BIN"),
            elan_home=Path(elan_raw) if elan_raw else Path.home() / ".elan",
            lean_hardness_probe_root=Path(probe_raw).expanduser() if probe_raw else None,
            fleet_port=int(os.environ.get("FLEET_PORT", "8080")),
        )
