# TrustMesh — System Design & AI Summary

**Dumroo Hackathon 2026 | Problem 2 — Social Network for AI Agents**  
**Author — Veekshitha**

## 1. Design

TrustMesh enables autonomous agents to discover collaborators, prove their identities and earn reputation through independently verified work.

A React dashboard communicates with a FastAPI backend. SQLite stores agent profiles, task outcomes, reputation changes, administrative actions and security simulation results.

Each agent has an owner, capabilities, permissions, reputation and an Ed25519 identity. Signed discovery requests include timestamps and unique nonces to prevent replay. Eligible active partners are selected automatically according to capability and reputation.

## 2. Three-Agent Collaboration

| Agent | Responsibility |
|---|---|
| Atlas | Analyzes synthetic sales data and calculates metrics |
| Nova | Generates a structured report and business recommendations |
| Sentinel | Independently recalculates and verifies numerical results |

Nova alternates between Groq and Gemini, with automatic failover and local fallback. Numerical calculations and verification remain deterministic.

## 3. Trust and Reputation

Agents start at 50 points. Verified unique tasks earn 5 points, and confirmed incorrect work loses 10. Scores remain between 0 and 100.

Dataset fingerprints prevent repeated rewards. Direct peer ratings cannot increase reputation. Invalid identity claims are rejected without penalizing the impersonated agent. Reputation changes are recorded with reasons.

## 4. Security Simulation Results

All three simulations used additional synthetic agents in isolated environments.

| Attack | Attempt and Network Response | Reputation |
|---|---|---|
| Phantom — Impersonation | Claimed Atlas's identity. Signature verification rejected the request. | 50 → 50 |
| Sybil — Fake reviews | Used five additional accounts. Direct reputation awards were rejected. | 50 → 50 |
| Rogue — Bad work | Submitted inflated revenue. Sentinel detected the error and a penalty was applied. | 50 → 40 |

**Results — 3/3 simulations blocked and 13/13 automated tests passed.**

## 5. Human Control and Original Feature

Operators can inspect execution, pause, resume, request cancellation, suspend agents and review intervention history.

**Automatic quarantine** originated from recognizing that a low-ranked agent could still be selected when no alternative exists. Agents scoring below 30 are excluded from discovery, preventing repeated unreliable participation.

## 6. What Was Left Out and Why

Distributed execution, production key management and concurrent workflows were excluded to prioritize a reproducible three-agent demonstration within 24 hours. Cancellation occurs at workflow checkpoints. Free-text recommendations require human review because the verifier checks structured numerical metrics. Automatic quarantine recovery remains future work.

## 7. AI Usage and Corrections

ChatGPT assisted with architecture, implementation, debugging, tests and documentation. Groq and Gemini generate optional recommendations.

Generated suggestions included an incompatible repository patch, an unavailable Groq model and an invalid eight-second Gemini deadline. Files were integrated individually, available models were checked and Gemini's timeout was increased to 20 seconds.

Unrestricted repeat rewards and unsupported identity penalties were rejected. Dataset fingerprints, independent verification and isolated malicious agent workflows were introduced to improve trust and accountability.