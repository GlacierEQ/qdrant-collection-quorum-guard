"""Collection Quorum Guard — independent reference implementation.

Models read/write admission from replica health and applied-index freshness.
Writes require declared quorum. Degraded reads are explicit and bounded by
staleness; they never silently inherit write authority.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from enum import Enum
from typing import Any, Iterable


class Decision(str, Enum):
    ALLOW = "ALLOW"
    REFUSE = "REFUSE"


class Operation(str, Enum):
    READ = "read"
    WRITE = "write"


def _digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class ReplicaState:
    replica_id: str
    healthy: bool
    applied_index: int


@dataclass(frozen=True)
class QuorumPolicy:
    read_quorum: int
    write_quorum: int
    max_degraded_staleness_ops: int = 0

    def validate(self) -> None:
        if self.read_quorum <= 0 or self.write_quorum <= 0:
            raise ValueError("quorum_non_positive")
        if self.max_degraded_staleness_ops < 0:
            raise ValueError("staleness_negative")


@dataclass(frozen=True)
class CollectionRequest:
    collection_id: str
    operation: Operation
    allow_degraded_read: bool = False


@dataclass(frozen=True)
class QuorumReceipt:
    decision: Decision
    reasons: tuple[str, ...]
    participants: tuple[str, ...]
    healthy_replicas: int
    freshest_index: int
    stalest_participant_index: int | None
    degraded: bool
    digest: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "decision": self.decision.value,
            "reasons": list(self.reasons),
            "participants": list(self.participants),
            "healthy_replicas": self.healthy_replicas,
            "freshest_index": self.freshest_index,
            "stalest_participant_index": self.stalest_participant_index,
            "degraded": self.degraded,
            "digest": self.digest,
        }


class CollectionQuorumGuard:
    def evaluate(
        self,
        replicas: Iterable[ReplicaState],
        policy: QuorumPolicy,
        request: CollectionRequest,
    ) -> QuorumReceipt:
        policy.validate()
        if not request.collection_id.strip():
            raise ValueError("collection_id_missing")
        states = tuple(replicas)
        if not states:
            return self._receipt(request, (), 0, 0, None, False, ("no_replicas",))
        ids = [r.replica_id for r in states]
        if any(not rid.strip() for rid in ids) or len(set(ids)) != len(ids):
            raise ValueError("replica_identity_invalid")
        if any(not isinstance(r.applied_index, int) or isinstance(r.applied_index, bool) or r.applied_index < 0 for r in states):
            raise ValueError("applied_index_invalid")

        healthy = sorted((r for r in states if r.healthy), key=lambda r: (-r.applied_index, r.replica_id))
        freshest = max((r.applied_index for r in states), default=0)
        reasons: list[str] = []
        degraded = False
        participants: list[ReplicaState] = []

        if request.operation is Operation.WRITE:
            if len(healthy) < policy.write_quorum:
                reasons.append("write_quorum_unavailable")
            else:
                participants = healthy[: policy.write_quorum]
        else:
            if len(healthy) >= policy.read_quorum:
                participants = healthy[: policy.read_quorum]
            elif not request.allow_degraded_read:
                reasons.append("read_quorum_unavailable")
            elif not healthy:
                reasons.append("no_healthy_replica")
            else:
                candidate = healthy[0]
                staleness = freshest - candidate.applied_index
                if staleness > policy.max_degraded_staleness_ops:
                    reasons.append("degraded_read_too_stale")
                else:
                    participants = [candidate]
                    degraded = True

        return self._receipt(
            request,
            participants,
            len(healthy),
            freshest,
            min((r.applied_index for r in participants), default=None),
            degraded,
            tuple(reasons or (["degraded_read_admitted"] if degraded else ["quorum_satisfied"])),
        )

    def _receipt(
        self,
        request: CollectionRequest,
        participants: Iterable[ReplicaState],
        healthy_count: int,
        freshest: int,
        stalest: int | None,
        degraded: bool,
        reasons: tuple[str, ...],
    ) -> QuorumReceipt:
        participants = tuple(participants)
        decision = Decision.REFUSE if any(r not in {"quorum_satisfied", "degraded_read_admitted"} for r in reasons) else Decision.ALLOW
        body = {
            "collection_id": request.collection_id,
            "operation": request.operation.value,
            "participants": [r.replica_id for r in participants],
            "healthy": healthy_count,
            "freshest": freshest,
            "stalest": stalest,
            "degraded": degraded,
            "decision": decision.value,
            "reasons": list(reasons),
        }
        return QuorumReceipt(
            decision=decision,
            reasons=reasons,
            participants=tuple(r.replica_id for r in participants),
            healthy_replicas=healthy_count,
            freshest_index=freshest,
            stalest_participant_index=stalest,
            degraded=degraded,
            digest=_digest(body),
        )


Mechanism = CollectionQuorumGuard
