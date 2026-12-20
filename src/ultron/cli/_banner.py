"""Startup banner - ORBI wordmark + tagline."""

from __future__ import annotations

# Stored as plain text so the glyphs do not collide with Rich markup.

_WORDMARK = (
    "  ___  ____  ____ ___ ",
    " / _ \\|  _ \\| __ )_ _|",
    "| | | | |_) |  _ \\| | ",
    "| |_| |  _ <| |_) | | ",
    " \\___/|_| \\_\\____/___|",
)

_TAGLINE = "Tu IA personal, en tu computadora"


def print_banner(quiet: bool = False) -> None:
    """Print the ORBI startup banner. No-op when quiet."""
    if quiet:
        return
    try:
        from rich.console import Console

        console = Console()
        for line in _WORDMARK:
            console.print(line, style="bold bright_blue", highlight=False, markup=False)
        console.print(f"      {_TAGLINE}", style="cyan", highlight=False, markup=False)
        console.print()
    except ImportError:
        for line in _WORDMARK:
            print(line)
        print(f"      {_TAGLINE}")
        print()
