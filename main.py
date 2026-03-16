"""
Instagram Script Analyzer & Generator
--------------------------------------
1. Paste in Instagram video URLs
2. Each video is scraped for engagement data and transcribed
3. You describe your idea
4. Claude generates a new script using patterns from the analyzed videos
"""

import os
import sys
import tempfile

import anthropic
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.prompt import Prompt
from rich.table import Table

from instagram_scraper import download_audio, get_engagement_data
from script_generator import generate_script
from transcriber import transcribe_audio

load_dotenv()
console = Console()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _engagement_table(video: dict) -> Table:
    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column(style="dim")
    table.add_column(style="bold cyan")

    def fmt(val):
        return f"{val:,}" if isinstance(val, int) else "N/A"

    table.add_row("Likes:", fmt(video.get("likes")))
    table.add_row("Comments:", fmt(video.get("comments")))
    if video.get("views") is not None:
        table.add_row("Views:", fmt(video["views"]))
    return table


def _collect_urls() -> list[str]:
    console.print(
        "\n[bold]Step 1 — Paste Instagram URLs[/bold]\n"
        "[dim]One per line. Press [Enter] on an empty line when done.[/dim]\n"
    )
    urls: list[str] = []
    while True:
        raw = Prompt.ask("[blue]URL[/blue]", default="").strip()
        if not raw:
            if urls:
                break
            console.print("[yellow]Enter at least one URL.[/yellow]")
        else:
            urls.append(raw)
            console.print(f"  [green]✓[/green] {raw}")
    return urls


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    console.print(
        Panel.fit(
            "[bold blue]Instagram Script Analyzer & Generator[/bold blue]\n"
            "[dim]Turn top-performing videos into a script for your next idea[/dim]",
            border_style="blue",
        )
    )

    # ── API key ────────────────────────────────────────────────────────────
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        console.print(
            "\n[red]ANTHROPIC_API_KEY not found.[/red]\n"
            "Copy [bold].env.example[/bold] to [bold].env[/bold] and fill in your key."
        )
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)
    whisper_model = os.getenv("WHISPER_MODEL", "base")

    # ── Collect URLs ───────────────────────────────────────────────────────
    urls = _collect_urls()
    analyzed_videos: list[dict] = []

    # ── Process each video ─────────────────────────────────────────────────
    console.print(f"\n[bold]Processing {len(urls)} video(s)…[/bold]")

    with tempfile.TemporaryDirectory() as tmp_dir:
        for idx, url in enumerate(urls):
            console.rule(f"[bold]Video {idx + 1} / {len(urls)}[/bold]")
            console.print(f"[dim]{url}[/dim]\n")
            video: dict = {"url": url}

            # Engagement data -----------------------------------------------
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
                transient=True,
            ) as prog:
                task = prog.add_task("Fetching engagement data…", total=None)
                try:
                    data = get_engagement_data(url)
                    video.update(data)
                    prog.update(task, description="[green]Engagement data fetched[/green]")
                except Exception as exc:
                    prog.update(task, description=f"[yellow]Skipped (engagement): {exc}[/yellow]")
                    console.print(
                        f"  [yellow]⚠[/yellow] Engagement unavailable: {exc}\n"
                        "  [dim](continuing without it)[/dim]"
                    )

            if "likes" in video:
                console.print(_engagement_table(video))
                console.print()

            # Audio download ------------------------------------------------
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
                transient=True,
            ) as prog:
                task = prog.add_task("Downloading audio…", total=None)
                try:
                    audio_path = download_audio(url, tmp_dir, video_index=idx)
                    prog.update(task, description="[green]Audio downloaded[/green]")
                except Exception as exc:
                    prog.update(task, description=f"[red]Download failed: {exc}[/red]")
                    console.print(f"  [red]✗[/red] Could not download audio: {exc}")
                    video["transcript"] = "Audio download failed — transcript unavailable."
                    analyzed_videos.append(video)
                    continue

            # Transcription -------------------------------------------------
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
                transient=True,
            ) as prog:
                task = prog.add_task(
                    f"Transcribing with Whisper ({whisper_model})…", total=None
                )
                try:
                    transcript = transcribe_audio(audio_path, model_size=whisper_model)
                    video["transcript"] = transcript
                    prog.update(task, description="[green]Transcript ready[/green]")
                except Exception as exc:
                    prog.update(task, description=f"[red]Transcription failed: {exc}[/red]")
                    console.print(f"  [red]✗[/red] Transcription failed: {exc}")
                    video["transcript"] = "Transcription failed — transcript unavailable."

            # Preview -------------------------------------------------------
            transcript = video.get("transcript", "")
            preview = transcript[:160] + ("…" if len(transcript) > 160 else "")
            console.print(f"  [dim]Preview:[/dim] {preview}\n")

            analyzed_videos.append(video)

    # ── User idea ──────────────────────────────────────────────────────────
    console.rule()
    console.print(
        "\n[bold]Step 2 — Your Script Idea[/bold]\n"
        "[dim]Describe your video: topic, audience, goal, tone.[/dim]\n"
    )
    user_idea = Prompt.ask("[blue]My idea[/blue]")

    # ── Generate script ────────────────────────────────────────────────────
    console.rule()
    console.print(
        "\n[bold]Step 3 — Generating Script with Claude[/bold]\n"
        "[dim]Streaming output below…[/dim]\n"
    )

    script = generate_script(analyzed_videos, user_idea, client)

    # ── Save ───────────────────────────────────────────────────────────────
    console.rule()
    save = Prompt.ask("\nSave script to file?", choices=["y", "n"], default="y")
    if save == "y":
        default_name = "generated_script.md"
        filename = Prompt.ask("Filename", default=default_name)
        with open(filename, "w", encoding="utf-8") as fh:
            fh.write(script)
        console.print(f"\n[green]✓[/green] Saved to [bold]{filename}[/bold]")

    console.print("\n[bold green]Done! Your script is ready.[/bold green]\n")


if __name__ == "__main__":
    main()
