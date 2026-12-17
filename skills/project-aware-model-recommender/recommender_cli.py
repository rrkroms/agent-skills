"""Convenience entry point for direct execution from any working directory."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from recommender.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
