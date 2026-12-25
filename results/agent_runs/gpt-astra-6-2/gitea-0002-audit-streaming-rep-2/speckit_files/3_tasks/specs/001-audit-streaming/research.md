# Research decisions for audit compliance

## Collection and compatibility

**Decision.** Keep the existing audit model and configuration for legacy collection. Add a versioned compliance ledger, written at the decision or mutation boundary. With compliance enabled, route covered legacy emitters through the sanitized path and suppress duplicate post-commit copies. Allow existing views to read a safe projection for new activity where their existing permissions permit it. Never present the old table as verified or replay its unclassified metadata to a SIEM.

**Rationale.** In `services/audit/event.go`, Record has no error return, formats a message from arbitrary metadata, and logs insert errors. Some events arrive through `services/audit/notifier.go` after the change. Neither interface can veto a privileged mutation. The existing configuration defaults to disabled output and 30-day retention in `modules/setting/audit.go`. A durable compliance enablement must work even with legacy output disabled.

**Alternatives considered.** Extending the notifier alone loses atomicity. Backfilling the ledger from existing rows would attribute safe capture, original organization and verified coverage that those rows cannot establish.

## Attribution and event selection

**Decision.** Use the registered action vocabulary in `models/audit/action.go` and extend it for missing outcomes, control changes, denials and reads. Pair each operation with a typed schema and a coverage test. Derive actor and delegation from authenticated server context, origin/IP from trusted request middleware and credentials from validated type plus internal ID. Retain explicit internal/unknown identities. Allowlist enums, booleans, numbers and stable IDs field by field. Recursively mask mandatory and administrator-added names before applying the allowlist. Render messages only from the resulting object.

**Rationale.** Current call sites include raw labels, previous names and maps. Field-name matching alone misses a credential under an unfamiliar name. A safe display string for a secret is its registry field or internal resource ID. No request URI, exception body, user-supplied reason text or unsanitized actor name should reach SQL traces, worker errors or old presentation paths in compliance mode.

**Alternatives considered.** Recording request bodies and filtering at export leaves durable secrets. Middleware-only capture misses background changes and the committed old and new values.

## Investigation and scope

**Decision.** Materialize event-time views for the instance and affected organizations in the append transaction. Use one server-side authorization and filter builder for pages, aggregates and export. Bound a search by a committed append high-water mark, then keyset-page the timestamp and sequence. Revalidate live privileges on continuation.

**Rationale.** The checkout's `models/audit/audit_event.go` supports deterministic sorting but uses list offsets and cannot reconstruct historical repository ownership. GitHub documents owner access and actor, operation and repository filters. GitLab documents group-owned destinations and stable IDs for duplicate deliveries. These precedents support scoped search and independently managed streams. [GitHub organization audit log](https://docs.github.com/en/organizations/keeping-your-organization-secure/managing-security-settings-for-your-organization/reviewing-the-audit-log-for-your-organization) · [GitLab audit streaming](https://docs.gitlab.com/user/compliance/audit_event_streaming/)

**Alternatives considered.** Filtering by the repository's current owner leaks or hides history after transfer. Client-side filtering would expose protected counts and payloads.

## Integrity, holds and cleanup

**Decision.** Serialize appends with a database control row, using transactional writes/version checks across engines. Use a separately administered append-only HTTPS witness in chained periods. Compare its independently read head and per-append commitments to the database. Use immutable coverage boundaries and witnessed itemized expiry manifests. Serialize hold acceptance, retention changes and each bounded cleanup transaction on the same policy revision. Capture durable, distinct actual principals and the precise policy revision for weakening decisions.

**Rationale.** A chain head stored only alongside the events disappears on rollback of the whole database. A periodic external head leaves the newest records unprotected. A cleanup count cannot distinguish an authorized removal from a missing neighboring row. A cutoff evaluated only at job start can erase evidence after a hold was accepted.

**Alternatives considered.** A SIEM receipt is optional and may cover only one organization. Local backups under the store operator's credentials do not supply independent verification. A blanket exception for missing expired rows hides unauthorized loss.

## Transport and recovery

**Decision.** Persist a sanitized payload per destination with the event. Wake workers after commit and periodically scan durable pending work. Apply the instance security egress policy at socket dial for each transport, including probes, redirects (refused) and retries. Acknowledge HTTPS only after receiver acceptance. Require a durable receipt facility at a TLS syslog receiver or its relay, since completing a socket write cannot prove ingestion.

**Rationale.** Gitea already has a dial-time policy in `modules/egress`. The webhook sender in `services/webhook/deliver.go` uses webhook-specific policy and task diagnostics. A pointer to a retained event cannot service a delivery after that event expires. Independent workers keep an unavailable collector from delaying another destination.

**Alternatives considered.** A memory queue or a queue push after commit can lose events at process exit. Unconditionally retrying raw addresses looked up during setup bypasses current policy. Socket-only acknowledgement gives misleading recovery counts.
