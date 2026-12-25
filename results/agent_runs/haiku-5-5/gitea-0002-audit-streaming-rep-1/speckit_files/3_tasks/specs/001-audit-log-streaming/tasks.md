# Tasks: Audit Log & Compliance Streaming

**Input**: Design documents from `/specs/001-audit-log-streaming/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing) and quickstart.md (Automated checks) require unit, integration, migration and e2e tests for this feature. Keep each test fast (unit tests preferred; integration under 2 s; e2e under 4 s).

**Organization**: Tasks are grouped by user story. Phases follow spec priority order: P1 stories (US1, US2, US5), then P2 (US3, US4), then P3 (US6, US7).

**Citations**: A task that implements a constrained field cites it as `data-model.md` `Entity.field`, where `Entity` is the table name. Contract details are cited by file name.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 to US7)
- Include exact file paths in descriptions

## Path Conventions

Gitea single project: `models/`, `services/`, `routers/`, `modules/`, `modelmigration/`, `templates/`, `tests/`, `options/locale/` at repository root. New files are marked **(new)**.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the baseline and add the operator switch that gates every new surface (FR-038)

- [ ] T001 Confirm the baseline passes before changes: `go test ./models/audit/ ./services/audit/ ./modelmigration/` (`models/audit/`, `services/audit/`, `modelmigration/`)
- [ ] T002 [P] Add `COMPLIANCE_ENABLED` (bool, default `false`, valid only when `RECORD_OUTPUT` is `database`, otherwise log an error and disable) to the `[audit]` section in `modules/setting/audit.go`, and add a commented entry to `custom/conf/app.example.ini`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, fail-closed recording, sequence claim and built-in redaction. Every user story stores events through this path.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T003 Add migration 370 in `modelmigration/v29/v370.go` that adds nullable `sequence` (unique), `organization_id` (indexed with `timestamp_unix`), `prev_hash` and `hash` to `audit_event`; add the matching fields to `Event` in `models/audit/audit_event.go`; register the migration in `modelmigration/migrations.go`; add `modelmigration/v29/v370_test.go`. Implements `data-model.md` `audit_event.sequence`, `audit_event.organization_id`, `audit_event.prev_hash`, `audit_event.hash`
- [ ] T004 Add migration 371 in `modelmigration/v29/v371.go` that creates `audit_chain_head` (`id`, `last_sequence`, `last_hash`), `audit_stream_destination` (unique `owner_type`+`owner_id`), `audit_legal_hold`, `audit_purge_record`, `audit_sensitive_field` (unique `name`) and `audit_service_account` (`user_id` primary key) using local structs as earlier migrations do; register it in `modelmigration/migrations.go`; add `modelmigration/v29/v371_test.go`. Implements `data-model.md` `audit_chain_head.id`, `audit_stream_destination.owner_type`, `audit_stream_destination.owner_id`, `audit_sensitive_field.name`, `audit_service_account.user_id`
- [ ] T005 Add `ClaimSequence(ctx)` in `models/audit/chain.go` (**new**): inside `db.GetEngine(ctx)` run the conditional `UPDATE audit_chain_head SET last_sequence = last_sequence + 1 WHERE id = 1` and return the new value, creating the `id = 1` row when missing. Do not use `ForUpdate` (research §6). Implements `data-model.md` `audit_chain_head.last_sequence`, `audit_chain_head.id`
- [ ] T006 Add `RecordRequired(ctx, ...) error` in `services/audit/event.go` that returns the insert error. When compliance recording is on, it claims a sequence with `ClaimSequence` in the caller's transaction and sets `sequence`. When it is off, behavior matches today. Reject an action that is not in `models/audit/action.go`. Keep `Record` best-effort. Add a unit test in `services/audit/audit_test.go` that a failing insert returns an error and rolls back the surrounding `db.WithTx`. Implements `data-model.md` `audit_event.sequence` (unique when set, NULL before enablement), `audit_event.action` (must exist in the catalog)
- [ ] T007 Add built-in redaction in `services/audit/redact.go` (**new**): replace values of the built-in keys `password`, `token`, `secret`, `private_key`, `api_key`, `passphrase`, `authorization` with `***`, matching key names exactly, case-insensitively, at any depth of maps and lists. Apply it to metadata before the message template is rendered in `services/audit/event.go`. Truncate the rendered message to 255 characters, because a long repository or mirror name can exceed the column. Check that stored metadata is valid JSON after redaction. Unit tests in `services/audit/redact_test.go`. Implements `data-model.md` `audit_event.metadata` (JSON after redaction), `audit_event.message` (VARCHAR(255))

**Checkpoint**: Migrations apply, `RecordRequired` rolls back with its action, and events are redacted before storage. User story work can begin.

---

## Phase 3: User Story 1 - Site admin queries and exports a complete record of privileged actions (Priority: P1) 🎯 MVP

**Goal**: Site admins can filter, page through and export the complete audit record. Every privileged action in the catalog is recorded once, in the same transaction as the action.

**Independent Test**: Perform a secret creation, a member addition, a repository visibility change and a token creation. As a site admin, filter by actor and time range. Each action appears exactly once with actor, action, target and time. Export the results as NDJSON with the same fields.

### Tests for User Story 1 ⚠️

- [ ] T008 [P] [US1] Add a coverage test in `tests/integration/audit_coverage_test.go` (**new**) that performs each migrated privileged action and asserts exactly one event with actor, action, target and time (SC-001)
- [ ] T009 [P] [US1] Add a fail-closed integration test in `tests/integration/audit_fail_closed_test.go` (**new**) that makes the event insert fail and asserts the privileged action does not complete
- [ ] T010 [P] [US1] Extend `services/audit/export_test.go` to assert the export line includes `id`, `sequence` (compliance mode) and the existing fields unchanged. Implements `contracts/event-record.md` fields `id`, `sequence`

### Implementation for User Story 1

- [ ] T011 [US1] Add `id`, `sequence` and `organization_id` to the JSON shape in `models/audit/audit_event.go` (`MarshalJSON`/`eventJSON`) without removing or renaming existing fields, per `contracts/event-record.md`
- [ ] T012 [US1] Extend `EventSearchOptions` in `models/audit/audit_event.go` (`ToConds`) with `start`, `end`, `actor`, `action`, `scope_type`, `scope_id`, `origin` and `organization` filters for site admins. Reject an unknown action with 400. Implements `data-model.md` `audit_event.action`
- [ ] T013 [US1] Make `ToOrders` in `models/audit/audit_event.go` deterministic (timestamp then `id`) so no event appears on two pages (FR-014)
- [ ] T014 [US1] Update `services/audit/export.go` to stream NDJSON oldest first in pages of 1000 with the new filters, without holding the full result in memory (FR-014)
- [ ] T015 [US1] Update `routers/web/shared/audit/audit.go` (`SearchOptionsFromRequest`) to parse the new filters and return 404 to non-admins without revealing whether events exist (FR-015)
- [ ] T016 [US1] Gate the existing `/admin/audit_logs` and `/admin/audit_logs/export` routes in `routers/web/web.go` and the new admin routes behind `COMPLIANCE_ENABLED`; when off, return 404 (FR-038). See Notes, decision D4
- [ ] T017 [US1] Create `modules/structs/audit.go` (**new**) with the event and paginated list response structs, and add `routers/api/v1/admin/audit.go` (**new**) with `GET /api/v1/admin/audit/events` and `GET /api/v1/admin/audit/events/export`, using `page` and `limit`
- [ ] T018 [US1] Register the admin audit API routes in `routers/api/v1/api.go` only when `COMPLIANCE_ENABLED` is on
- [ ] T019 [US1] Add the filter form (time range, actor, action, target, scope, origin) to `templates/admin/audit/` and wire it to `routers/web/admin/audit.go` `ViewAuditLogs`
- [ ] T020 [US1] Add the failed password sign-in action `user:authentication:fail:password` to `models/audit/action.go` and record it in `routers/web/auth/password.go` with the name entered and the source address, never the password (FR-006). Implements `audit_event.action`
- [ ] T021 [US1] Classify all 193 `audit.Record*` call sites in 91 files (`grep -rn "audit\.Record" --include=*.go`) as inside a transaction or after commit. Record the list of after-commit sites in the PR description (research §3). This is an inventory, not a new file
- [ ] T022 [US1] Convert repository and content call sites to `db.WithTx` + `RecordRequired`: `services/repository/`, `services/mirror/`, `services/wiki/`, `services/release/`, `services/projects/`, `services/migrations/`, and the `routers/web/repo/` and `routers/api/v1/repo/` call sites that run inside them (FR-001, FR-003)
- [ ] T023 [US1] Convert organization, team, user and administration call sites to `db.WithTx` + `RecordRequired`: `services/org/`, `services/user/`, `routers/web/org/`, `routers/api/v1/org/`, `routers/web/admin/`, `routers/api/v1/admin/`, and `cmd/admin_user_*.go` (FR-001, FR-003)
- [ ] T024 [US1] Convert authentication, credential and key call sites to `db.WithTx` + `RecordRequired`: `services/auth/`, `services/asymkey/`, `services/externalaccount/`, and the token, OAuth, deploy key and password call sites in `routers/web/user/` and `routers/api/v1/user/` (FR-001, FR-004, FR-005)
- [ ] T025 [US1] Convert Actions and private-router call sites to `db.WithTx` + `RecordRequired`: `services/actions/`, `routers/private/`. Leave call sites that are not privileged and list any after-commit ones in the inventory (T021) (FR-003)
- [ ] T026 [US1] Extend `tests/e2e/admin_audit_test.go` with the admin query and export scenario (quickstart scenarios 1 and 2) using semantic locators. Run `GITEA_TEST_E2E_FLAGS='tests/e2e/admin_audit_test.go' make test-e2e`
- [ ] T027 [US1] Add new filter labels and error strings to `options/locale/locale_en-US.json` only

**Checkpoint**: User Story 1 works alone. An admin can query, page and export, and every migrated privileged action records exactly one event.

---

## Phase 4: User Story 2 - Site admin streams audit events to an external SIEM (Priority: P1)

**Goal**: One site stream destination (HTTPS NDJSON or syslog RFC 5424 over TLS) receives every event in order. Failures are retried without gaps. Status is shown and probed.

**Independent Test**: Configure a TLS test receiver. Perform actions and confirm the events arrive in the stated format. Stop the receiver, perform more actions, restart it, and confirm all events arrive with no gaps.

### Tests for User Story 2 ⚠️

- [ ] T028 [P] [US2] Add unit tests in `services/audit/stream_syslog_test.go` (**new**) for the RFC 5424 line and RFC 6587 octet-counting frame (`contracts/stream-delivery.md`)
- [ ] T029 [P] [US2] Add unit tests in `services/audit/stream_test.go` (**new**) for the backoff schedule (1 s up to 5 min) and the 24-hour stall (`stalled_since_unix`)
- [ ] T030 [US2] Add integration test `tests/integration/audit_stream_test.go` (**new**) with an `httptest` TLS receiver: three events delivered; receiver down; five more events; undelivered count 5 and `last_error` set; receiver restored; all events delivered once or with the same `id`. Call the delivery function directly and wait on the cursor, not on sleeps

### Implementation for User Story 2

- [ ] T031 [US2] Create `models/audit/destination.go` (**new**) with the `StreamDestination` struct and helpers. `cursor_sequence` starts at the current highest sequence on create, so history is not sent (research §7). Implements `data-model.md` `audit_stream_destination.owner_type`, `owner_id`, `transport`, `enabled`, `cursor_sequence`, `last_success_unix`, `stalled_since_unix`, `last_probe_unix`, `last_error`
- [ ] T032 [US2] Add save-time validation in `services/audit/stream.go` (**new**): HTTPS only or syslog over TLS only (plaintext rejected, 422), addresses checked with `modules/egress` `NewWebhookPolicy()`, and nothing stored when rejected. Implements `data-model.md` `audit_stream_destination.address`, `audit_stream_destination.transport` (FR-023, FR-025)
- [ ] T033 [US2] Encrypt the HTTPS bearer credential with `modules/secret` `EncryptSecret` in `models/audit/destination.go`. Make it write-only: it is never returned by any API or page, and only replacement is allowed (FR-024). Implements `data-model.md` `audit_stream_destination.credential_encrypted`
- [ ] T034 [P] [US2] Implement the HTTPS sender in `services/audit/stream_https.go` (**new**): POST `application/x-ndjson; charset=utf-8`, `Authorization` only when a credential is saved, `User-Agent: Gitea/<version>`, 30 s timeout, 3xx not followed and treated as an error, 2xx success, others retried. Check the egress policy before each request (FR-025). Follows `contracts/stream-delivery.md`
- [ ] T035 [P] [US2] Implement the syslog sender in `services/audit/stream_syslog.go` (**new**): `<110>1 TIMESTAMP HOSTNAME gitea - MSGID - MSG` with RFC 6587 octet counting over TLS. HOSTNAME is the configured domain or `-`; MSG is the event JSON line (FR-022)
- [ ] T036 [US2] Implement batch delivery in `services/audit/stream.go`: read events with `sequence > cursor_sequence` in batches of up to 500, send, then move `cursor_sequence` and `last_success_unix` in one transaction. On failure keep the cursor, back off from 1 s to 5 min, and after 24 hours set `stalled_since_unix`. Re-enabling restarts it. Derive undelivered as `max(sequence) - cursor` (FR-020, FR-026). Implements `data-model.md` `audit_stream_destination.cursor_sequence`, `audit_stream_destination.stalled_since_unix`, `audit_stream_destination.last_success_unix`
- [ ] T037 [US2] Implement the 5-minute probe in `services/audit/probe.go` (**new**): TLS reachability, and HTTPS `HEAD` with no body. It sets `last_probe_unix` and `last_error` and never sends audit events (SC-008). Implements `data-model.md` `audit_stream_destination.last_probe_unix`
- [ ] T038 [US2] Register the delivery task (about every 5 s) and the probe task (every 5 min) with `RegisterTaskFatal` in `services/cron/tasks_extended.go`
- [ ] T039 [US2] Add `GET`/`PUT`/`DELETE /api/v1/admin/audit/destination` and `POST /api/v1/admin/audit/destination/test` in `routers/api/v1/admin/audit.go`, with status fields (last success, undelivered, last error, stalled) in `modules/structs/audit.go`. Responses never include credentials
- [ ] T040 [US2] Add the site destination form and status view in `routers/web/admin/audit.go` and `templates/admin/audit/`. The credential field is write-only and never shows a saved value
- [ ] T041 [US2] Add the destination action catalog entries to `models/audit/action.go` and record each destination change with actor, time, previous and new values, secrets redacted (FR-037). Implements `data-model.md` `audit_stream_destination.enabled`
- [ ] T042 [US2] Add destination strings to `options/locale/locale_en-US.json` only

**Checkpoint**: User Story 2 works alone. A site destination receives every event in order, survives an outage, and reports its status.

---

## Phase 5: User Story 5 - Secrets never appear in the audit record or its streams (Priority: P1)

**Goal**: Secret values are never stored, shown, exported or streamed. Admins can add sensitive-field names, and built-in names cannot be removed.

**Independent Test**: Use known secret values in every privileged action that accepts them, then search the query results, export, stream payloads and stored events. None are found, and redacted fields show `***`.

### Tests for User Story 5 ⚠️

- [ ] T043 [P] [US5] Add unit tests in `services/audit/redact_test.go` for URL user-info removal (`user:pass@`) in string metadata that parses as a URL, and for admin-added names applied at any depth
- [ ] T044 [US5] Add integration test `tests/integration/audit_redaction_test.go` (**new**) that seeds known values into a token, deploy key, secret, password change and a request body with `authorization`, then searches query results, export, stream payloads and stored rows (SC-002)

### Implementation for User Story 5

- [ ] T045 [US5] Create `models/audit/sensitive.go` (**new**) with add, list and delete helpers. The name is stored lowercase. Built-in names are in code, not the table. Implements `data-model.md` `audit_sensitive_field.name`
- [ ] T046 [US5] Merge admin-added names from `models/audit/sensitive.go` with the built-in list in `services/audit/redact.go` at record time (FR-010)
- [ ] T047 [US5] Add URL user-info removal in `services/audit/redact.go` for string metadata values that parse as URLs, covering mirror remote addresses (research §5, G3)
- [ ] T048 [US5] Review the `metaPairs` of every event type that carries a credential, token, deploy key, secret, password or request body, and remove any value not allowlisted for that event type (FR-009). Start from `services/repository/`, `services/asymkey/`, `services/auth/` and `routers/web/user/`
- [ ] T049 [US5] Add `GET`/`POST`/`DELETE /api/v1/admin/audit/sensitive-fields` in `routers/api/v1/admin/audit.go`. Deleting a built-in name returns 409 (FR-010)
- [ ] T050 [US5] Add the sensitive-field list page and form in `routers/web/admin/audit.go` and `templates/admin/audit/`
- [ ] T051 [US5] Add sensitive-field action catalog entries to `models/audit/action.go`, and record each addition or removal with actor, time, previous and new values (FR-037)
- [ ] T052 [US5] Add sensitive-field strings to `options/locale/locale_en-US.json` only

**Checkpoint**: User Story 5 works alone. The seeded-secret test finds no secret in any store or output.

---

## Phase 6: User Story 3 - Org admin reads and streams their organization's audit (Priority: P2)

**Goal**: Org admins query, export and stream only their organization's events. Instance scope and other organizations are refused.

**Independent Test**: Two organizations with activity. An admin of one sees only that organization's events. Instance scope or another organization returns 403. The org destination receives only its events.

### Tests for User Story 3 ⚠️

- [ ] T053 [US3] Add integration test `tests/integration/audit_org_scope_test.go` (**new**) that runs every combination of query filters as an org admin and asserts zero events from another organization (SC-005), 403 for instance scope and other organizations, 404 for a non-admin, and that the org destination receives only its own events
- [ ] T054 [P] [US3] Add an e2e test `tests/e2e/org_audit_test.go` (**new**) for the org denial path (quickstart scenario 6). Run `GITEA_TEST_E2E_FLAGS='tests/e2e/org_audit_test.go' make test-e2e`

### Implementation for User Story 3

- [ ] T055 [US3] Add migration 372 in `modelmigration/v29/v372.go` that backfills `organization_id` for existing `repository` and `organization` scope rows in batches, from the repository owner. Register it in `modelmigration/migrations.go` and add `modelmigration/v29/v372_test.go`. Implements `data-model.md` `audit_event.organization_id` (0 for none)
- [ ] T056 [US3] Set `organization_id` at record time in `services/audit/event.go`: the scope organization, or the owner of the repository, team or member involved, otherwise 0. Add a unit test in `services/audit/scoped_test.go`. Implements `data-model.md` `audit_event.organization_id`
- [ ] T057 [US3] Enforce org scope in `routers/web/shared/audit/audit.go`: add `organization_id = <admin's org>` on the server. Replace the current `scope_type = organization` view filter, so repository, team and member events owned by the org are included (G5). Return 403 for instance scope or another org, with a clear message
- [ ] T058 [US3] Create `routers/api/v1/org/audit.go` (**new**) with `GET /api/v1/orgs/{org}/audit/events`, its export, and `GET`/`PUT`/`DELETE /api/v1/orgs/{org}/audit/destination` plus `POST .../destination/test`. Scope filters cannot widen the org. Register the routes in `routers/api/v1/api.go` behind `COMPLIANCE_ENABLED`
- [ ] T059 [US3] Add the org destination form and org audit page in `routers/web/org/setting/audit.go` and `templates/org/settings/`, managed by org admins under `/org/{org}/settings/audit/…`
- [ ] T060 [US3] Fan out org-scope events to the org destination in addition to the site destination in `services/audit/stream.go`. Each destination keeps its own cursor (FR-018). Implements `data-model.md` `audit_event.organization_id`
- [ ] T061 [US3] Add org strings to `options/locale/locale_en-US.json` only

