"""Scaffold a new math-trace reference from the sidorenko-turan template."""

import shutil
from pathlib import Path

import typer

TEMPLATE = Path("examples/sidorenko-turan")
app = typer.Typer(add_completion=False, help="Scaffold a new math-trace reference.")


@app.command()
def main(name: str = typer.Option(..., "--name"), out: str = typer.Option(..., "--out")) -> None:
    if not out:
        out = "examples"
    src = TEMPLATE
    dst = Path(out) / name
    if out == "examples":
        pass
    if not src.exists():
        typer.echo("template missing", err=True)
        raise typer.Exit(code=1)
    if dst.exists():
        typer.echo(f"{dst} exists", err=True)
        raise typer.Exit(code=1)
    shutil.copytree(src, dst)
    for p in dst.rglob("*.json"):
        try:
            text = p.read_text()
            p.write_text(text.replace("sidorenko-turan", name))
        except Exception:
            pass
    typer.echo(f"scaffolded {dst}")


if __name__ == "__main__":
    app()
