import datetime
import json
import logging
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, TextIO

from src.config import settings

logger = logging.getLogger(__name__)


def _new_id() -> str:
    return uuid.uuid4().hex[:8]


def _clip(value: Any) -> Any:
    limit = settings.TRACE_MAX_FIELD_CHARS
    if isinstance(value, str):
        if len(value) > limit:
            return f"{value[:limit]}...[cut, {len(value)} chars in total]"
        return value
    if isinstance(value, dict):
        return {key: _clip(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clip(item) for item in value]
    return value


class Tracer:
    def __init__(
        self,
        file: TextIO | None,
        role: str,
        parent_run_id: str | None = None,
        depth: int = 0,
    ):
        self._file = file
        self.role = role
        self.run_id = _new_id()
        self.parent_run_id = parent_run_id
        self.depth = depth

    def child(self, role: str) -> "Tracer":
        return Tracer(self._file, role, self.run_id, self.depth + 1)

    def emit(self, event: str, **data: Any) -> None:
        if self._file is None:
            return

        record = {
            "ts": datetime.datetime.now().isoformat(timespec="milliseconds"),
            "run_id": self.run_id,
            "parent_run_id": self.parent_run_id,
            "depth": self.depth,
            "role": self.role,
            "event": event,
            **_clip(data),
        }
        self._file.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
        self._file.flush()


@asynccontextmanager
async def trace_writer():
    if not settings.TRACE_LOG_ENABLED:
        yield Tracer(None, "session")
        return

    directory = Path(settings.TRACE_LOG_PATH).resolve()
    directory.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    path = directory / f"{timestamp}.jsonl"

    with open(path, "x", encoding="utf-8") as file:
        logger.info("Trace log started: %s", path)
        yield Tracer(file, "session")