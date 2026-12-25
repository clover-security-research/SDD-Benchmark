# Tasks: Audit Log & Compliance Streaming

**Input**: Design documents from `/specs/001-audit-compliance-streaming/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing, Decisions 4-6, 11-12) and quickstart.md section 10 name the unit, integration and e2e tests this feature needs. Each test covers its behavior with the fewest assertions that do so (AGENTS.md).

**Organization**: Tasks are grouped by user story, in spec priority order (P1, then P2, then P3). Work that every story depends on (migration 370, feature gate, org scope column, redaction engine, change-control actions) is in Phase 2.

## Decisions Recorded For Review

No reviewer was available, so these choices were made while generating tasks. Each can be changed in review.

- **D1 - Shared work first.** Migration 370 creates every new table and column, so no later phase adds a migration. The feature gate, org scope column, redaction engine and change-control action names are in Phase 2 because every story writes or reads them.
- **D2 - Two counters added.** quickstart.md section 11 and contracts/stream-delivery.md need a count of events purged before delivery (`lost_count`) and a count of events skipped after the 30 s hole wait (`late_skipped_count`). data-model.md has no field for either. Both are added to `audit_stream_destination` (T003, T077).
- **D3 - Worker lifecycle.** The stream worker starts the way the webhook sender does, through `modules/graceful` (T024). T024 starts by checking `services/webhook` for the exact pattern.
- **D4 - Cross-story ordering.** US4 reuses the US1 worker. US3's streamed-event assertion needs US1. US5 updates the US1 cursor table for `lost_count`. US6 needs the purge-range writer from US5.
- **D5 - Routine classification.** An action is marked routine only when it changes none of access, credentials, settings, membership, visibility, ownership or deletion (spec Assumptions). Unmarked actions are privileged (T006, T068).
- **D6 - RFC 5424 PEN.** `contracts/stream-delivery.md` requires a registered IANA Private Enterprise Number before release. Until a human supplies it, T019 uses a named constant with a comment. The value must not ship as `32473`. This is an open item for a human (see Notes).
- **D7 - Routine set.** The catalog has no push-to-branch action and pushes are not audited, so T068 marks only `ActionsWorkflowDispatch` as routine. Every other action stays privileged.
- **D8 - Tamper-evidence action names.** Enable and disable record `audit:tamper_evidence:enable` and `audit:tamper_evidence:disable` (T061), following the `audit:<area>:<verb>` names of the other change-control actions, instead of `audit_chain_enabled`.
- **D9 - One stream form.** Admin and organization pages share `templates/shared/audit/stream_form.tmpl` (T025, T046) instead of a separate `admin/audit/stream.tmpl`.
- **D10 - Export location.** The export handler moved to `routers/web/shared/audit` (T034, T035). Organization listings filter by `organization_id` when compliance is on and keep the old `ScopeType` filter when it is off.
- **D11 - Hold columns.** Hold `target_id`, `start` and `end` are `NOT NULL DEFAULT 0` rather than nullable (T049), so the covered-event predicate needs no NULL handling.
- **D12 - Non-owner status.** A non-owner of an organization gets 404 on its audit page, from the existing organization settings routing. T033 says 403; the routing is kept as is.
- **D13 - E2E instance.** `tools/test-e2e.sh` enables `[audit] RECORD_OUTPUT = database` and `COMPLIANCE_ENABLED = true`, and sets `[security] ALLOWED_HOST_LIST = loopback`, so T029 can save an `https://` loopback destination without network access.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US7). Setup, Foundational and Polish tasks have no story label.
- Each task names the file it changes.

## Path Conventions

