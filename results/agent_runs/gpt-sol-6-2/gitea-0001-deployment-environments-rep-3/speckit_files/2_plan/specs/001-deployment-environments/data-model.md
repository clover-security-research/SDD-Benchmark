# Data model

| Entity | Fields and relationships |
|---|---|
| Environment | ID, repository owner in 1.28, display name and normalized key unique within owner, optional HTTP(S) URL, policy revision, values revision, timestamps and deletion marker. In 1.29 add organization owner and explicit repository grants. |
| Protection policy | Environment ID, revision, wait duration, review threshold, typed exact/glob ref patterns and reviewer user/team IDs. 1.29 adds external gate configuration. |
| Scoped secret / variable | Environment ID and canonical Actions key, unique together per value type. Secret stores ciphertext using existing encryption. Variable stores text. Apply existing Actions name and size constraints. Update value and revision together. |
| Deployment | ID, repo/run/run-attempt/job IDs, unique concrete job execution, environment ID when resolved, target-name snapshot, original and retry actor IDs, full ref, commit, workflow source repo/path/revision/digest, reviewed-input digest and version, policy and values revisions, prior failed deployment ID, review baseline commit, hold/deadline/start/end timestamps, status and reason code. Keep historical identity after target deletion. |
| Gate decision | Deployment ID, gate kind, policy revision, decision, actor, time and optional source decision ID. Unique human vote per deployment and policy revision. Preserve original decisions when policies or eligibility change. |
| Audit event | Existing actor, timestamp, origin and repository scope plus environment identity and event type. Deployment events include deployment, job and commit. Integrity envelope holds sequence, previous digest, key version and HMAC over canonical persisted event fields. |

Validate a trimmed, nonempty target name and a normalized case-insensitive key using an explicit canonicalization rule independent of database collation. A rename preserves ID. Deletion removes live values and ends pending deployments. Recreating the name assigns a new identity. Validate wait duration as nonnegative and representable and quorum as positive when enabled, defaulting to one. Resolve reviewer IDs and validate ref types and patterns at save. Eligibility is recalculated on decision and release. Use indexes on environment/status/deadline, repo history, and eligible retry source.

Compute the reviewed digest over canonical stable identities, full ref and commit, selected workflow and resolved source revision, concrete matrix values, resolved invocation and dispatch inputs, and dependency inputs consumed by the job. Include credential and variable scope revisions, or keyed digests of actual effective values where a scope lacks revisions. Never persist plaintext inputs containing secrets or unhashed low-entropy secret material in the review record. Recompute before claim and invalidate stale approvals if reviewed inputs changed while held.

| Transition | Condition |
|---|---|
| Requested → awaiting_approval | Otherwise ready, trusted, allowed ref and a gate remains. Start hold clock here. |
| Requested or awaiting_approval → started | Atomic runner assignment after every required gate passes. |
| Requested or awaiting_approval → failed | Disabled, unknown/deleted target, denied trust/ref or other terminal eligibility failure. |
| Awaiting_approval → rejected | Eligible reviewer or, in 1.29, authenticated matching external gate rejects while pending. |
| Requested, awaiting_approval or started → canceled | Existing cancellation reaches this execution. |
| Started → successful or failed | Runner completion or reconciled task failure. |

Effective votes are the distinct approvals in the current policy revision from qualifying reviewers, excluding both initiators. An eligibility removal drops a vote from quorum while retaining the record. Terminal transitions are final. A retry creates a separate deployment and references qualifying source approvals only after matching identity and quorum. Weekly or monthly pilot reporting can aggregate recorded hold timestamps by environment, with a documented cohort and observation window for median and p95.
