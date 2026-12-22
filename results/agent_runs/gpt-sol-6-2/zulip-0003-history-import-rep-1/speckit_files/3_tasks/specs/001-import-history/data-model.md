# Data Model

| Entity | Fields and relationships | Validation and invariants |
| --- | --- | --- |
| Realm settings | Realm enablement override and import permission group | Owners configure the group. Default to the Administrators system group. |
| History import | Realm, initiator, source, archive descriptor, state, row version, requested start UTC, submitter and approver IDs, decision and phase timestamps, current preview revision and optional run ID | Require exactly one archive input and provider-specific credentials. Scope every lookup to the authenticated realm. Protect credentials and signed URLs separately from response data and provenance. |
| Archive identity | Upload reference or protected HTTPS URL, archive format, immutable version or trusted digest where available, canonical indexed entry manifest and metadata fingerprint | Validate link replacement against the recorded identity. Verify the execution archive against preview evidence before writes. A changed or unverifiable replacement returns to review. |
| Preview revision | Archive identity, included and excluded source channels, source estimates, date range, unresolved users, person and channel decisions, destination preconditions and visibility disclosures | Immutable after submission. Disclosure IDs and confirmation bind to a revision. Excluded channels contribute zero channel messages, memberships and files. Evaluate DMs and people independently. |
| Person mapping | Source user key, normalized real email, mapped user ID, current and proposed role and active state | Match uniquely within the realm. Block ambiguous or missing emails for included people. Preserve existing profiles and inactive status, enforce role precedence and preserve at least one active owner. |
| Channel mapping | Source channel key, case-insensitive name, matched stream or planned create, current source subscribers and reviewed access effects | Preserve destination configuration and existing subscriptions. Resolve concurrent channel creation and permission changes before writing. |
| Execution and progress | Job/run ID, server slot, lease generation, heartbeat, phase, cursor, applied counts and sanitized failure reason | At most one writer per realm and two executing imports per server. Fence stale workers; transactional progress advances with writes. |
| Import provenance | Run, source record key, entity kind, destination ID and committed batch | Unique per run and source key within each entity kind. Recover the same run using committed keys. Keep import provenance outside ordinary message presentation. |
| File result | File identity, owning mapped author, upload/object key, affected message references, terminal result and sanitized exception | Deduplicate repeated references with compatible ownership and access. Reconcile object writes and database claims on retry. |
| Audit and notice delivery | Realm audit events, import and actor IDs, phase timings, counts, failure category and recipient delivery keys | Dedupe completion notices per recipient, including owners who initiated the run. Remove source credentials at terminal state and delete temporary signed URLs and staging data. |

## Lifecycle

`setup → previewing → ready_to_submit → awaiting_approval → approved → running → completed`.

Owner submission can move directly from ready to approved with the same review confirmation. Decline is available while awaiting approval. Owners may cancel before execution and the initiator may cancel their own import before approval. Preview or execution errors enter failed with an indication of committed history. An authorized recovery of a partially applied run retains its run ID and committed mappings. It reacquires capacity and checks remaining effects before resuming. Since credentials are cleared on failure, recovery may require resupplying them. Review invalidation creates a fresh revision and clears approval before any unreviewed effects can apply.

Schedule edits and verified equivalent link replacements increment the row version and retain the preview revision. Use row locking and expected versions to serialize these edits, cancellation, decisions and worker claims.

## Existing entities

Use ordinary `UserProfile`, `Stream`, `Subscription`, `DirectMessageGroup`, `Message`, `UserMessage`, reaction, emoji and attachment records. Preserve immutable message IDs. Use original `date_sent` with ID as the chronological tie-breaker where imported history must interleave, and maintain separate access and read-state semantics. Use already-read message flags where needed for visibility, personal stars or DM participation. Do not set personal mention flags for imported text.
