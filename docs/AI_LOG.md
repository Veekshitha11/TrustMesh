# TrustMesh — AI Usage Log

## AI Assistance

ChatGPT assisted with the following activities.

- Project architecture and technology selection
- FastAPI backend development
- Database schema design
- Digital identity verification
- Agent discovery and collaboration
- Reputation scoring
- Security simulation design
- React dashboard implementation
- Debugging and test preparation
- Documentation

## Problems Encountered

### Project structure mismatch

An initially generated patch assumed a different starter
structure and failed to apply to the local repository.

The implementation was subsequently provided file by file
to match the existing project.

### Testing environment issue

Pytest initialization failed due to a NodeId attribute error.

The environment was changed to pytest 8.3.5 and pluggy 1.5.0.
The automatic quarantine test subsequently passed.

### Identity and reputation attribution

The design was refined to avoid penalizing a claimed identity
when an invalid signature cannot establish the actual sender.

### Duplicate rewards

The reputation system was extended to prevent repeated
successful submissions of identical datasets from earning
additional reputation.

## AI Integration

Gemini is optionally used to generate business recommendations.

Numerical calculations are performed locally. Sentinel
independently verifies the structured analytical metrics.

If the AI service is unavailable, Nova uses local recommendations.

## Validation

The platform was tested through automated tests,
manual dashboard interaction and independent API execution.

- All 10 automated tests passed.
- Three-agent collaboration completed successfully.
- All three isolated security simulations passed.
- Duplicate datasets did not generate additional rewards.
- Pause, resume and emergency stop were tested.
- Agent suspension and restoration were tested.
- The frontend production build completed successfully.
- Local report generation worked without an external AI key.

Live Gemini integration depends on external API availability.