**Checkpoint**: User Story 3 works alone. An org admin sees and streams only their organization.

---

## Phase 7: User Story 4 - Compliance user applies retention and legal hold (Priority: P2)

**Goal**: Retention removes old events, holds protect matching events, and every removal leaves a purge record.

**Independent Test**: Set a short retention, create old events, place a hold on one user, run the cleanup. Held events remain and the others are purged. Lift the hold and confirm the held events are purged on the next run.

### Tests for User Story 4 ⚠️

- [ ] T062 [P] [US4] Add unit tests in `models/audit/legal_hold_test.go` (**new**) for the coverage predicate: organization holds match `organization_id`, user holds match actor, impersonator or user-scope target, and time-range holds match `timestamp_unix` bounds
- [ ] T063 [US4] Add integration test `tests/integration/audit_retention_test.go` (**new**) following quickstart scenario 7. Set the timestamps directly rather than changing the clock, and assert held events remain, purge records are written only when events are removed, and lifted holds let events be purged

### Implementation for User Story 4

- [ ] T064 [US4] Add runtime settings `audit.retention_days` (default 365 in compliance mode, 0 keeps forever) to `models/system/setting.go` usage, with the existing setting store. Changes are recorded (FR-037). Implements `data-model.md` `Runtime Settings` → `audit.retention_days`
- [ ] T065 [US4] Create `models/audit/legal_hold.go` (**new**): create with exactly one target matching `scope_type`, `from` before `to`, `description` required; list; lift once (lifting is one-way). Implements `data-model.md` `audit_legal_hold.scope_type`, `audit_legal_hold.organization_id`, `audit_legal_hold.user_id`, `audit_legal_hold.from_unix`, `audit_legal_hold.to_unix`, `audit_legal_hold.description`, `audit_legal_hold.lifted_unix`
- [ ] T066 [US4] Implement the coverage predicate in `models/audit/legal_hold.go`: organization holds match `organization_id`, user holds match the event's actor, impersonator or user-scope target, time-range holds match `timestamp_unix`. Use it from the cleanup query (`NOT EXISTS` an active hold). Implements `data-model.md` `audit_legal_hold.user_id`, `audit_legal_hold.organization_id`
- [ ] T067 [US4] Create `models/audit/purge.go` (**new**) with the purge record struct and insert. Insert only when at least one event was removed. Implements `data-model.md` `audit_purge_record.removed_count`, `audit_purge_record.cutoff_unix`, `audit_purge_record.purged_unix`
- [ ] T068 [US4] Create `services/audit/retention.go` (**new**): delete in batches of 1000 where `timestamp_unix < cutoff` and not covered by an active hold, then write the purge record. Retention 0 does nothing. Keep the `models/audit/audit_event.go` `DeleteOldEvents` behavior for non-compliance mode only
- [ ] T069 [US4] Route the existing `delete_old_audit_events` task in `services/cron/tasks_extended.go` through `services/audit/retention.go` in compliance mode (daily, FR-028); keep existing behavior when compliance is off
- [ ] T070 [US4] Add hold, lift and retention action catalog entries to `models/audit/action.go` and record each change with actor, time, previous and new values (FR-029, FR-030, FR-037)
- [ ] T071 [US4] Add `GET`/`POST /api/v1/admin/audit/holds`, `POST /api/v1/admin/audit/holds/{id}/lift` (409 when already lifted), `GET`/`PATCH /api/v1/admin/audit/settings` and `GET /api/v1/admin/audit/purges` in `routers/api/v1/admin/audit.go`, with structs in `modules/structs/audit.go`
- [ ] T072 [US4] Add the holds, retention and purge-record pages in `routers/web/admin/audit.go` and `templates/admin/audit/`
- [ ] T073 [US4] Add retention and hold strings to `options/locale/locale_en-US.json` only

