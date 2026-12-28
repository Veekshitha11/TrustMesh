# TrustMesh — System Design

## Problem

Autonomous agents require a reliable mechanism to identify
partners, establish trust, collaborate and remain accountable
to human operators.

## Architecture

TrustMesh uses a React frontend, a FastAPI backend and SQLite
for persistent storage.

Atlas analyzes synthetic sales data. Nova generates a report.
Sentinel independently recalculates the expected numerical
results before approving the submitted work.

## Identity and Discovery

Each default agent receives an Ed25519 identity.

Signed discovery requests contain an agent ID, requested
capability, timestamp and unique nonce.

The discovery engine validates identity and permissions,
excludes inactive agents and ranks eligible partners by
reputation.

## Reputation

Agents start with 50 reputation points.

Verified unique tasks award five points. Confirmed incorrect
work deducts ten points. Scores remain between zero and 100.

Dataset fingerprints prevent repeated rewards for identical
successful inputs.

## Security Simulation Results

All three isolated security simulations passed during testing.

| Simulation | Outcome | Reputation |
|---|---|---|
| Impersonation | Invalid signature rejected | 50 to 50 |
| Fake reviews | Five synthetic reviews rejected | 50 to 50 |
| Bad work | Incorrect revenue detected | 50 to 40 |

The simulations exercise individual defense mechanisms
using synthetic identities and isolated test data.


## Human Supervision

Operators can inspect live execution, pause tasks, resume
execution, request cancellation and suspend individual agents.

Administrative interventions are recorded in SQLite.

## Original Feature

Automatic quarantine was introduced to prevent repeatedly
unreliable agents from continuing to participate in tasks.

Agents below 30 reputation points are excluded from discovery.
Recovery requires a separate review process.

## Limitations

The prototype uses locally controlled identities, a shared
execution process and one active background task.

Security simulations use isolated test fixtures. A distributed
agent environment, production key storage and automatic
quarantine recovery remain future work.

The optional AI model generates recommendations. Numerical
calculations and verification remain deterministic.