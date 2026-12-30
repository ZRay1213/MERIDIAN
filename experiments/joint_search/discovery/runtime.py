"""Small runtime primitives shared by the staged backend and manager.

The runtime deliberately keeps orchestration state on disk.  A candidate can
therefore resume after a tool failure without rerunning earlier stages, and
separate processes can coordinate access to memory-heavy EDA tools.
"""

from __future__ import annotations

from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import time
from typing import Any, Iterator


STAGE_ORDER = {"fast": 0, "physical": 1, "signoff": 2}


def stable_hash(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return hashlib.sha256(payload).hexdigest()


class StageCache:
    """Content-addressed stage records for one candidate directory."""

    def __init__(self, candidate_dir: Path, identity: Any) -> None:
        self.candidate_dir = Path(candidate_dir)
        self.cache_dir = self.candidate_dir / ".stages"
        self.cache_key = stable_hash(identity)

    def _path(self, stage: str) -> Path:
        if stage not in STAGE_ORDER:
            raise ValueError(f"unknown stage {stage!r}")
        return self.cache_dir / f"{stage}.json"

    def load(self, stage: str, *, required: tuple[str, ...] = ()) -> dict[str, Any] | None:
        path = self._path(stage)
        if not path.is_file():
            return None
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        if record.get("cache_key") != self.cache_key:
            return None
        if any(not (self.candidate_dir / item).is_file() for item in required):
            return None
        result = record.get("result")
        return dict(result) if isinstance(result, dict) else None

    def write(
        self,
        stage: str,
        result: dict[str, Any],
        *,
        artifacts: tuple[str, ...] = (),
        elapsed_seconds: float | None = None,
    ) -> None:
        path = self._path(stage)
        path.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "schema": 1,
            "stage": stage,
            "cache_key": self.cache_key,
            "artifacts": list(artifacts),
            "elapsed_seconds": elapsed_seconds,
            "result": result,
        }
        temporary = path.with_suffix(".part")
        temporary.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        temporary.replace(path)


class ResourceScheduler:
    """Cross-process resource leases for memory-heavy physical stages.

    Fast formal stages do not require a lease.  Physical and signoff stages
    acquire one of ``MERIDIAN_BACKEND_SLOTS`` file locks.  The default is one
    slot because a single UTM guest cannot safely run multiple full P&R jobs.
    """

    def __init__(self, root: Path, *, slots: int | None = None, timeout: float = 3600.0) -> None:
        self.root = Path(root)
        value = slots if slots is not None else int(os.environ.get("MERIDIAN_BACKEND_SLOTS", "1"))
        if value < 1:
            raise ValueError("resource slots must be positive")
        self.slots = value
        self.timeout = float(timeout)

    @contextmanager
    def lease(self, stage: str) -> Iterator[dict[str, Any]]:
        if stage == "fast":
            yield {"stage": stage, "slot": None}
            return
        if stage not in ("physical", "signoff"):
            raise ValueError(f"unknown resource stage {stage!r}")

        lock_dir = self.root / ".resources"
        lock_dir.mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + self.timeout
        handle = None
        slot = None
        while handle is None:
            for index in range(self.slots):
                candidate = (lock_dir / f"eda-{index}.lock").open("a+")
                try:
                    fcntl.flock(candidate.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    candidate.close()
                    continue
                handle = candidate
                slot = index
                break
            if handle is None:
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"timed out waiting for EDA resource stage={stage}")
                time.sleep(0.2)
        try:
            handle.seek(0)
            handle.truncate(0)
            handle.write(json.dumps({"pid": os.getpid(), "stage": stage, "started": time.time()}) + "\n")
            handle.flush()
            yield {"stage": stage, "slot": slot}
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
            handle.close()
