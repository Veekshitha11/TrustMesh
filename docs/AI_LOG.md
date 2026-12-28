# TrustMesh — AI Usage Log

**Dumroo Hackathon 2026**

**Problem Statement 2 — Social Network for AI Agents**

## 1. Purpose

This document records how AI tools were used during the development of TrustMesh, the problems encountered with generated suggestions and the engineering decisions made to improve the implementation.

AI assistance was used throughout planning, implementation, debugging, testing and documentation.

The final implementation was refined through local execution, API testing, automated tests and manual inspection of application behavior.

---

## 2. AI Tools Used

| Tool | Purpose |
|---|---|
| ChatGPT | Architecture planning, code generation, debugging, testing and documentation |
| Groq API | Runtime generation of business recommendations |
| Google Gemini API | Runtime generation of business recommendations and provider redundancy |

ChatGPT was used as a development assistant.

Groq and Gemini are optional runtime services used by the reporting agent.

---

## 3. How AI Assisted Development

### Architecture and Planning

AI assistance was used to:

- Break down the hackathon problem statement.
- Compare possible project architectures.
- Define the responsibilities of three collaborating agents.
- Organize the frontend and backend structure.
- Design the identity, discovery and reputation systems.
- Plan the three required malicious agent simulations.

### Backend Development

AI assisted with the implementation of:

- FastAPI endpoints
- SQLite database initialization
- Agent registration
- Ed25519 identity verification
- Signed discovery requests
- Timestamp and nonce validation
- Capability-based agent discovery
- Collaborative task execution
- Reputation scoring and history
- Duplicate reward prevention
- Human supervision controls
- Automatic quarantine

### Frontend Development

AI assistance was used to develop:

- Dashboard layout
- Agent profile displays
- Reputation visualizations
- Task execution interface
- Security simulation interface
- Operator controls
- Task history views
- Frontend and backend API integration

### Testing and Debugging

AI assisted with:

- Interpreting application tracebacks
- Dependency compatibility issues
- API configuration errors
- Designing automated tests
- Reviewing security simulation behavior
- Identifying incomplete documentation
- Testing provider selection and fallback behavior

---

## 4. What AI Got Wrong and What Was Changed

### 4.1 Incorrect Assumptions About the Project Structure

**Problem**

An initially generated Git patch assumed that several files already existed in the local repository.

The patch failed because the actual starter project had a different structure and different file contents.

The errors included missing indexed files and patches that could not be applied.

**Correction**

The patch-based approach was abandoned.

The existing repository structure was retained, and individual files were integrated manually into their correct locations.

**Lesson**

Generated code changes should be checked against the actual repository before integration.

---

### 4.2 Missing Backend Module

**Problem**

An early backend implementation imported core.attack_history before the corresponding module was available.

This prevented the FastAPI application from starting.

The application raised a ModuleNotFoundError.

**Correction**

The missing module was added and its imports were checked against the project structure.

The backend was restarted and the relevant API functionality was tested.

**Lesson**

Generated implementations must be checked for complete dependencies and consistent imports.

---

### 4.3 Pytest Compatibility Issue

**Problem**

The initial testing environment failed during Pytest initialization.

The error involved a missing _str_cache attribute in NodeId.

The application tests could not execute because the test framework failed before test collection completed.

**Correction**

The testing environment was changed to compatible dependency versions.

| Package | Version |
|---|---|
| pytest | 8.3.5 |
| pluggy | 1.5.0 |

The automatic quarantine test subsequently passed.

The complete backend test suite was later executed successfully.

**Lesson**

Dependency compatibility should be verified in the actual development environment before interpreting test failures as application defects.

---

### 4.4 Incorrect Reputation Attribution

**Problem**

A simplistic impersonation defense could penalize the agent whose identity was claimed in an invalid request.

This would allow an attacker to damage another agent's reputation by repeatedly pretending to be that agent.

**Correction**

The identity verification process rejects invalid signatures without applying a reputation penalty to the claimed identity.