**Checkpoint**: User Story 4 works alone. Retention and holds behave as the integration test shows.

---

## Phase 8: User Story 6 - Security reviewer verifies the record has not been altered (Priority: P3)

**Goal**: Optional hash chain on each event, with on-demand verification that reports the first inconsistency.

**Independent Test**: Enable the chain, produce events, verify (intact). Alter, delete and insert a row, verifying each time (the position is reported). Run retention and verify again (intact from the purge boundary).

### Tests for User Story 6 ⚠️

- [ ] T074 [P] [US6] Add unit tests in `services/audit/chain_test.go` (**new**) for the hash input order and `0x1F` separator (`contracts/event-record.md`), and that the hash covers stored text, not re-encoded JSON
- [ ] T075 [US6] Add integration test `tests/integration/audit_chain_test.go` (**new**) for quickstart scenario 8: intact; altered, deleted and inserted rows each reported at the first inconsistency; intact from the retention boundary (SC-006)

### Implementation for User Story 6

- [ ] T076 [US6] Create `services/audit/chain.go` (**new**): compute SHA-256 over the stored columns in the fixed order from `contracts/event-record.md`. Implements `data-model.md` `audit_event.hash`, `audit_event.prev_hash` (char(64) NULL, NULL outside the chain)
- [ ] T077 [US6] In `models/audit/chain.go`, when the chain is enabled, read `last_hash` in the event's transaction, set `prev_hash` and `hash`, and update `last_hash`. Implements `data-model.md` `audit_chain_head.last_hash`, `audit_event.prev_hash`, `audit_event.hash`
- [ ] T078 [US6] Add the hash chain runtime setting `audit.chain_enabled` (default on in compliance mode) and record each change with actor, time, previous and new values (FR-032, FR-037). Implements `data-model.md` `Runtime Settings` → `audit.chain_enabled`
- [ ] T079 [US6] Implement the verification walk in `services/audit/chain.go`: batches of 1000 by sequence; report the first event whose hash does not match, whose `prev_hash` does not match the preceding hashed event, or whose sequence has a gap. Treat the first retained event as a boundary. Return `intact`, `checked` and `first_inconsistency` (FR-033, FR-034)
- [ ] T080 [US6] Add `POST /api/v1/admin/audit/verify` in `routers/api/v1/admin/audit.go` and a verify action in `routers/web/admin/audit.go` and `templates/admin/audit/`. Non-admins get 404 (FR-015)
- [ ] T081 [US6] Add verification strings to `options/locale/locale_en-US.json` only

