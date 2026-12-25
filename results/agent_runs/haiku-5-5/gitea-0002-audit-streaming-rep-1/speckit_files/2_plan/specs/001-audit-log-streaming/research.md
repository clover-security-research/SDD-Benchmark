# Research: Audit Log & Compliance Streaming

**Feature**: `001-audit-log-streaming` | **Date**: 2026-12-24

This file resolves every open technical question for the plan. Each entry is a decision the team can reverse in the security review; decisions that a human should confirm are marked **Confirm**.

## 1. Build on the existing audit subsystem

**Decision**: Extend `models/audit`, `services/audit`, `routers/web/shared/audit` and the existing admin, org, user and repository audit pages. Do not introduce a second audit store.

**Rationale**: The current code already provides the event table (`audit_event`), an action catalog with message templates, actor and impersonator fields, credential identity (`ActorCredential`), origin and IP capture, paginated listings, an NDJSON export that streams in pages of 1000, and a daily retention cleanup. The spec's "extended, not replaced" assumption matches this.

**Alternatives considered**: A separate compliance store fed by a second recorder. Rejected: it would duplicate every call site and create two records that can disagree.

## 2. Gaps between the current code and the spec (verified in the repository)

| # | Current state (file) | Spec requirement | Resolution |
|---|---|---|---|
| G1 | `writeEvent` logs and discards insert errors; `Record`/`RecordAs` return nothing (`services/audit/event.go`). 193 call sites in 91 files. | FR-007: refuse the action when its event cannot be stored | Decision 3 |
| G2 | No redaction. Metadata is stored as given (`services/audit/event.go`, `models/audit/audit_event.go`). | FR-008 to FR-010, SC-002 | Decision 5 |
| G3 | Metadata and message can contain credentials inside URLs, e.g. mirror `remote_address` (`RepositoryMirrorPushAdd`). The key list does not catch this. | SC-002 | Decision 5 (scrub URL user info) |
| G4 | Export lines have no `id` (`eventJSON` in `models/audit/audit_event.go`). | FR-021 unique identifier for deduplication | Decision 7 |
| G5 | Org view filters on `scope_type = organization` only (`routers/web/shared/audit/audit.go`, `ViewOptions`). Repository, team and member events owned by the org are missed. | FR-012, SC-005 | Decision 4 |
| G6 | Cleanup deletes by age only (`DeleteOldEvents`). No holds, no purge record. Code default is `RETENTION_DAYS = 30`. | FR-027 to FR-031 | Decisions 8 and 9 |
| G7 | No hash chain, no sequence, no delivery state. | FR-032 to FR-034, FR-019 to FR-021 | Decisions 6 and 7 |
| G8 | Only `user:authentication:fail:twofactor` is recorded. A failed password sign-in is not (`routers/web/auth/password.go`). | FR-006 | New action `user:authentication:fail:password` recording the name entered and no password |
| G9 | No `audit` routes in `routers/api/v1/api.go`. | FR-039 | Decision 11 |
| G10 | No compliance switch exists. `[audit] RECORD_OUTPUT` is the only switch (`modules/setting/audit.go`). | FR-038 | Decision 10 |
| G11 | The action catalog has no routine action types. Every defined action is privileged. | FR-036 and US7 | Decision 12 |
| G12 | The existing `RETENTION_DAYS` default is 30, but the spec assumes 365 for compliance mode. The spec's "matching the existing one-year cleanup" refers to the activity cleanup, which uses 365 days (`services/cron/tasks_extended.go`). | FR-027 | Decision 9 (**Confirm**) |

## 3. Fail-closed recording (FR-007)

**Decision**: Add `audit.RecordRequired(ctx, ...) error`, which returns the insert error. When compliance recording is on, the privileged action runs inside `db.WithTx` and calls `RecordRequired` inside that transaction, so the action and its event commit or roll back together. The existing `Record` stays best-effort for routine and non-compliance use. Each privileged call site is migrated during tasks, and a generated inventory lists the ones still outside a transaction.

**Rationale**: `db.WithTx` already reuses a transaction from the context (`models/db/context.go`), and `db.GetEngine(ctx)` returns it, so `InsertEvent` joins the surrounding transaction without signature changes beyond the new function. A failed insert then rolls back the action, which is the only way to refuse it.

**Alternatives considered**:
- Change `Record` to return an error and update all 193 call sites. Rejected for scope: many sites are in notifier callbacks, which return nothing, and the notifier interface would need a breaking change.
- Insert the event before the action with no transaction. Rejected: the action could fail after the record, leaving a record of something that did not happen.

**Risk**: Notifier-based recording (`services/audit/notifier.go`) runs after the action commits, so it cannot be fail-closed unless its action moves into a transaction. This is the largest effort in the feature and is listed as a tracked item. **Confirm** with security whether the post-commit sites must be converted or documented as an exception.