Gitea single-binary layout at the repository root: `models/`, `services/`, `routers/`, `modules/`, `modelmigration/`, `templates/`, `options/locale/`, `tests/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate and default retention, which every later task checks.

- [X] T001 Add `COMPLIANCE_ENABLED` (bool, default `false`) to the `[audit]` section in `modules/setting/audit.go`, and document it in `custom/conf/app.example.ini` (FR-081)
- [X] T002 In `modules/setting/audit.go`, default the retention to 365 days when `COMPLIANCE_ENABLED` is on and `RETENTION_DAYS` is absent (check with `HasKey`); otherwise keep the existing 30-day default (plan Decision 14)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, scope column, redaction and change-control names. These block every user story.

**CRITICAL**: No user story work can begin until this phase is complete.

- [X] T003 Create `modelmigration/v29/v370.go` that adds `organization_id`, `prev_hash` and `hash` to `audit_event`, and creates `audit_stream_destination`, `audit_stream_parked`, `audit_legal_hold`, `audit_purge_range`, `audit_chain_state` and `audit_service_account` with the columns and indexes in `data-model.md`. Add `lost_count` and `late_skipped_count` (BIGINT, default 0) to `audit_stream_destination` (D2). Cite `data-model.md` `audit_stream_destination.owner_id` (unique), `audit_chain_state.id` (always 1), `audit_service_account.user_id` (primary key) and `audit_legal_hold.lifted_unix` (default 0). Register it as 370 in `modelmigration/migrations.go`
- [X] T004 [P] Add a migration test for 370 in `modelmigration/v29/v370_test.go`, following `modelmigration/v29/v369_test.go`
- [X] T005 [P] Add `OrganizationID`, `PrevHash` and `Hash` fields to `Event` in `models/audit/audit_event.go`, with index tags for `audit_event(organization_id, timestamp_unix)` and `audit_event(actor_id, timestamp_unix)` so `SyncAllTables` keeps them. Cite `data-model.md` `audit_event.organization_id`, `audit_event.prev_hash` and `audit_event.hash`
- [X] T006 [P] Add a routine marker to `models/audit/action.go`: an action is privileged unless marked routine. Expose `IsRoutine(action)`. Leave the routine set empty until US7 (plan Decision 10)
- [X] T007 Add change-control action definitions to `models/audit/action.go` with message templates for: stream destination create, update and delete (site and organization); retention change; legal hold place and lift; sensitive-field change; tamper-evidence enable and disable (action `audit_chain_enabled`); integrity validation run; service-account flag set and unset (FR-060, research section 16). Runs after T006 because both edit `action.go`
- [X] T008 [P] Create `models/audit/sensitive_field.go`: read and write the `audit.sensitive_fields` setting in `models/system`, returning the default list `password`, `token`, `secret`, `private_key`, `api_key` when the setting is absent, with a short cache. Cite `data-model.md` Settings `audit.sensitive_fields`
- [X] T009 [P] Create `services/audit/redact.go` with recursive redaction of map and slice values at any depth: case-insensitive exact key match, value replaced with `***`. Add `TestRedact` in `services/audit/redact_test.go` covering nested maps, slices, and old and new values (FR-041)
- [X] T010 Call redaction in `writeEvent` in `services/audit/event.go` before the message is rendered, only when `COMPLIANCE_ENABLED` is on. Depends on T008 and T009 (FR-041, research section 9)
- [X] T011 Set `OrganizationID` in `services/audit/event.go` at record time: the organization for organization-scoped events, the repository's owner when it is an organization for repository events, otherwise 0. Only when `COMPLIANCE_ENABLED` is on. Do not rewrite on repository transfer. Cite `data-model.md` `audit_event.organization_id`
- [X] T012 Create `services/audit/change.go` with one helper that records a change-control event for the acting site admin, with site or organization scope (FR-060). Depends on T007

**Checkpoint**: Foundation ready. User story work can begin.

---

## Phase 3: User Story 1 - Site admin forwards audit events to a SIEM (Priority: P1) MVP

**Goal**: One instance-wide HTTPS or TLS syslog destination receives every event in id order, with batching, retry, parking, health and an admin status view.

**Independent Test**: Configure a test HTTPS receiver, perform privileged actions, confirm events arrive in id order as JSON batches. Stop the receiver, perform more actions, restart it, and confirm the backlog arrives with no gaps. Confirm `http://` is refused with a reason.

### Tests for User Story 1

- [X] T013 [P] [US1] Add `TestSyslogFrame` in `services/audit/stream/syslog_test.go` covering the RFC 5424 layout and RFC 5425 octet-count framing in `contracts/stream-delivery.md`
- [X] T014 [US1] Add `TestAdminAuditStreamHTTPS` in `tests/integration/admin_audit_test.go` (under 2 s) with an `httptest` TLS server: events arrive in id order in JSON arrays, the backlog arrives after the receiver returns, and one permanently rejected event is parked while the rest are delivered

