"""Run the math-trace FastAPI server."""

from __future__ import annotations

import uvicorn

from math_trace.settings import Settings

from .app import app

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=Settings.from_env().fleet_port,
        reload=True,
    )
