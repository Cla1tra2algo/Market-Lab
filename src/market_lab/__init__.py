"""Market Lab package entry points."""

__all__ = ["main"]
__version__ = "0.1.6"


def main() -> None:
    """Launch the terminal application (kept lazy so imports remain safe)."""
    from .desktop import main as desktop_main
    desktop_main()