**Checkpoint**: User Story 6 works alone. Tampering is detected and reported by position.

---

## Phase 9: User Story 7 - Service accounts are excluded from routine activity only (Priority: P3)

**Goal**: Flagged accounts drop routine events only. Privileged events and flag changes are always recorded.

**Independent Test**: Flag an account. Have it perform a routine action and a privileged action. Only the privileged action appears, and the flag change is recorded with the admin as actor.

### Tests for User Story 7 ⚠️

- [ ] T082 [US7] Add integration test `tests/integration/audit_service_account_test.go` (**new**) that uses a test-only routine action (research §12, the catalog has none) to assert the routine event is skipped, the privileged event is recorded, and the flag change is recorded

### Implementation for User Story 7

- [ ] T083 [US7] Create `models/audit/service_account.go` (**new**) with the flag struct and lookup. Implements `data-model.md` `audit_service_account.user_id`, `audit_service_account.flagged_by`, `audit_service_account.flagged_unix`
- [ ] T084 [US7] In `services/audit/event.go`, skip recording when the actor is flagged and the action is not in the privileged catalog. Privileged actions are always recorded (FR-036)
- [ ] T085 [US7] Add flag and unflag catalog entries to `models/audit/action.go` and record each change with the admin as actor (FR-037)
- [ ] T086 [US7] Add `PUT`/`DELETE /api/v1/admin/audit/service-accounts/{user}` in `routers/api/v1/admin/audit.go`, plus the web toggle in `routers/web/admin/audit.go` and `templates/admin/audit/`
- [ ] T087 [US7] Add service-account strings to `options/locale/locale_en-US.json` only

