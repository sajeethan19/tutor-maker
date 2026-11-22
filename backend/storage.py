from pathlib import Path
from time import sleep
from uuid import uuid4


def replace_text(path: Path, text: str) -> None:
    """Publish complete metadata, retrying transient Windows sharing violations."""
    pending = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    try:
        pending.write_text(text, encoding="utf-8")
        for attempt in range(12):
            try:
                pending.replace(path)
                return
            except PermissionError as error:
                if getattr(error, "winerror", None) not in {5, 32, 33} or attempt == 11:
                    raise
                sleep(min(0.35, 0.025 * 2 ** attempt))
    finally:
        if pending.exists():
            try:
                pending.unlink()
            except PermissionError:
                pass