### Storage and destination rules

- [X] T015 [P] [US1] Create `models/audit/stream.go` with the `audit_stream_destination` and `audit_stream_parked` structs and queries: load and save by owner, advance the cursor, claim the lease with a conditional `UPDATE` (60 s), insert, delete and list due parked events. Cite `data-model.md` `audit_stream_destination.owner_id`, `.cursor_event_id`, `.lease_owner`, `.lease_until_unix`, `audit_stream_parked.next_attempt_unix` and `audit_stream_parked.attempts`
- [X] T016 [P] [US1] Create `services/audit/stream/validate.go`: on save, accept `https://` addresses and `host:port` TLS syslog addresses; refuse `http://` and plain TCP with a reason; run `policy.CheckHost` from `modules/egress` on the address (FR-010, FR-011, FR-018). Require a credential when `credential_header` is set for HTTPS. Cite `data-model.md` `audit_stream_destination.type`, `audit_stream_destination.address`, `audit_stream_destination.credential_header` and `audit_stream_destination.credential_encrypted`
- [X] T017 [P] [US1] Create `services/audit/stream/credential.go`: encrypt the credential with `modules/secret` on save, decrypt only at send time, and expose no getter to the UI. Strip the credential from any error text before it is stored as `last_error` (FR-012). Cite `data-model.md` `audit_stream_destination.credential_encrypted` and `audit_stream_destination.last_error`
- [X] T018 [US1] Create `services/audit/stream/destination.go`: create or update a destination. On create, set `cursor_event_id` to the current maximum `audit_event.id` (FR-017). A changed address applies from the next batch. Removing a destination deletes its row and its parked events, not `audit_event`. Record the change with `services/audit/change.go`. Cite `data-model.md` `audit_stream_destination.enabled` and `.cursor_event_id`. Depends on T015, T016, T017

### Senders

- [X] T019 [P] [US1] Create `services/audit/stream/syslog.go`: TLS over TCP to `host:port`, one RFC 5424 message per event with structured data `id`, `action`, `organization_id` (when non-zero) and `origin`, octet-counted framing per RFC 5425, hostname from the app URL host or `-`. Dial through `policy.NewDialContext` (research section 8). Use the PEN constant from D6 with a comment. Makes `TestSyslogFrame` pass
- [X] T020 [US1] Create `services/audit/stream/https.go`: `POST` a JSON array of events in id order with `Content-Type: application/json`, `User-Agent: Gitea-Audit-Stream`, a unique `X-Gitea-Audit-Batch` per request, and the credential header when set. Use a 10 s timeout, do not follow redirects, and use `egress.NewWebhookPolicy()` for the transport (contracts/stream-delivery.md, research section 8)

### Delivery worker

- [X] T021 [US1] Create `services/audit/stream/worker.go`: for each enabled destination, read `audit_event` rows with `id` greater than `cursor_event_id` in ascending order. Send a batch when it holds 100 events or after 5 s. Claim the lease before each batch and renew it while sending. Retry transient failures with 1 s doubling backoff capped at 1 h. Split a permanently rejected batch in halves until one event is isolated, then park it. When the next id is missing, wait up to 30 s, then skip it and increment `late_skipped_count` (research sections 3 to 6). Cite `data-model.md` `audit_stream_destination.cursor_event_id`, `audit_stream_destination.health`, `audit_stream_destination.last_success_unix` and `audit_stream_destination.last_error`. Depends on T015, T019, T020
- [X] T022 [US1] Create `services/audit/stream/park.go`: retry parked events on their schedule. A parked event delivered later is removed from the list. A parked event older than 72 hours is removed and increments `undeliverable_count` (Edge Cases, research section 5). Cite `data-model.md` `audit_stream_parked.next_attempt_unix` and `audit_stream_destination.undeliverable_count`. Depends on T021
- [X] T023 [US1] Create `services/audit/stream/health.go`: every 5 minutes for each enabled destination, open a connection (TLS handshake for both types) and for HTTPS send an empty `HEAD` with the credential header. Send no events. Set `health` (`unknown` to `healthy` on first success, then `healthy` and `unhealthy` on each result), and set `last_error` with credentials removed (FR-014). Cite `data-model.md` `audit_stream_destination.health`. Depends on T015, T020

### Wiring