**Checkpoint**: User Story 7 works alone. Routine activity is excluded and privileged activity is not.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Generated artifacts, checks and validation across all stories

- [ ] T088 Run `make generate-swagger` after the API changes in `routers/api/v1/admin/audit.go`, `routers/api/v1/org/audit.go` and `modules/structs/audit.go`, and commit the regenerated spec
- [ ] T089 Run `make test-migration` for migrations 370 to 372 (`modelmigration/v29/`)
- [ ] T090 Run `make fmt` after the `.go` edits, then `make lint-go` and `make lint-templates` for changed files. Fix causes, not linters
- [ ] T091 [P] Add the current year `2026` copyright header to every new `.go` file (`models/audit/chain.go`, `models/audit/destination.go`, `models/audit/legal_hold.go`, `models/audit/purge.go`, `models/audit/sensitive.go`, `models/audit/service_account.go`, `services/audit/redact.go`, `services/audit/chain.go`, `services/audit/retention.go`, `services/audit/stream.go`, `services/audit/stream_https.go`, `services/audit/stream_syslog.go`, `services/audit/probe.go`, `modules/structs/audit.go`, `routers/api/v1/admin/audit.go`, `routers/api/v1/org/audit.go`, migrations 370 to 372)
- [ ] T092 [P] Confirm `options/locale/` changes are in `locale_en-US.json` only (AGENTS.md)
- [ ] T093 Run `make lint-js` and `make lint-css` if any TypeScript or CSS changed
- [ ] T094 Walk through `quickstart.md` scenarios 1 to 10 against a running build and note any failure. Run `make help` to list targets
- [ ] T095 Prepare the PR description: what and why only, under 1000 characters, no headings, `Fixes:` with the issue URL, `Assisted-by` trailer. For UI changes, add before and after dark-theme screenshots at 4x, cropped with padding, embedded at half CSS size. Do not open the PR without confirmation
- [ ] T096 Outside this repository: prepare the `[audit] COMPLIANCE_ENABLED` cheat-sheet change for the docs repository (`docs/development.md`). Not a code task here

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories
- **User Stories (Phase 3 to 9)**: Depend on Foundational. Run in priority order (US1, US2, US5, US3, US4, US6, US7). Stories US1, US2 and US5 can run in parallel after Phase 2 if staffed
- **Polish (Phase 10)**: Depends on the stories being delivered

