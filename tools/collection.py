"""Capture or verify the final monitoring collection without sending HTTP."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from dice_viewer.monitoring.collection import main


if __name__ == "__main__":
    raise SystemExit(main())
