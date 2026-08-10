#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from collection_quorum_guard import CollectionQuorumGuard, CollectionRequest, Operation, QuorumPolicy, ReplicaState


def main() -> int:
    replicas = (
        ReplicaState("replica-a", True, 120),
        ReplicaState("replica-b", True, 119),
        ReplicaState("replica-c", False, 120),
    )
    receipt = CollectionQuorumGuard().evaluate(
        replicas,
        QuorumPolicy(read_quorum=2, write_quorum=2, max_degraded_staleness_ops=1),
        CollectionRequest("demo-collection", Operation.WRITE),
    )
    print(json.dumps(receipt.as_dict(), sort_keys=True))
    return 0 if receipt.decision.value == "ALLOW" else 2


if __name__ == "__main__":
    raise SystemExit(main())