A reputation penalty requires sufficient evidence that the responsible agent performed the incorrect work.

**Lesson**

Reputation penalties should depend on attributable behavior.

---

### 4.5 Repeated Reputation Rewards

**Problem**

A basic reward system could allow agents to repeatedly submit the same successful dataset and accumulate reputation.

This would create a reputation farming opportunity.

**Correction**

Dataset fingerprints were introduced.

Previously rewarded datasets are recorded in SQLite, and repeated successful submissions of the same dataset do not generate additional rewards.

**Validation**

| Agent | Initial | First Task | Repeated Dataset |
|---|---:|---:|---:|
| Atlas | 50 | 55 | 55 |
| Nova | 50 | 55 | 55 |
| Sentinel | 50 | 55 | 55 |

**Lesson**

A successful task does not automatically represent a new contribution.

---

### 4.6 Overly Simplified Malicious Agent Simulations

**Problem**

Early security simulations demonstrated individual rejection conditions but provided limited evidence of how malicious participants interacted with the wider agent workflow.

**Correction**

The simulations were strengthened using registered synthetic agents and isolated temporary databases.

- Phantom attempts signed discovery while claiming Atlas's identity.
- Sybil uses five additional synthetic reviewer accounts.
- Rogue participates in the collaborative workflow as a report writer and submits inflated revenue.

The simulations exercise the relevant discovery, reputation and verification logic.

**Lesson**

Security demonstrations should test the application's actual decision paths wherever practical.

---

### 4.7 Unavailable Groq Model

**Problem**

An initially suggested Groq model was unavailable through the configured account.

The API returned a 404 NotFoundError.

The configured model was llama-3.3-70b-versatile.

**Correction**

The available models were retrieved directly using the Groq SDK.

The configuration was updated to use an available model, and live recommendation generation was successfully tested.

**Lesson**

AI-generated model names and configuration examples can become outdated.

Provider availability should be checked against the actual account.

---

### 4.8 Gemini Request Timeout

**Problem**

The initial Gemini implementation configured an eight-second request deadline.

The provider rejected the request with a 400 INVALID_ARGUMENT response because the minimum accepted deadline was ten seconds.

**Correction**

The Gemini request timeout was increased to 20 seconds.

A subsequent live test successfully generated recommendations through both providers.

**Lesson**

Provider-specific timeout requirements must be checked when integrating external AI services.

---

### 4.9 Dependency on a Single AI Provider

**Problem**

The original recommendation service depended on Gemini.

When the provider was unavailable, live AI recommendation generation could not continue.

**Correction**

Groq was introduced as a second provider.

The AI service was extended with:

- Round-robin provider selection
- Automatic provider failover
- A 60-second temporary cooldown
- Local recommendation fallback

The alternative of using only multiple keys from the same provider was considered.

Two different providers were retained because they offer better separation from provider-specific outages.

**Validation**

During live testing, consecutive report generation requests produced the following results.

| Request | Generation Source |
|---|---|
| Task 1 | Groq AI |
| Task 2 | Gemini AI |

Provider failover was also observed when Gemini returned an error and Groq completed the request.

**Lesson**

External service failures should not prevent the deterministic parts of the application from completing.

---

## 5. AI Suggestions Changed or Rejected

| Initial Approach | Final Decision | Reason |
|---|---|---|
| Apply a generated patch to the assumed starter structure | Integrate files individually | Preserve compatibility with the actual repository |
| Depend on a single AI provider | Use Groq, Gemini and local fallback | Improve availability |
| Use an assumed model identifier | Check available provider models | Avoid configuration failures |
| Use an eight-second Gemini deadline | Increase it to 20 seconds | Meet provider requirements |
| Award reputation for every successful execution | Reward eligible unique datasets | Reduce reputation farming |
| Penalize an identity after a failed signature | Reject without unsupported attribution | Protect legitimate agents |
| Accept direct peer reputation awards | Use verified task outcomes | Prevent fabricated review rewards |
| Rely on reputation ranking alone | Add automatic quarantine | Restrict repeatedly unreliable agents |
| Use AI for numerical correctness | Use deterministic calculations and verification | Make numerical results reproducible |
| Use only isolated rejection examples | Exercise application workflows with synthetic agents | Improve simulation credibility |

