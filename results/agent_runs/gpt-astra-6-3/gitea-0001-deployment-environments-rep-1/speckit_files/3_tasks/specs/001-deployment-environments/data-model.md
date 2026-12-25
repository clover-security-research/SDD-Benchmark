# Data model and invariants

Use registered XORM models with int64 IDs and UTC timeutil timestamps. Add tables and nullable or zero-default job metadata without rewriting existing status numbers. Existing ordinary jobs remain unchanged. Inspect persisted workflow declarations on upgrade before accepting queued jobs. Test migration with both kinds.

## Records

| Record | Fields and constraints |
|---|---|
| Environment | ID, owner kind and ID, trimmed name, normalized lowercase name, optional HTTP(S) display URL, generation, deleted time. Unique active owner/name via separate name binding removed on deletion. Never reuse IDs. |
| Repository binding | Unique repository ID and normalized name → environment ID. Insert for local targets and, in 1.29, each selected same-organization repository. Reserve names transactionally on create, rename or grant. Reject the entire conflicting change. |
| Policy | Environment ID and generation, wait seconds ≥ 0, review enabled, minimum ≥ 1 default 1, typed branch/tag patterns, unique user/team designations and later external service ID. Empty source list allows trusted sources. Validate team scope and pattern syntax. |
| Scoped value | Environment ID, kind, Actions-normalized key, encrypted secret or variable text. Unique per environment/kind/key. Reuse Actions key validation, reserved names and secret encryption. Never include plaintext in evidence or return ciphertext. Remove values on deletion. |
| Deployment attempt | ID, repository, run, ActionRunAttempt, unique executing ActionRunJob ID, matrix identity, workflow path and revision, caller provenance, full ref, SHA, requester, initiator, retry actor, target ID/name/generation, rules snapshot, baseline SHA, excluded author IDs, state, version, creation/hold/due/clearance/start/end times, task ID, result and reason. For failed resolution retain requested name and null target ID. Index state/next check and repository/target/result/end time. |
| Gate decision | Attempt ID, gate, actor kind/ID, outcome, reason, time, validity, invalidation time. Unique human vote per attempt/person. Store waived gates separately from votes. Preserve invalidations in audit. |
| External request (1.29) | Unique random request ID, attempt, service and configuration revision, delivery state, last sanitized error, next retry, consumed time. One active request per attempt/service. |
| Evidence | audit_event with actions:environment action family, typed metadata and immutable actor/scope snapshots. Companion unique event ID, stream ID, sequence, previous MAC, key ID and MAC. Unique stream/sequence. Maintain versioned head and durable checkpoint outbox per owning scope. |

## Lifecycle

1. At actual readiness, create once per executing job. Copied retry results create no attempts. A disabled feature, unauthorized target, untrusted origin or failed source check ends in visible failure before notifications. Resolve against stored repository, event ref and SHA, never current branch head.
2. With no pending conditions, proceed directly to clearance. Otherwise persist awaiting_approval and absolute deadline once. Expose the hold on job and run while other jobs can progress. Notify the de-duplicated eligible set after commit via durable work keyed by attempt and recipient. Issue external requests concurrently with review and wait.
3. Recompute current active human designation, team membership, repository write access and exclusions on decision and clearance. Invalidate lost votes permanently with reasons. Never reduce quorum. Only a pending hold accepts a decision. A valid rejection fails immediately. Silence and delivery errors leave gates outstanding.
4. Serialize changes using target generation and attempt version predicates, rolling back and reloading on conflict. Commit decisions, evidence and state together. Once all gates pass, checkpoint the authorization, recheck current policy, trust, votes and source, then transition once to runnable. At claim recheck the same facts and single task binding. If eligibility lapsed before claim, withhold dispatch and return to review with original deadline and invalidations. Never reuse stale authorization. Use existing queue wakeups after commit.
5. Order cancellation, deletion, edits, revocation, waiver and claim through the same conditional writes. Increment generation for policy, name or value changes and cancel affected unclaimed attempts atomically. Revoke pending external requests. A claimed execution follows ordinary Actions cancellation. Terminal success, failure, rejection and cancellation cannot reopen. Authorized retries use fresh job IDs and decisions at original revisions with current policy.
6. Measure hold duration through clearance or terminal cancellation/rejection, summing distinct intervals if reopened. Record gate satisfaction times separately from queue and runner times. Preserve evidence through deletion and normal Actions cleanup.

## Evidence integrity

Authenticate canonical versioned event bytes including scope, sequence and predecessor. Serialize head updates with the domain write. Publish immutable numbered checkpoints using exclusive creation and durable sync, retry idempotently and refuse conflicting heads. Verify from genesis against independent checkpoints, including gaps, changed fields and missing tails. Report pending publication as incomplete. Retain old verification keys. Exempt evidence from ordinary audit pruning. On write failure roll back authorization, keep dispatch blocked and retry reconciliation. Never delay a safety stop for an unavailable checkpoint.