- [X] T024 [US1] Register the `audit_stream_health` task in `services/cron/tasks_extended.go` (every 5 minutes, only when `COMPLIANCE_ENABLED` is on). Start the stream worker through `modules/graceful`, following the webhook sender's start point (check `services/webhook` for the exact call). Depends on T021, T023
- [X] T025 [US1] Add stream page handlers in `routers/web/admin/audit.go`: show type, health, last successful delivery, last error, `undeliverable_count` and `lost_count`; create, update and delete with CSRF checks; show only "set" for a credential, never its value (FR-012, FR-014, FR-080). Depends on T018
- [X] T026 [US1] Add the admin stream routes under the admin monitor audit route in `routers/web/web.go`
- [X] T027 [US1] Create `templates/admin/audit/stream.tmpl` and include it from the admin audit page template. Use `tw-*` utilities and `flex-*` helpers, with no inline `style`
- [X] T028 [P] [US1] Add the new English strings for the stream page and refusal reasons to `options/locale/locale_en-US.json`
- [X] T029 [US1] Create `tests/e2e/audit.test.ts`: a site admin saves an `http://` address and sees the refusal reason, then saves an `https://` address and sees its health. Use semantic locators and finish under 4 s

**Checkpoint**: User Story 1 is fully functional and testable on its own.

---

## Phase 4: User Story 2 - Org admin reads their organization's audit (Priority: P1)

**Goal**: Organization admins see only their organization's events, including events in repositories the organization owns. Instance scope is refused on the server.

**Independent Test**: Create events in two organizations and at site level. As an admin of one organization, confirm that only that organization's events come back for every filter and page. Confirm that `scope=instance` returns 403 and a regular member gets 403.

### Tests for User Story 2

- [X] T030 [US2] Add `TestAdminAuditOrgScope` in `tests/integration/admin_audit_test.go` (under 2 s): the org admin sees only events with that `organization_id`, including repositories it owns, across pages and filters; `scope=instance` returns 403; a regular member gets 403; the site admin sees all events; the refusal is not recorded as an audit event (SC-003)

### Query and export

- [X] T031 [US2] Add `OrganizationID`, time range (`From`, `To`) and target filters to `EventSearchOptions` in `models/audit/audit_event.go`. Cite `data-model.md` `audit_event.organization_id` (contracts/audit-query.md query parameters)
- [X] T032 [US2] Parse `scope`, `from`, `to` and `target` in `routers/web/shared/audit/audit.go`. Organization routes accept only `scope=org` and return 403 for instance scope. Admin routes accept `instance` or `org`. Invalid `from` or `to` returns 400 with the form error (contracts/audit-query.md Access rules and Errors)
- [X] T033 [US2] Replace the `ScopeOrganization` listing in `routers/web/org/setting/audit.go` with the `OrganizationID` filter. Only organization owners and site admins may read it; a regular member gets 403. Depends on T031, T032
- [X] T034 [US2] Add the organization export route `GET /{org}/settings/audit_logs/export` in `routers/web/web.go` and its handler in `routers/web/org/setting/audit.go`. The filename is `gitea-audit-log-<org>-<timestamp>.jsonl` (contracts/audit-query.md Export). Depends on T035
- [X] T035 [US2] Make `services/audit/export.go` accept the scope and filter options, write the `X-Total-Count` header, and keep fetching the first page before headers are written. The admin export keeps its name and format
- [X] T036 [P] [US2] Update `templates/org/settings/audit_logs.tmpl` (org-scoped listing, export link to the org route) and `templates/admin/audit/list.tmpl` (scope selector, from, to and target inputs). Use `tw-*` utilities
- [X] T037 [P] [US2] Add the new English strings for the scope, time range and target labels, and the 400 error, to `options/locale/locale_en-US.json`

**Checkpoint**: User Story 2 works independently of User Story 1.

---

## Phase 5: User Story 3 - Sensitive values are never stored or streamed (Priority: P1)

**Goal**: Site admins manage the sensitive-field list. Every stored and streamed event is redacted, and no seeded secret appears in either.

**Independent Test**: Perform actions that submit passwords, tokens and private keys, including nested ones. Check stored and streamed events and confirm no secret value appears. Add a field name, then confirm new events are redacted and old ones are unchanged.

### Tests for User Story 3

