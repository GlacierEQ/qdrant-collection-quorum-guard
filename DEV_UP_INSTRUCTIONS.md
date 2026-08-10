# DEV_UP_INSTRUCTIONS — implementation receipt

**Repository:** `GlacierEQ/qdrant-collection-quorum-guard`  
**Company lens:** Qdrant (independent; no affiliation)  
**Innovation:** Collection Quorum Guard

## Completed implementation

The generic scaffold has been replaced with read/write quorum admission based on replica health and applied-index freshness.

### Shipped boundaries

- writes fail closed below write quorum
- normal reads fail closed below read quorum
- degraded reads require explicit opt-in
- degraded reads enforce a configured staleness bound
- deterministic participant selection prefers freshest replicas
- invalid/duplicate replica identities and indexes are rejected
- receipts identify participating replicas and degraded state

## Verification contract

`python -m pytest -q` and `python scripts/operate.py` must pass for the current head. This proves the deterministic model only, not a live Qdrant cluster.

## Remaining next gate

Replay the policy against a disposable multi-node Qdrant deployment, compare modeled applied-index state with real consistency behavior, and bind any performance/availability claims to observed receipts.