## 4. Organization membership and scoping (FR-012, FR-013)

**Decision**: Add a denormalized `organization_id` column on `audit_event`, set at record time to the organization that owns the scope: the scope organization, or the owner of the repository, team or member involved. Add an index on `(organization_id, timestamp_unix)`. A migration backfills `organization_id` for existing repository and organization rows from the repository owner.

**Rationale**: Org queries need one indexed filter. Deriving ownership at query time would need joins against repositories and teams that may have been deleted or transferred, which would hide events from the org. The spec's "owned by it" rule is about the owner at the time of the event.

**Alternatives considered**: Join against `repository.owner_id` at query time. Rejected: an event about a repository transferred out of the org would move into or out of the org's view, and deleted repositories would lose their events.

**Scope enforcement**: Site admins may use any filter including instance scope. Org admins always get `organization_id = <their org>` added on the server, so no filter value can widen it. Requests for instance scope or another organization return 403 with a clear message (US3 scenario 2). Non-admins get 404, so the response does not reveal whether events exist (FR-015).

## 5. Redaction and capture (FR-008 to FR-010, FR-009)

**Decision**:
- A built-in sensitive-field list (`password`, `token`, `secret`, `private_key`, `api_key`, `passphrase`, `authorization`) in code, plus admin-added entries in the database. Keys match case-insensitively and exactly, not by substring, and at any depth of nested maps and lists.
- Redaction runs on metadata before the message template is rendered, so a sensitive value is never placed in `message` either. Values become `***`.
- URL user info (`user:pass@`) is removed from any string metadata value that parses as a URL. This covers mirror remote addresses.
- The allowlist is the existing pattern: each event type receives only the keys its call site passes to `metaPairs`. No generic request-body capture is added.

**Rationale**: Exact matching avoids redacting unrelated fields such as `token_expiry`. Substring matching would be more aggressive, but a list that names fields exactly is what the spec describes and is easier to review.

**Alternatives considered**: Substring matching (`*token*`). Rejected for now; it can be added later if reviewers want it (**Confirm**).

**Limitation**: Redaction applies when an event is stored. Events recorded before an admin adds an entry keep their old values.

## 6. Hash chain and commit ordering (FR-032 to FR-034)

**Decision**:
- Every compliance-mode event gets a sequence number from a single-row head table (`audit_chain_head`). The sequence is claimed with a conditional `UPDATE ... SET last_sequence = last_sequence + 1 WHERE id = 1` inside the event's transaction. That update takes a row lock on all four databases, unlike `FOR UPDATE`, which the repository documents as MySQL and PostgreSQL only.
- The lock is held until commit, so sequence order equals commit order.
- When the hash chain is enabled, each event stores `prev_hash` and `hash`, where `hash = SHA-256` over the stored columns in a fixed order, including the stored `prev_hash`.
- Verification walks events by sequence in batches of 1000. It reports the first event whose hash does not match its own columns, whose `prev_hash` does not match the preceding hashed event, or whose sequence has a gap.
- The chain starts at the first event recorded with the chain enabled. Earlier events are outside it.
- Retention deletes from the start. Verification treats the first retained event as a boundary because its `prev_hash` is stored in the row itself.

**Rationale**: The sequence is needed for streaming cursors (decision 7) whether or not the hash is enabled. Serializing through one row is acceptable because privileged actions are low volume; pushes and CI status updates are not audit events.

**Alternatives considered**:
- An in-process mutex. Rejected: Gitea can run several instances on one database.
- `SELECT ... FOR UPDATE`. Rejected: the repository documents that `ForUpdate` only works on MySQL and PostgreSQL.

**Limitation** (from the spec): The chain detects change; a person with direct database access can rewrite a whole suffix. Streamed copies are the independent reference.

## 7. Streaming delivery (FR-017 to FR-026)

**Decision**:
- Destinations live in `audit_stream_destination`, one per owner: one site row and at most one row per organization. Each has a `cursor_sequence` that is the highest sequence delivered.
- A delivery job, registered in `services/cron`, runs about every 5 seconds. For each enabled destination it reads events with `sequence > cursor` in batches of up to 500, then sends them. On success it moves the cursor and sets `last_success_unix` in one transaction.
- There is no separate queue. "Undelivered" is `max(sequence) - cursor`, counted for events still present.
- Failure: the cursor stays put and the next attempt waits with exponential backoff, from 1 second up to 5 minutes. After 24 hours without a success, the destination is marked stalled and stops retrying. Its events stay in the record and the status reports them as undelivered. An admin re-enabling the destination restarts retries (spec edge case).
- A new destination starts its cursor at the current highest sequence, so only events after configuration are streamed. **Confirm**: the alternative is to stream the whole retained history.
- Health probe: a separate cron task every 5 minutes checks TCP and TLS reachability and writes `last_probe_unix` and `last_error`.
- Destination types: HTTPS (POST, `application/x-ndjson`, one event per line) and syslog over TLS (RFC 5424 with octet-counting framing per RFC 6587). Plaintext is never accepted; the scheme is fixed.
- Credentials (HTTPS only) are encrypted with `modules/secret.EncryptSecret`, keyed by the instance secret key, and are write-only. Only replacement is allowed.
- Outbound addresses are checked with `egress.NewWebhookPolicy()` at save time and before each delivery, so the instance's existing allowed-host policy applies (spec dependency). A forbidden host stops deliveries and is shown in status.

