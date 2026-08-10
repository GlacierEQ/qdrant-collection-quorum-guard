from __future__ import annotations

import pytest

from collection_quorum_guard import (
    CollectionQuorumGuard,
    CollectionRequest,
    Decision,
    Operation,
    QuorumPolicy,
    ReplicaState,
)


def r(replica_id, healthy, index):
    return ReplicaState(replica_id, healthy, index)


def test_write_requires_declared_healthy_quorum():
    replicas = [r("a", True, 10), r("b", True, 10), r("c", False, 10)]
    receipt = CollectionQuorumGuard().evaluate(replicas, QuorumPolicy(1, 2), CollectionRequest("c1", Operation.WRITE))
    assert receipt.decision is Decision.ALLOW
    assert receipt.participants == ("a", "b")


def test_write_fails_closed_when_quorum_is_lost():
    replicas = [r("a", True, 10), r("b", False, 10), r("c", False, 10)]
    receipt = CollectionQuorumGuard().evaluate(replicas, QuorumPolicy(1, 2), CollectionRequest("c1", Operation.WRITE))
    assert receipt.decision is Decision.REFUSE
    assert "write_quorum_unavailable" in receipt.reasons


def test_normal_read_requires_read_quorum():
    replicas = [r("a", True, 10), r("b", False, 10)]
    receipt = CollectionQuorumGuard().evaluate(replicas, QuorumPolicy(2, 2), CollectionRequest("c1", Operation.READ))
    assert receipt.decision is Decision.REFUSE
    assert "read_quorum_unavailable" in receipt.reasons


def test_explicit_degraded_read_can_use_one_fresh_replica():
    replicas = [r("a", True, 10), r("b", False, 10)]
    receipt = CollectionQuorumGuard().evaluate(
        replicas, QuorumPolicy(2, 2, max_degraded_staleness_ops=0),
        CollectionRequest("c1", Operation.READ, allow_degraded_read=True),
    )
    assert receipt.decision is Decision.ALLOW
    assert receipt.degraded is True
    assert receipt.participants == ("a",)


def test_degraded_read_refuses_replica_beyond_staleness_bound():
    replicas = [r("a", True, 90), r("b", False, 100)]
    receipt = CollectionQuorumGuard().evaluate(
        replicas, QuorumPolicy(2, 2, max_degraded_staleness_ops=5),
        CollectionRequest("c1", Operation.READ, allow_degraded_read=True),
    )
    assert receipt.decision is Decision.REFUSE
    assert "degraded_read_too_stale" in receipt.reasons


def test_participant_order_is_deterministic_by_freshness_then_id():
    replicas = [r("z", True, 10), r("a", True, 11), r("b", True, 10)]
    receipt = CollectionQuorumGuard().evaluate(replicas, QuorumPolicy(2, 2), CollectionRequest("c1", Operation.READ))
    assert receipt.participants == ("a", "b")
    assert len(receipt.digest) == 64


def test_duplicate_or_invalid_replica_identity_is_rejected():
    with pytest.raises(ValueError, match="replica_identity_invalid"):
        CollectionQuorumGuard().evaluate([r("a", True, 1), r("a", True, 1)], QuorumPolicy(1, 1), CollectionRequest("c1", Operation.READ))
