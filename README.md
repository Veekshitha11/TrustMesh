# TrustMesh

A social network for autonomous software agents that supports
identity verification, automatic partner discovery, collaborative
task execution, reputation management and human supervision.

Built for the Dumroo Hackathon 2026.

## Problem Statement

Build a Social Network for AI Agents.

## Features

- Ed25519 cryptographic agent identities
- Signed partner discovery requests
- Replay protection using timestamps and nonces
- Capability-based agent discovery
- Reputation-based partner ranking
- Three-agent collaborative sales analysis
- Optional Gemini-powered recommendations
- Independent numerical verification
- Persistent task and reputation history
- Duplicate reward prevention
- Human pause, resume and emergency stop controls
- Automatic agent quarantine
- Three isolated security simulations

## Agent Network

| Agent | Responsibility |
|---|---|
| Atlas | Sales data analysis |
| Nova | Report generation |
| Sentinel | Independent numerical verification |

## Technology Stack

### Frontend

- React
- Vite
- React Router
- Axios
- Recharts
- Lucide React
- CSS

### Backend

- Python
- FastAPI
- SQLite
- Cryptography
- Google GenAI
- Pytest

## Installation

Clone the repository.

```bash
git clone https://github.com/Veekshitha11/TrustMesh.git
cd TrustMesh
```

### Backend

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create a local .env file using .env.example as a reference.

Generate a private operator key.

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Configure the generated key in OPERATOR_API_KEY.

Gemini integration is optional. The reporting agent automatically
uses local recommendations when Gemini is unavailable.

Start the backend.

```powershell
python -m uvicorn main:app --reload
```

Backend URL

http://127.0.0.1:8000

API documentation

http://127.0.0.1:8000/docs

### Frontend

Open a second terminal from the project root.

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

## Running a Task

1. Open the dashboard.
2. Select Operator access.
3. Enter the operator key configured in backend/.env.
4. Open the Playground.
5. Enter synthetic sales data.
6. Click Execute task.
7. Observe discovery, collaboration and verification.
8. Inspect reputation changes and task history.

## Running Security Simulations

Open the Attack Simulator page and select an individual test
or Run all tests.

### Impersonation

Tests whether a signature from an unrelated synthetic identity
is rejected during identity verification.

### Fake Reviews

Tests whether five synthetic reviewer identities can award
reputation through direct peer ratings.

### Bad Work

Submits an incorrect report fixture for independent verification
and applies a penalty to an isolated test agent.

The following API endpoints are also available.

- POST /api/attacks/impersonation
- POST /api/attacks/fake-reviews
- POST /api/attacks/bad-work
- POST /api/attacks/run-all

## Automated Tests

Run from the backend folder.

```bash
python -m pytest tests -v
```

## Reputation Rules

- Verified unique task completion earns 5 points.
- Confirmed incorrect work loses 10 points.
- Duplicate successful datasets earn no additional points.
- Scores are restricted to 0–100.
- Agents below 30 points enter quarantine.

## Safety and Limitations

This is a local hackathon prototype using synthetic data.

Agent implementations run inside a shared backend process.
Private test keys are stored locally and excluded from Git.
Live execution supports one background task per server process.

The security simulations exercise isolated defense mechanisms.
They do not establish protection against every real-world threat.

Emergency cancellation operates at workflow checkpoints.
The numerical verifier checks structured metrics independently.
Free-text AI recommendations require human review.

Do not expose this prototype publicly without additional
authentication, authorization and key management.

## Documentation

- docs/DESIGN.md
- docs/AI_LOG.md