"""Bounded, just-in-time context for hardware search agents.

The store keeps references and hashes in memory.  Agents receive a small
packet selected for the next action and load file contents only through this
store.  The store does not let a context packet silently include files outside
the experiment root.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class ArtifactRef:
    ref_id: str
    path: str
    kind: str
    tags: tuple[str, ...]
    sha256: str
    bytes: int
    priority: int = 0

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["tags"] = list(self.tags)
        return value


@dataclass(frozen=True)
class ContextPacket:
    task_id: str
    objective: str
    contract_digest: str
    budget: dict[str, int]
    state: dict[str, Any]
    references: tuple[ArtifactRef, ...] = field(default_factory=tuple)
    loaded: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": 1,
            "task_id": self.task_id,
            "objective": self.objective,
            "contract_digest": self.contract_digest,
            "budget": dict(self.budget),
            "state": self.state,
            "references": [ref.to_dict() for ref in self.references],
            "loaded": dict(self.loaded),
        }


class ContextStore:
    """An append-only index of evidence references rooted at one directory."""

    def __init__(self, root: Path | str):
        self.root = Path(root).resolve()
        self._refs: dict[str, ArtifactRef] = {}

    def _inside(self, path: Path) -> Path:
        resolved = path.resolve()
        try:
            resolved.relative_to(self.root)
        except ValueError as exc:
            raise ValueError(f"artifact outside context root: {path}") from exc
        if not resolved.is_file():
            raise FileNotFoundError(resolved)
        return resolved

    def register(
        self,
        path: Path | str,
        *,
        kind: str,
        tags: Iterable[str] = (),
        priority: int = 0,
    ) -> ArtifactRef:
        resolved = self._inside(self.root / path if not Path(path).is_absolute() else Path(path))
        data = resolved.read_bytes()
        relative = resolved.relative_to(self.root).as_posix()
        ref_id = _sha256(relative.encode())[:16]
        ref = ArtifactRef(ref_id, relative, kind, tuple(sorted(set(tags))), _sha256(data), len(data), int(priority))
        self._refs[ref_id] = ref
        return ref

    def register_many(self, entries: Iterable[tuple[str, str, Iterable[str]]]) -> list[ArtifactRef]:
        return [self.register(path, kind=kind, tags=tags) for path, kind, tags in entries]

    def query(
        self,
        *,
        tags: Iterable[str] = (),
        kind: str | None = None,
        limit: int = 20,
    ) -> list[ArtifactRef]:
        wanted = set(tags)
        matches = [
            ref
            for ref in self._refs.values()
            if (kind is None or ref.kind == kind) and wanted.issubset(ref.tags)
        ]
        return sorted(matches, key=lambda ref: ref.path)[: max(0, limit)]

    def get(self, ref_id: str) -> ArtifactRef:
        try:
            return self._refs[ref_id]
        except KeyError as exc:
            raise KeyError(f"unknown artifact reference: {ref_id}") from exc

    def load(self, ref_id: str, *, max_bytes: int = 12_000) -> str:
        ref = self.get(ref_id)
        data = (self.root / ref.path).read_bytes()
        if len(data) <= max_bytes:
            return data.decode("utf-8", errors="replace")
        marker = f"\n[truncated bytes={len(data)} sha256={ref.sha256}]"
        marker_bytes = len(marker.encode("utf-8"))
        if marker_bytes >= max_bytes:
            return marker.encode("utf-8")[:max_bytes].decode("utf-8", errors="ignore")
        head_bytes = data[: max(0, max_bytes - marker_bytes)]
        return head_bytes.decode("utf-8", errors="replace") + marker

    def packet(
        self,
        *,
        task_id: str,
        objective: str,
        contract_digest: str,
        refs: Iterable[ArtifactRef],
        budget: dict[str, int],
        state: dict[str, Any] | None = None,
        max_bytes: int = 24_000,
    ) -> ContextPacket:
        selected = tuple(sorted(refs, key=lambda ref: (-ref.priority, ref.path)))
        loaded: dict[str, str] = {}
        remaining = max_bytes
        for ref in selected:
            if remaining <= 0:
                break
            text = self.load(ref.ref_id, max_bytes=remaining)
            encoded = text.encode("utf-8")
            if len(encoded) > remaining:
                text = encoded[:remaining].decode("utf-8", errors="ignore")
            loaded[ref.ref_id] = text
            remaining -= len(text.encode("utf-8"))
        return ContextPacket(
            task_id=task_id,
            objective=objective,
            contract_digest=contract_digest,
            budget=dict(budget),
            state=dict(state or {}),
            references=selected,
            loaded=loaded,
        )

    def manifest(self) -> dict[str, Any]:
        return {"schema": 1, "root": str(self.root), "artifacts": [ref.to_dict() for ref in self._refs.values()]}

    def write_manifest(self, path: Path | str) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.manifest(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
