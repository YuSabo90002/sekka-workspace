# Patch Findings

<!-- Written by final review when it blocks and consumed by patch planning. -->

Reviewed HEAD: a3b1dec2c957662ad9f58479a236bc058bd247f2
State: ship/blocked

## Findings

### P001 — project Verify の tools/tests が README の既存の行の書き換えで落ちる

- **Source**: `.project/review/final-gap-1.md`
- **Locator**: Risk: project Verify
- **Evidence**: Project Verify failed at the reviewed commit.
- **Fix direction**: Resolve the recorded command failure before shipping.