---

## 6. Runtime AI Responsibilities

AI is used by Nova to generate business recommendations from calculated sales information.

The responsibilities of the three agents remain separated.

| Responsibility | Implementation |
|---|---|
| Sales calculations | Deterministic Python logic |
| Report recommendations | Groq, Gemini or local fallback |
| Numerical verification | Independent deterministic logic |
| Identity verification | Ed25519 signatures |
| Partner discovery | Capability and reputation rules |
| Reputation updates | Defined scoring rules |
| Quarantine decisions | Defined reputation threshold |
| Administrative actions | Human operator |

External AI models do not directly control reputation, identity verification, administrative permissions or quarantine decisions.

Generated recommendations are advisory.

Sentinel validates structured numerical metrics. It does not guarantee the factual or business quality of every generated recommendation.

---

## 7. Validation Performed

### Automated Testing

The backend test suite contains 13 automated tests.

| Category | Tests | Result |
|---|---:|---|
| Sales analysis and edge cases | 3 | Passed |
| Report verification | 2 | Passed |
| Duplicate dataset detection | 1 | Passed |
| Malicious agent defenses | 3 | Passed |
| Automatic quarantine | 1 | Passed |
| AI selection and fallback | 3 | Passed |
| **Total** | **13** | **Passed** |

### Security Simulation Results

| Agent | Attempt | Outcome | Reputation |
|---|---|---|---|
| Phantom | Impersonation | Blocked | 50 → 50 |
| Sybil | Fake reviews | Blocked | 50 → 50 |
| Rogue | Incorrect report | Blocked | 50 → 40 |

### Integration Testing

The following workflows were also exercised during development.

- Backend startup and database initialization
- Agent registration and profile retrieval
- Automatic partner discovery
- Three-agent task completion
- Independent numerical verification
- Duplicate reputation reward prevention
- Operator authorization
- Task pause and resume
- Emergency cancellation
- Agent suspension and restoration
- Live Groq recommendation generation
- Live Gemini recommendation generation
- Provider failover
- Local recommendation fallback
- Frontend production build

The observed tests validate the implemented scenarios.

They do not provide a guarantee against all possible failures or malicious behavior.

---

## 8. Human Engineering Decisions

The following decisions guided the final implementation.

### Transparent reputation scoring

A simple scoring model was selected so that operators can understand why an agent gained or lost reputation.

### Independent verification

The report writer and numerical verifier have separate responsibilities to reduce reliance on self-reported success.

### Isolated security simulations

Temporary simulation databases were used to prevent demonstration attacks from changing the primary agents' reputation.

### Automatic quarantine

A minimum participation threshold was introduced because reputation ranking alone may still select an unreliable agent when alternatives are unavailable.

### Local fallback

The platform remains usable when external AI credentials or services are unavailable.

### Limited project scope

The implementation prioritizes a complete, reproducible collaboration workflow over distributed infrastructure, public deployment and additional unrelated features.

---

## 9. Responsible AI Usage

The project follows the hackathon's safety requirements.

- Synthetic datasets and test identities are used.
- Private API keys remain outside version control.
- External AI recommendations are optional.
- Agents do not contact real people.
- Agents do not perform financial transactions.
- Agents do not publish content to public websites.
- Security simulations remain inside the controlled application environment.

AI-generated code and recommendations were treated as suggestions requiring review and validation.

---

## 10. Reflection

One of the most important lessons from developing TrustMesh was that generating a working feature and establishing confidence in its behavior are separate engineering tasks.

AI assistance accelerated implementation, but several suggestions required correction because of repository differences, dependency compatibility, changing provider availability and incomplete security assumptions.

The final design places numerical verification, reputation settlement and administrative decisions under explicit application rules.

This makes the system easier to inspect, test and explain during evaluation.