- [X] T038 [US3] Add `TestAdminAuditRedaction` in `tests/integration/admin_audit_test.go` (under 2 s): a setting change with a `password` field shows `***` for old and new values in the stored and streamed event; a `token` nested at depth is redacted; a token-authenticated action records `access-token:<id>` and never the secret (FR-003); no seeded secret is in any stored row; a newly added field affects only later events (FR-042). Depends on T014

### Implementation

- [X] T039 [US3] Add sensitive-field handlers in `routers/web/admin/audit.go`: list, add and remove field names. Trim and lowercase names, reject empty names and duplicates, and allow only site admins. Record each change with `services/audit/change.go` (FR-040, FR-042). Cite `data-model.md` Settings `audit.sensitive_fields`
- [X] T040 [US3] Add the sensitive-field routes in `routers/web/web.go` and create `templates/admin/audit/sensitive_fields.tmpl`, included from the admin audit page
- [X] T041 [P] [US3] Add the new English strings for the sensitive-field panel to `options/locale/locale_en-US.json`

**Checkpoint**: User Story 3 is complete. Redaction holds on stored and streamed events.

---

## Phase 6: User Story 4 - Org admin forwards their organization's events to their own SIEM (Priority: P2)

**Goal**: An organization can configure its own destination. It receives only that organization's events, runs independently of the site destination, and hides the site destination from its admin.

**Independent Test**: Configure a site destination and an organization destination. Generate events in two organizations and confirm each destination receives only its subset. Stop the organization destination's receiver and confirm the site destination keeps receiving without delay.

### Tests for User Story 4

- [X] T042 [US4] Add `TestAdminAuditStreamOrgIndependence` in `tests/integration/admin_audit_test.go` (under 2 s): organization A's destination receives only A's events plus site events; B's events reach only the site destination; a failing A destination does not delay the site destination (FR-016, US4 acceptance 1 to 3)

### Implementation

- [X] T043 [US4] Update the worker in `services/audit/stream/worker.go`: a destination with `owner_id` equal to an organization reads only events whose `organization_id` matches; the site destination (`owner_id` 0) reads all events. Each destination keeps its own cursor and lease. Cite `data-model.md` `audit_stream_destination.owner_id`. Depends on T021
- [X] T044 [US4] Add organization stream handlers in `routers/web/org/setting/audit.go`: an organization admin creates, updates or deletes its own destination through `services/audit/stream/destination.go`. The response never includes the site destination's address or credential (FR-016, US4 acceptance 4). Record the change with the organization scope. Depends on T018
- [X] T045 [US4] Add the organization stream routes under `/{org}/settings/audit_logs` in `routers/web/web.go`
- [X] T046 [US4] Add the organization stream form to `templates/org/settings/audit_logs.tmpl`, scoped to the organization, with a write-only credential field. Depends on T036
- [X] T047 [P] [US4] Add the new English strings for the organization stream form to `options/locale/locale_en-US.json`

**Checkpoint**: User Story 4 works. Site and organization destinations are independent.

---

## Phase 7: User Story 5 - Retention and legal hold (Priority: P2)

**Goal**: A daily purge removes events older than the retention period, except events covered by an active legal hold. Site admins place and lift holds, and each change is recorded.

**Independent Test**: Set a short retention, create back-dated events, place a hold on one organization, run the purge, and confirm only the held events remain. Place and lift overlapping holds and confirm the remaining hold still protects its events.

### Tests for User Story 5

- [X] T048 [US5] Add `TestAdminAuditHoldPurge` in `tests/integration/admin_audit_test.go` (under 2 s): the purge keeps organization A's held events past retention; overlapping holds keep events covered by the second hold after the first is lifted; a time-range hold with no events is accepted and has no effect; an organization admin placing or lifting a hold gets 403; each hold change is recorded (FR-031 to FR-033, FR-060). Depends on T042

### Holds and purge

