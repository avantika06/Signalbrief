from __future__ import annotations

import json

import typer

from app.agents.graph import build_graph
from app.core.logging import configure_logging
from app.core.models import AgentState
from app.kb.ingest import ingest_kb

app = typer.Typer(help="SignalBrief local agent CLI.")


@app.command()
def run(query: str) -> None:
    """Run the SignalBrief graph for a single query."""
    configure_logging()
    graph = build_graph()
    initial_state = AgentState(user_query=query)
    result = graph.invoke(initial_state.model_dump())
    typer.echo(json.dumps(result, indent=2))


@app.command()
def healthcheck() -> None:
    """Basic CLI check that the package imports cleanly."""
    configure_logging()
    typer.echo("SignalBrief CLI is ready.")


@app.command("ingest-kb")
def ingest_kb_command() -> None:
    """Embed and ingest KB chunks into Chroma."""
    configure_logging()
    result = ingest_kb()
    typer.echo(json.dumps(result, indent=2))


if __name__ == "__main__":
    app()
