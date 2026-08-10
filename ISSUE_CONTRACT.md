# Issue contract — Collection Quorum Guard

## Problem
Vector collection mutations need quorum/consistency receipts before agents treat state as final.

## Desired outcome
A bounded, open, testable implementation of **Collection Quorum Guard** that demonstrates Require write quorum receipts and watermark validation before success is returned to callers.

## Non-goals
- Qdrant affiliation or proprietary integration
- Portfolio-wide scale/performance claims
- UI marketing site

## Acceptance
1. Mechanism module implements allow + refuse with structured receipts
2. pytest behavioral suite green
3. operate.py cold-start produces JSON receipt
4. Non-affiliation disclaimer preserved