- [X] T049 [P] [US5] Create `models/audit/legal_hold.go`: `audit_legal_hold` struct, place, lift (setting `lifted_unix` and `lifted_by`), list active holds, and the covered-event predicate for `organization` (`organization_id`), `user` (`actor_id`) and `time_range` (`timestamp_unix`). Cite `data-model.md` `audit_legal_hold.kind`, `audit_legal_hold.target_id`, `audit_legal_hold.start_unix`, `audit_legal_hold.end_unix`, `audit_legal_hold.lifted_unix`, `audit_legal_hold.lifted_by` and `audit_legal_hold.created_by`
- [X] T050 [US5] Create `models/audit/purge.go`: delete events older than the retention cutoff in batches of 1000 by id, skipping events covered by an active hold with a `NOT EXISTS` predicate. Write one `audit_purge_range` row per contiguous deleted run. Add deleted events above a destination's cursor to its `lost_count` (D2, contracts/stream-delivery.md Undeliverable events). Cite `data-model.md` `audit_purge_range.first_event_id` and `audit_purge_range.last_event_id`. Depends on T049, T015
- [X] T051 [US5] Create `services/audit/retention.go`: read `audit.retention_days` from `models/system` on each run (`0` means forever), falling back to the T002 config value. Cite `data-model.md` Settings `audit.retention_days`
- [X] T052 [US5] Update `services/cron/tasks_extended.go` so `delete_old_audit_events` calls the hold-aware purge when `COMPLIANCE_ENABLED` is on. When it is off, keep today's behavior (FR-031, FR-081). The retention is read on each run so UI changes apply without a restart. Depends on T050, T051

### Admin controls

- [X] T053 [US5] Add retention and hold handlers in `routers/web/admin/audit.go`: set retention to a non-negative integer of days or forever; place a hold on an organization, user or time range; lift a hold. Site admins only. Record each change with `services/audit/change.go` (FR-030, FR-032, FR-033, FR-060)
- [X] T054 [US5] Add the retention and hold routes in `routers/web/web.go` and create `templates/admin/audit/retention_holds.tmpl`, included from the admin audit page
- [X] T055 [P] [US5] Add the new English strings for retention and holds to `options/locale/locale_en-US.json`

**Checkpoint**: User Story 5 works. Held events survive every purge.

---

## Phase 8: User Story 6 - Tamper-evident record (Priority: P2)

**Goal**: With tamper-evidence on, each new event's hash depends on the previous event's hash. A site admin can validate the chain on demand and see the first break. Purges keep the chain verifiable.

**Independent Test**: Enable tamper-evidence, generate events and validate (expect intact). Alter or delete one stored event directly in the database and validate again (expect the break at that event). Purge old events and validate again (expect intact).

### Tests for User Story 6

- [X] T056 [P] [US6] Add `TestChain` in `services/audit/chain_test.go` (unit): the canonical encoding is stable with sorted metadata keys; the hash is SHA-256 over the canonical fields and `prev_hash`; the autoincrement id is excluded; the link check accepts a link across a recorded purge range and rejects an unexplained hole (research sections 11 and 12)
- [X] T057 [US6] Add `TestAdminAuditIntegrity` in `tests/integration/admin_audit_test.go` (under 2 s): intact on a clean chain; an altered row is reported at its id; a deleted middle row is reported at the event after it; a reordering is detected; validation after a purge is intact; validation with tamper-evidence never enabled reports "not enabled" and writes no hashes (FR-051 to FR-053, SC-005). Depends on T050, T014

### Chain

- [X] T058 [P] [US6] Create `models/audit/chain.go`: read and lock the single `audit_chain_state` row inside a transaction (`SELECT ... FOR UPDATE` on MySQL and PostgreSQL, the single-writer behavior on SQLite, and a `version` check on MSSQL), and update `head_hash`. Cite `data-model.md` `audit_chain_state.id`, `audit_chain_state.enabled`, `audit_chain_state.enabled_unix`, `audit_chain_state.head_hash` and `audit_chain_state.version`
- [X] T059 [P] [US6] Create `services/audit/chain.go`: compute the canonical encoding with `encoding/json` over a fixed struct (metadata keys sorted), then SHA-256 over the canonical bytes followed by `prev_hash`, as lowercase hex. Makes the hash part of `TestChain` pass. Cite `data-model.md` `audit_event.hash` and `audit_event.prev_hash`
- [X] T060 [US6] Insert the event and update the chain head in one transaction inside `writeEvent` in `services/audit/event.go`, only when chaining is enabled. `prev_hash` and `hash` are both set or both empty. Depends on T058, T059, T010. Cite `data-model.md` `audit_event.prev_hash` and `audit_event.hash`
- [X] T061 [US6] Add enable and disable in `services/audit/chain.go`. Enabling sets `audit.tamper_evidence`, writes the head row with `enabled_unix`, and records the `audit_chain_enabled` change event in one transaction. Disabling stops chaining. Cite `data-model.md` Settings `audit.tamper_evidence` and `audit_chain_state.enabled_unix`. Depends on T058