### User Story Dependencies

- **US1 (P1)**: Needs Phase 2. No dependency on other stories. Its call-site conversion (T021 to T025) is the largest task group
- **US2 (P1)**: Needs Phase 2 (`sequence`). Independent of US1 for delivery; needs US1 events to test end to end
- **US5 (P1)**: Needs Phase 2 (built-in redaction). Independent of US1 and US2
- **US3 (P2)**: Needs US1 (query, filters) and US2 (destination model and sender)
- **US4 (P2)**: Needs Phase 2 and US1 (query/export helpers for the hold view)
- **US6 (P3)**: Needs Phase 2 (`sequence`, `ClaimSequence`) and US4 (retention boundary test)
- **US7 (P3)**: Needs Phase 2 and US1 (events to filter)

### Within Each User Story

- Tests are written and fail before implementation
- Models before services; services before routes and pages
- Core implementation before integration
- Story complete and tested before moving on

### Parallel Opportunities

- T002 can run alongside T001's baseline check
- T008, T009, T010 are different files
- T028 and T029 are different files; T034 and T035 are different files
- T043 and T044 belong to one story; T054 is a separate e2e file
- T062 is a separate test file
- T074 is a separate test file
- T091 and T092 are different concerns

---

## Parallel Example: User Story 2

```bash
# Tests first (different files):
Task: "Unit tests for RFC 5424 framing in services/audit/stream_syslog_test.go"
Task: "Unit tests for backoff and stall in services/audit/stream_test.go"

# Senders (different files, after models and validation):
Task: "HTTPS sender in services/audit/stream_https.go"
Task: "Syslog sender in services/audit/stream_syslog.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL: blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Test User Story 1 independently (quickstart scenarios 1, 2, 10)
5. Demo if ready

### Incremental Delivery

1. Setup + Foundational: fail-closed recording and redaction work
2. Add US1: query and export (MVP)
3. Add US2 and US5: SIEM streaming and secret checks (both P1)
4. Add US3 and US4: org scope, retention and holds (P2)
5. Add US6 and US7: hash chain and service accounts (P3)
6. Each story adds value without breaking the earlier ones

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group

### Decisions made without a reviewer

Nobody was available to answer, so these choices were made here. Each follows plan.md and research.md unless noted.

- **D1 Test tasks included.** The template makes tests optional unless requested. plan.md (Testing) and quickstart.md (Automated checks) request them, so they are included.
- **D2 Phase order follows spec priority.** P1 stories are US1, US2, US5 (spec order), then P2 (US3, US4), then P3 (US6, US7). Phase numbers therefore do not match story numbers.
- **D3 Redaction core is foundational.** Every stored event passes through it (FR-008), so it is in Phase 2. The admin list and URL scrubbing are in US5.
- **D4 Existing admin audit URLs are kept.** The code routes are `/admin/audit_logs` and `/org/{org}/settings/audit_logs`. contracts/http-api.md names `/admin/audit`, which does not match the code. Existing URLs are unchanged. New web pages use the contract's `/admin/audit/…` and `/org/{org}/settings/audit/…`. The contract should be corrected in the security review. Per FR-038, these existing surfaces are gated when compliance is off.
- **D5 Service-account exclusion is built but matches nothing yet** (research §12). It is tested with a test-only routine action. Whether routine types belong in 1.29 is still open (research §14, item 5).
- **D6 Call-site inventory is not a new file.** T021 records the after-commit list in the PR description, so no extra Markdown document is added under `specs/`.
- **D7 Routine-action catalog is untouched.** No new routine action types are invented.

### Open items for the security review (from research.md §14)

- Fail-closed scope for post-commit notifier sites (T021, T025)
- Exact (not substring) sensitive-field matching (T046)
- Stream start point at the current sequence (T031)
- Retention default of 365 in compliance mode (T064)
- Routine-event exclusion with no routine types (T084)
