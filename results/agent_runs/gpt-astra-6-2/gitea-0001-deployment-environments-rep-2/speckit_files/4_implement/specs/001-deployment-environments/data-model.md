# Deployment environment data model

## Definitions and credentials

| Record | Fields and relationships | Constraints |
| --- | --- | --- |
| Environment | Stable ID, repository or organisation ID, display name, normalized lookup name, optional deployment URL, active policy revision, created/updated times | Exactly one owner. Unique active name per owner, compared case-insensitively. Validate display URLs as HTTP(S). Delete live configuration and values, retain evidence. Recreating a name allocates a fresh ID. |
| Policy revision | Environment ID, revision, typed branch/tag exact names or glob rules, wait duration, review enabled, quorum, designated user/team IDs, creator and effective time. In 1.29 also external service identity/configuration revision | Immutable, unique per environment and revision. Zero wait disables the timer. Enabled review defaults to one and requires positive quorum. Validate rule syntax on save. Membership changes affect current eligibility without modifying past decisions. |
| Environment variable and secret | Environment ID, normalized uppercase key, value or encrypted ciphertext, timestamps | Separate environment-owned records from owner/repository lookups. Unique key per environment and value kind. Apply existing Actions key validation and reserved-name checks. Reuse Gitea secret encryption. Return secret metadata only. |
| Organisation repository grant (1.29) | Environment ID and allowed member repository ID | Unique pair. Check repository ownership and grant at resolution and claim. Reject a new local shadow. An existing name collision blocks resolution for that repository. |
| External request (1.29) | Unique request ID, deployment ID, policy revision, expected service identity, creation and delivery times, delivery status, authenticated decision time and disposition | One active request for the current evaluation. Retry delivery with its original ID. Invalidate on policy replacement, cancellation or terminal outcome. Each deployment retry gets a fresh ID. |

## Attempts and decisions

A deployment ID identifies one concrete executable job in one run attempt. A matrix job and each executable job in a reusable workflow have their own identities. Keep one unique deployment row per concrete run-job ID. Reruns that carry forward an already finished job do not represent a new execution. Create a new row for each job actually retried.

| Attempt fields | Meaning |
| --- | --- |
| Repository, run, run attempt ID/number, concrete job ID, logical job key and matrix coordinates | Address live work and compare the same logical job across retries. Existing legacy runs may have attempt ID zero. |
| Target name, resolved environment ID and policy revision | Preserve the requested name and record a failure reason when resolution fails. A pending attempt stays bound to the original stable ID. |
| Source repository, typed ref, ref name, candidate SHA, workflow source repository/path/SHA and called workflow revisions | Capture server-resolved provenance independently of workflow-supplied labels. Keep the event source distinct from workflow source. Store the previous successful deployment ID/SHA in the same repository and environment for review. The first deployment has an absent baseline. |
| Initiator, current attempt requester, identifiable change author IDs | Exclude each from independent review. Preserve stable IDs and display snapshots for attribution. |
| Equivalence evidence | Record identity of effective inputs, immutable artifact identities and completeness, including explicit known-empty sets. Store no secret or secret-derived workflow input value in audit metadata. Require fresh review if identities cannot be established safely. |
| Status, concurrency version, held-at, due-at, hold-ended-at, started-at, ended-at, result/reason and runner task ID | Compare-and-set transitions. Index pending attempts by environment and state, timers by due time, history by environment/repository and completion time. |

Each **gate decision** references the deployment and policy revision. Store gate kind, outcome, reason, actor or service, timestamp, and for carried consent the original vote ID. Enforce one effective human vote per person per deployment and revision, regardless of team overlap. Serialize concurrent decisions and the final release. Re-evaluate designated membership, write access and independence on submission and at release. An ineligible historical approval remains visible and contributes zero. Store each emergency waiver separately with its gate and incident reason.

## Lifecycle

1. After normal Actions prerequisites succeed, resolve the target, source provenance and trust. Disabled protection, missing/ambiguous target or disallowed source ends the job with an explanation and no runner claim. Non-target jobs use the existing path.
2. Record the request and the policy in force. A target with outstanding conditions enters `awaiting_approval`, a nonterminal, non-claimable job status. Persist held-at once. Timer eligibility is held-at plus the current revision’s duration. Votes and elapsed time progress independently. Durable due-time scans recover after restart.
3. Each change re-evaluates the current revision. A policy edit invalidates earlier votes and external requests and triggers a new evaluation and reviewer notification. Cancellation, supersession, deletion or an eligible rejection closes the attempt. Grant revocation stops shared-environment access. Stale actions cannot reopen a terminal state.
4. When gates are satisfied, the job may enter the existing waiting queue. At dispatch, recheck the instance setting, target, current policy, source and quorum. If eligibility changes before claim, withhold the payload and return the job to review or terminate for the recorded reason. Assemble the environment overlay only for that task, using the runner’s secret map for masking. Commit once-only release evidence before returning the payload. Reconcile a failed or abandoned task assembly with Gitea’s claim cleanup before making it eligible for a new pick.
5. Record completion from the bound task. Only a successful deployment can supply a later comparison baseline. Record all held intervals, including re-entry after lost eligibility, for per-attempt wait totals. Every retry restarts timer and external evaluation. Reuse only equivalent, still-eligible human consent. Never carry waivers.

## Audit evidence and migration

Write `actions:environment:*` events through a required transaction-aware path. Pair each configuration or deployment transition with its event and roll both back on insertion failure. Include scope, time, actor/service, environment ID/name, old/new policy or reference to an immutable policy event, gate and disposition. Configuration events identify the changed key, operation and configuration scope. Deployment events additionally record run, job, deployment and candidate SHA. Exclude credential values, request tokens and raw callback bodies. Preserve attribution after account, environment or policy changes.

Maintain an authenticated, monotonically sequenced event chain per owning scope. Independently retain append-only receipts of scope, sequence and chain head outside the mutable database. Verify receipts against stored events to detect changed records, gaps and suffix removal. Retry receipt writes idempotently after a crash and hold credential release until authorization evidence has its durable receipt. Exempt this event family from ordinary pruning and record it independently of the general audit toggle. Use the existing scoped audit reader permissions for display and export.

Register the new models and add ordered XORM migrations. Start with empty environment tables, preserving all existing run, task, secret and variable IDs. Existing queued jobs require inspection of their stored workflow declaration before their first pick after upgrade. Jobs with no declaration retain their existing behavior. Where an older declaration or source cannot be resolved, stop the declaring job with an explanation. Add the shared grants and external request tables in the 1.29 migration.