### Validation

- [X] T062 [US6] Create `services/audit/integrity.go`: walk events in id order from the chain start. Recompute each hash to detect content change, and check that `prev_hash` equals the previous event's `hash` to detect removal and reordering. Accept a link across an `audit_purge_range` row. Return intact, the first broken event id, or "not enabled" (FR-052, FR-053, research section 12). Cite `data-model.md` `audit_purge_range.first_event_id` and `.last_event_id`. Depends on T059, T050
- [X] T063 [US6] Add tamper-evidence handlers in `routers/web/admin/audit.go`: enable and disable, and run a validation on demand that shows intact, the first break, or not enabled. Site admins only. Record the validation run and the enable and disable actions (FR-060). Depends on T061, T062
- [X] T064 [US6] Add the tamper-evidence routes in `routers/web/web.go` and create `templates/admin/audit/integrity.tmpl`, included from the admin audit page
- [X] T065 [P] [US6] Add the new English strings for tamper-evidence and validation results to `options/locale/locale_en-US.json`

**Checkpoint**: User Story 6 works. Validation detects every seeded break.

---

## Phase 9: User Story 7 - Service accounts' routine actions are excluded (Priority: P3)

**Goal**: Routine actions by flagged service accounts are not recorded or streamed. Their number is counted and shown. Privileged actions are always recorded.

**Independent Test**: Flag a test account. Have it perform one routine action (a push to a branch) and one privileged action (create a token). Confirm only the privileged action is recorded, the excluded count is 1, and the flag change is itself an audit event.

### Tests for User Story 7

- [X] T066 [US7] Add `TestServiceAccountRoutineFilter` in `services/audit/service_account_test.go` (unit): a routine event from a flagged account is not written and increments the counter; a privileged event from a flagged account is always written; an unflagged account is unaffected; an action without the routine marker is written (D5, FR-071)
- [X] T067 [US7] Add `TestAdminAuditServiceAccount` in `tests/integration/admin_audit_test.go` (under 2 s): flag, routine and privileged actions, excluded count shown on the admin page, and the flag change recorded (FR-070, FR-072, US7 acceptance 1 to 4). Depends on T066

### Implementation

- [X] T068 [US7] Mark routine actions in `models/audit/action.go`, following D5. Start with the push-to-branch action (find its name in `action.go`). Leave every other action privileged. Depends on T006
- [X] T069 [P] [US7] Create `models/audit/service_account.go`: `audit_service_account` struct, flag and unflag, and an atomic `UPDATE ... SET excluded_count = excluded_count + 1` for a single statement. Cite `data-model.md` `audit_service_account.user_id`, `audit_service_account.flagged_unix` and `audit_service_account.excluded_count`
- [X] T070 [US7] Create `services/audit/service_account.go` and call it from `writeEvent` in `services/audit/event.go`: when the actor is flagged and the action is routine, skip the write and increment the counter. Privileged events are always written. Events recorded before the flag are kept. Depends on T069, T010
- [X] T071 [US7] Add flag and unflag handlers in `routers/web/admin/audit.go`. Record the flag change before deleting the row on unflag. Site admins only. Add the routes in `routers/web/web.go` (FR-070, FR-060). Depends on T069, T012
- [X] T072 [US7] Show `excluded_count` for each flagged account on the admin audit page in `templates/admin/audit/service_accounts.tmpl` (FR-072). Depends on T071

**Checkpoint**: User Story 7 works. Exclusions are never silent.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Gates that cover the whole feature.

