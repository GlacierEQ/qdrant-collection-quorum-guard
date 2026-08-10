# Collection Quorum Guard

Independent GlacierEQ portfolio exhibit aligned to **Qdrant** operating themes.

> **Not affiliated.** This repository is not affiliated with, endorsed by, employed by, or deployed at Qdrant. No proprietary access, production deployment, customer impact, or company partnership is claimed.

## Implemented mechanism

`CollectionQuorumGuard` admits reads and writes from explicit replica health and applied-index state.

- writes require the declared healthy write quorum;
- ordinary reads require the declared read quorum;
- degraded reads must be explicitly requested;
- degraded reads may use one healthy replica only when its applied index is within the configured staleness bound;
- replica identities and indexes are validated;
- deterministic receipts identify the exact participating replicas and degraded-state decision.

## Proof surface

- `src/collection_quorum_guard.py` — quorum/degraded-read mechanism
- `tests/test_collection_quorum_guard.py` — write loss, read loss, degraded freshness, deterministic participant tests
- `scripts/operate.py` — direct write-quorum execution
- `.github/workflows/tests.yml` — pytest + operate CI

## Current boundary

This is a deterministic reference model using synthetic replica state. It does not inspect or modify a Qdrant cluster. The next gate is replay against a disposable multi-node deployment and real collection consistency settings.
