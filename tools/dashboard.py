"""Inspect a dashboard package offline without starting the web interface."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from dice_viewer.monitoring.dashboard import main


if __name__ == "__main__":
    raise SystemExit(main())