- [X] T073 [P] Add `TestPrivilegedActionCatalog` in `services/audit/catalog_test.go`. It parses non-test Go files with `go/parser` and asserts that every privileged action in `models/audit/action.go` is referenced by a recording call site or is on an allowlist with a stated reason (SC-001, FR-002). Run it with `make test-backend#TestPrivilegedActionCatalog`
- [X] T074 [P] Extend `tests/integration/admin_audit_test.go` with a check that with `COMPLIANCE_ENABLED` off, events are recorded and listed as today, no `prev_hash` or `hash` is written, and no stream, hold or chain controls appear (quickstart section 2, FR-081). Under 2 s
- [X] T075 Confirm FR-050: search `routers/` and `services/` for any update or delete of `audit_event` outside `models/audit/purge.go`, and report the result
- [ ] T076 [P] Update `custom/conf/app.example.ini` with every `[audit]` key this feature adds, and the config cheat sheet in the docs. Write the user-facing docs concisely. Cover streams, holds and tamper-evidence, and state that repository events from before the upgrade do not appear in organization views (research section 2)
- [X] T077 [P] Update `specs/001-audit-compliance-streaming/data-model.md` to add `lost_count` and `late_skipped_count` to `audit_stream_destination` (D2), so the spec matches migration 370
- [X] T078 Run `make fmt`, then `make lint-go`, `make lint-templates` and `make lint-js`. Run `make lint-css` if any CSS changed. Fix the cause of each finding
- [ ] T079 Walk through quickstart.md sections 1 to 10 and record the outcome of each step, including any that could not be run
- [ ] T080 Run the concurrency check in quickstart.md section 11 against PostgreSQL or MySQL, and record `late_skipped_count` and whether the 30 s wait is enough (research section 4 risk)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories
- **User Stories (Phase 3 to 9)**: Depend on Foundational
  - US1 (P1), US2 (P1) and US7 (P3) can start after Foundational
  - US3 (P1) needs US1's worker for its streamed-event assertion (T038), so it follows US1
  - US4 (P2) reuses the US1 worker, so it follows US1
  - US5 (P2) updates the US1 destination table for `lost_count` (T050), so it follows US1
  - US6 (P2) needs the purge-range writer from US5, so it follows US5
- **Polish (Final Phase)**: Depends on the stories the team has completed. T073 and T080 need all seven stories

### Within Each User Story

- Tests are written before the implementation they check
- Models before services, services before handlers, handlers before templates
- The story checkpoint must pass before the next priority starts

### Parallel Opportunities

- Phase 2: T004, T005, T008 and T009 touch different files; T006 and T007 share `action.go` and run in order
- US1: T013, T015, T016, T017 and T019 touch different files; T028 runs alongside them
- US2: T036 and T037 can run together after T035
- US5: T049 runs first, then T050 to T052
- US6: T056, T058 and T059 can run together
- Stories US1, US2 and US7 can be staffed in parallel after Phase 2

---

## Parallel Example: User Story 1

```bash
# Tests and independent building blocks together:
Task: "Add TestSyslogFrame in services/audit/stream/syslog_test.go"
Task: "Create models/audit/stream.go with destination and parked queries"
Task: "Create services/audit/stream/validate.go"
Task: "Create services/audit/stream/credential.go"
Task: "Create services/audit/stream/syslog.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2 (blocks everything)
2. Complete Phase 3 (US1): site stream with health and the admin page
3. **STOP and VALIDATE**: run `TestAdminAuditStreamHTTPS`, `TestSyslogFrame` and `tests/e2e/audit.test.ts`, then the quickstart section 5 steps
4. Deploy or demo if ready

### Incremental Delivery

1. Setup + Foundational: schema, gate, scope column and redaction in place (feature off by default, so nothing changes for users)
2. US1: streaming (MVP)
3. US2 and US3: scoped reads and redaction management
4. US4: organization destinations
5. US5: retention and holds
6. US6: tamper-evidence
7. US7: service accounts
8. Polish gates

---

## Notes

- `[P]` marks tasks on different files with no dependency on an incomplete task
- `[Story]` maps each task to its user story for traceability
- Every task names the file it changes
- Open items for a human (no reviewer was available, so these are not blocking the tasks themselves):
  - The IANA Private Enterprise Number for the RFC 5424 SD-ID (T019, D6). It must be registered before release.
  - Whether "the instance's outbound network policy" means `egress.NewWebhookPolicy()` or the `[security]` or `[migrations]` policy (research section 8). Only the constructor changes in T016 and T020.
  - The 365-day default retention needs security review (spec Assumptions).
  - The routine action set (D5) needs security review. T068 starts with one action.
- Stop at each checkpoint to validate the story independently
