# Data Model — Agent Pools & Self-Enrollment

| Entity | Fields and invariants |
|---|---|
| Pool | Stable ID, unique URL-safe name, revision, description, labels, positive default executors, optional remote root override, positive ceiling, nonnegative retention duration, typed maintainer principals, allowed labels, hook reference and unreachable policy. Default executors 1 and retention 10 minutes. Resolve the unspecified root by reported OS. Capacity includes offline members. |
| Administrator policy | Approved hook endpoint/origin and connection destinations, protected Jenkins label expressions and pool grants. Validate expressions with the core parser and recheck candidate label sets and dispatch eligibility against current policy. |
| Token | Random ID, pool ID, kind, six-character display prefix, verifier, note, creator, timestamps, successful use count, optional use limit, revocation timestamp. Only the current default needs retrievable encrypted plaintext. Manual limits range from 1 through ceiling at issuance. |
| Membership | Node name plus random instance ID and proof verifier, pool ID, latest token ID, enrollment time, original creation time, sanitized facts, effective labels, Keep, continuous offline start, and first-build observation. One enrolled membership per node name. Preserve the existing node's root and workspace identity on reuse or move. |
| Admission decision | Request-scoped allow/deny/failure, bounded reason, candidate labels, status, latency and optional redacted diagnostic. Never persist raw response bytes. |
| Activity | Timestamp, pool ID, operation and outcome, safe actor/token attribution, agent, hook status and latency, restricted IP/facts and redacted diagnostic up to 2 KB. Retain latest 5,000 per pool. A move has correlated records in both pools. |
| Utilization bucket | Time interval, busy executor time and available online executor time. Sum the most recent 24 hours and show unavailable when the denominator is zero. |
| Enrollment transaction | Operation ID, expected versions, durable before/after images or deltas, and completion state. Replay idempotently before enrollment is enabled and deduplicate Activity by operation ID and pool. |

## Lifecycle

- A pool starts with a seven-day default. Rotate at 24 hours remaining. The previous token retains its original expiry and verifier. Revoking the current default atomically replaces it. Manual and default tokens stop authorizing immediately on revocation or expiry. Pool deletion invalidates every token.
- A validated fresh enrollment creates one exclusive inbound node and takes one slot. A same-pool return requires current proof and uses its existing slot. A move requires proof and both pools' authorization and changes membership only after destination capacity is verified. Store the most recent successful enrollment token as the membership attribution for bulk removal.
- New nodes start offline. Disconnect sets the offline timestamp and reconnect clears it. Retention compares continuous offline duration, skips Keep, and rechecks current state at removal. Pool deletion overrides Keep. Removing a node ends its membership proof and releases its slot.
- Admission takes place against a snapshot. The commit boundary revalidates policy version, token eligibility, name and instance ownership, capacity and any source authorization. Refusals may produce independent redacted Activity entries and leave membership and use counters intact.