**Rationale**: A cursor is simpler and cheaper than a per-event outbox, and it is safe only because of decision 6: sequence order equals commit order. The batch size and 5-second window come from the spec's assumptions.

**Alternatives considered**: A per-event outbox table with one row per destination and event. Rejected: it multiplies writes on the hot path for a guarantee the cursor already gives.

## 8. Time limits and performance

- SC-009: a month of events for one org in 10 minutes. The export is paged in 1000-row queries against `(organization_id, timestamp_unix)` and written as it goes. The existing export already does this.
- The stream job reads 500 events per batch, so a 60-second target has room for retries.
- Verification runs in batches on request. For very large logs it can take minutes. Acceptable for 1.29; a background job is a later option.

## 9. Retention and legal hold (FR-027 to FR-031)

**Decision**:
- Runtime settings (retention days, chain on or off, compliance flags) live in the `system` settings store (`models/system/setting.go`), so changes take effect without a restart and can be recorded as audit events.
- Retention default is 365 days when compliance is on. The existing ini `RETENTION_DAYS` keeps its meaning for non-compliance installs. **Confirm** (G12).
- Holds live in `audit_legal_hold`. The cleanup deletes in batches of 1000 where `timestamp_unix < cutoff AND NOT EXISTS (active hold covering the event)`, where an event is covered by a user hold if the user is actor, impersonator or target.
- Each cleanup that deletes events writes an `audit_purge_record` (time, cutoff, count).

**Alternatives considered**: Keeping retention in `app.ini`. Rejected: the spec requires admins to change it through the UI.

## 10. Compliance switch (FR-038)

**Decision**: Add `[audit] COMPLIANCE_ENABLED`, default `false`. It requires `RECORD_OUTPUT = database`. When off, the new management, streaming, hold, query, verification and fail-closed surfaces are not registered and the existing admin audit list is hidden. The operator sets it in the ini file, as the spec says.

**Rationale**: FR-038 says none of these surfaces are available when off.

**Note**: The ini option needs an `app.example.ini` entry and a cheat-sheet change in the documentation repository, per `docs/development.md`.

## 11. API surface (FR-039)

**Decision**: Add routes under `/api/v1/admin/audit/...` for site admins and `/api/v1/orgs/{org}/audit/...` for org admins. Response and request bodies are structs in `modules/structs/`. List endpoints use `page` and `limit`. Swagger is regenerated with `make generate-swagger`. The web routes and API routes share one service layer and one permission check.

## 12. Service accounts (FR-036, US7)

**Decision**: A `audit_service_account` table holds the flagged users. The recorder skips an event when the actor is flagged and the action is not in the privileged catalog. Flag changes are always recorded.

**Finding**: The current catalog has no routine action types (G11), so the skip rule matches nothing yet. It is implemented and tested with a test-only routine action, and the feature is not described as delivering routine-event reduction until one exists. **Confirm** whether routine event types are in scope for 1.29; the spec's out-of-scope list only excludes new privileged event types.

## 13. Prior art

- **GitLab audit event streaming**: each destination has a verification token sent in a request header, and destinations are configured per group or per instance. Adopted: per-owner destinations (site and org). Not adopted for 1.29: a verification token, because the spec's unique event ID and TLS requirement already cover authenticity for the target scope. Revisit in the security review.
- **GitHub audit log streaming**: destinations include Splunk and Datadog, configured with a token, and each has a connectivity "check endpoint" action. Adopted: a connectivity check, which here is the 5-minute probe and an on-demand test in the UI.

Sources:
- GitLab audit event streaming (docs.gitlab.com/ee/user/compliance/audit_event_streaming/)
- GitLab verification token issue (gitlab.com/gitlab-org/gitlab/-/work_items/360814)
- GitHub audit log streaming (docs.github.com, streaming-the-audit-log-for-your-enterprise)

## 14. Summary of decisions to confirm in security review

1. Fail-closed scope for post-commit notifier recording (decision 3).
2. Exact, not substring, matching for sensitive fields (decision 5).
3. Stream start point: current sequence, not full history (decision 7).
4. Retention default 365 in compliance mode (decision 9).
5. Routine-event exclusion with no routine types yet (decision 12).
