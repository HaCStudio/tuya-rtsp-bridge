"""Timestamp messages shared by the web UI and process logs."""
from datetime import datetime
import sys


def log_line(source: str, message: str) -> str:
    timestamp = datetime.now().astimezone().isoformat(timespec="seconds")
    # Prefix each line so multiline engine/build output remains readable.
    entry = "\n".join(
        f"{timestamp} [{source}] {line}" for line in message.splitlines() or [""]
    )
    print(entry, file=sys.stderr, flush=True)
    return entry
