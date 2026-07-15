"""Typer CLI entry point — dual CLI/TUI interface."""

from __future__ import annotations

import time
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from ambient.generator import generate as _generate
from ambient.player import play as blocking_play, save
from ambient import store

app = typer.Typer(
    name="ambient",
    help="Generate ambient audio from text prompts using AI.",
    invoke_without_command=True,
)
console = Console()


@app.callback()
def main(ctx: typer.Context) -> None:
    """Launch the TUI or show help."""
    if ctx.invoked_subcommand is None:
        from ambient.tui import AmbientTUI
        app = AmbientTUI()
        app.run()


@app.command()
def generate(
    prompt: list[str] = typer.Argument(..., help="Text prompt for the ambient sound"),
    duration: int = typer.Option(30, "--duration", "-d", help="Duration in seconds"),
    output: str = typer.Option(None, "--output", "-o", help="Save WAV to this path"),
    device: str = typer.Option("auto", "--device", help="Compute device"),
) -> None:
    """Generate ambient audio from a text prompt (CLI mode)."""
    full_prompt = " ".join(prompt)
    console.print(f'[bold cyan]Prompt:[/bold cyan] "{full_prompt}"')
    console.print(f"[bold cyan]Duration:[/bold cyan] {duration}s")

    sample_rate, audio = _generate(
        full_prompt,
        duration=duration,
        device=device,
        progress_callback=lambda msg: console.print(f"  [dim]{msg}[/dim]"),
    )

    cache_path = Path.home() / ".cache" / "prompt-ambient" / f"{int(time.time())}.wav"
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    save(audio, sample_rate, str(cache_path))
    console.print(f"[green]Saved:[/green] {cache_path}")

    store.add_history(
        prompt=full_prompt,
        duration=duration,
        file_path=str(cache_path),
        duration_sec=len(audio) / sample_rate,
    )

    if output:
        save(audio, sample_rate, output)
        console.print(f"[green]Also saved:[/green] {output}")

    console.print("[bold green]Playing...[/bold green]")
    blocking_play(audio, sample_rate)
    console.print("[bold green]Done![/bold green]")


@app.command()
def play(
    path: str = typer.Argument(..., help="WAV file path or history entry number"),
) -> None:
    """Play a previously generated audio file."""
    if Path(path).exists():
        import soundfile as sf
        audio, sr = sf.read(path)
    else:
        history = store.get_history(100)
        idx = int(path) - 1 if path.isdigit() else 0
        if idx < 0 or idx >= len(history):
            console.print("[red]Entry not found[/red]")
            raise typer.Exit(1)
        entry = history[idx]
        audio_path = entry["file_path"]
        if not Path(audio_path).exists():
            console.print(f"[red]File not found: {audio_path}[/red]")
            raise typer.Exit(1)
        import soundfile as sf
        audio, sr = sf.read(audio_path)

    console.print(f"[green]Playing...[/green] ({len(audio) / sr:.1f}s)")
    blocking_play(audio, sr)


@app.command(name="list")
def list_(
    limit: int = typer.Option(20, "--limit", "-l", help="Number of entries"),
) -> None:
    """List generation history."""
    history = store.get_history(limit)
    if not history:
        console.print("[dim]No history yet. Run 'ambient generate \"prompt\"' first.[/dim]")
        return

    table = Table(title=f"History (last {len(history)})")
    table.add_column("#", style="dim")
    table.add_column("Prompt", style="cyan")
    table.add_column("Duration")
    table.add_column("Created", style="dim")
    table.add_column("Favorite", style="yellow")

    for i, entry in enumerate(history, 1):
        dur = entry.get("duration_sec", 0)
        fav = "★" if entry.get("favorite") else ""
        created = entry.get("created", "")[:10]
        prompt = entry["prompt"][:50] + ("..." if len(entry["prompt"]) > 50 else "")
        table.add_row(str(i), prompt, f"{dur:.1f}s", created, fav)

    console.print(table)


@app.command()
def library(
    action: str = typer.Argument("list", help="Action: list, add, remove"),
    prompt: list[str] = typer.Option([], "--prompt", "-p", help="Prompt text (for add)"),
    duration: int = typer.Option(30, "--duration", "-d", help="Duration (for add)"),
    entry_id: str = typer.Option("", "--id", help="Entry ID (for remove)"),
) -> None:
    """Manage saved prompt library."""
    if action == "list":
        items = store.get_library()
        if not items:
            console.print("[dim]Library is empty. Favorite entries from history to add them.[/dim]")
            return
        table = Table(title="Library")
        table.add_column("Prompt", style="cyan")
        table.add_column("Duration")
        table.add_column("Created", style="dim")
        for item in items:
            created = item.get("created", "")[:10]
            table.add_row(item["prompt"][:60], f"{item.get('duration', 30)}s", created)
        console.print(table)

    elif action == "add":
        full = " ".join(prompt)
        if not full:
            console.print("[red]--prompt is required for add[/red]")
            raise typer.Exit(1)
        entry = store.add_to_library(full, duration)
        console.print(f"[green]Added:[/green] {entry['prompt'][:60]}")

    elif action == "remove":
        if not entry_id:
            console.print("[red]--id is required for remove[/red]")
            raise typer.Exit(1)
        if store.remove_from_library(entry_id):
            console.print(f"[green]Removed {entry_id[:8]}[/green]")
        else:
            console.print("[red]Entry not found[/red]")
