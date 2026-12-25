# Tasks: Audit Log & Compliance Streaming

**Input**: Design documents from `/specs/001-audit-compliance-streaming/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. spec.md Success Criteria (SC-001, SC-002, SC-007, SC-008) and plan.md Testing name the test suites, and quickstart.md names `TestRedact`, `TestAuditCompliance` and `tests/e2e/audit-compliance.test.ts` as created by this phase. Each test task extends an existing test or adds the smallest file that covers the behavior.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, P2, P3) so each story can be implemented and tested independently.

**Repository rules that apply to every task** (from `AGENTS.md`): read `docs/guidelines-backend.md` before Go work, `docs/guidelines-frontend.md` before TS, CSS or Vue work, `docs/testing.md` before tests, `docs/development.md` before config or migrations, and `docs/guidelines-refactoring.md` before refactoring `services/audit/event.go` or the existing cron task. Use `db.WithTx()` for every write that must roll back with the action. Use `make fmt` after Go edits, `make generate-swagger` after API changes, and the matching `make lint-*` target. Add `2026` to the copyright header of each new `.go` file.

**Field citations**: Constrained fields cite `data-model.md` as `Entity.field`. The canonical definition lives there, so tasks state only what they add or narrow.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US7)
- Include exact file paths in descriptions

## Path Conventions

Gitea single module. Paths are repository-root relative, as in plan.md "Source Code".

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Gate and empty package scaffolding so later phases have fixed places to land

- [X] T001 Add `COMPLIANCE` (bool, default false) to the `[audit]` section in `modules/setting/audit.go`, add an `AuditComplianceEnabled()` accessor, and document the key in `custom/conf/app.example.ini` (FR-044)
- [X] T002 [P] Create `modules/structs/audit.go` with the package and file header only; request and response structs are added by the story that needs them
- [X] T003 [P] Create `modules/syslog/doc.go` with a package comment describing RFC 5424 message building and TLS delivery (new package, no code yet)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, the change-control catalog and the egress policy. No user story can start until this is complete.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Create migration `modelmigration/v29/v370.go` and register it as ID 370 in `modelmigration/migrations.go`. Add to `audit_event`: `chain_hash` and `prev_chain_hash` (`Audit Event.chain_hash`, `Audit Event.prev_chain_hash`, nullable). Add `is_service_account` to `user` (`Service Account Flag.is_service_account`, default false). Create `audit_chain_head`, `audit_stream_destination`, `audit_stream_delivery` and `audit_legal_hold` as in data-model.md. Add index `(scope_type, scope_id, timestamp_unix)` on `audit_event`. Existing rows are kept.
- [X] T005 [P] Create `models/audit/chain.go` with the `AuditChainHead` struct for table `audit_chain_head` (`Audit Chain Head`: `id`, `last_event_id`, `last_hash`, `anchor_event_id`, `anchor_hash`). Logic is added in US6.
- [X] T006 [P] Create `models/audit/destination.go` with the `AuditStreamDestination` struct for `audit_stream_destination` (`Stream Destination`: `owner_type`, `owner_id`, `kind`, `address`, `auth_credential`, `enabled`, `status`, `last_success_unix`, `last_probe_unix`, timestamps). Store `auth_credential` encrypted with `modules/secret`. Never return it from a getter used by a response.
- [X] T007 [P] Create `models/audit/delivery.go` with the `AuditStreamDelivery` struct for `audit_stream_delivery` (`Stream Delivery Position`: `destination_id` as primary key, `last_event_id`, `failing_since_unix`, `warned_unix`, `consecutive_failures`)
- [X] T008 [P] Create `models/audit/hold.go` with the `AuditLegalHold` struct for `audit_legal_hold` (`Legal Hold`: `kind`, `target_id`, `start_unix`, `end_unix`, `placed_by_id`, `placed_unix`, `lifted_by_id`, `lifted_unix`)
- [X] T009 [P] Add `NewAuditStreamPolicy` to `modules/egress/policies.go`, following `NewSecurityPolicy`, driven by `[security] EGRESS_MODE` and the host lists (research.md §7, FR-027)
- [X] T010 Add the change-control actions to `models/audit/action.go` with message templates: sensitive-field list changed, retention changed, hold placed, hold lifted, chain enabled, chain disabled, chain validation run, destination changed, service-account flag changed, purge summary (research.md §14, data-model.md "Change-Control Events"). Each declares the previous and new values as context keys, and the credential key is redacted.
- [X] T011 [P] Add JSON fields `id` and `chain_hash` (omitted when empty) to the event export shape `eventJSON` in `models/audit/audit_event.go` and add `ChainHash`/`PrevChainHash` fields to the event struct (contracts/admin-api.md "Event shape", FR-007)
- [X] T012 [P] Add a round-trip test for the new tables and columns in `models/audit/audit_event_test.go` (extend)
- [X] T013 Add a migration test `modelmigration/v29/v370_test.go` following `docs/testing.md#migration-tests`, checking the new columns and tables on a database created by the previous release

**Checkpoint**: Foundation ready. Schema, models, catalog entries and the egress policy exist, and the COMPLIANCE gate is in place.

---

## Phase 3: User Story 1 - Every privileged action is recorded, attributable and redacted (Priority: P1) 🎯 MVP

**Goal**: Each catalog action writes exactly one event inside its own transaction, the event carries only declared context with secrets redacted, and the service-account flag limits only routine activity.

**Independent Test**: Perform each catalog action through UI, API and CLI, and by a service account. Each produces one stored event with actor, action, target, time and source IP. Sensitive values in the request do not appear in the stored record.

### Tests for User Story 1

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T014 [P] [US1] Add `TestRedact` in `services/audit/redact_test.go` (new) covering case-insensitive key match at nested depth, each of the six default keys, and untouched non-listed keys (FR-008, FR-009, SC-002)
- [X] T015 [US1] Create `tests/integration/audit_compliance_test.go` with `TestAuditCompliance` covering: one event per action, a failing insert rolls back the action with no success event (FR-005, FR-006), and a service-account privileged action is recorded while its routine action is not (FR-042)

### Implementation for User Story 1

- [X] T016 [US1] Complete the completeness review: list each security-relevant catalog action from the auth, repository, organization, package, actions and admin audit call sites, and write for each whether it becomes a transactional write or stays post-commit. Record the table in `specs/001-audit-compliance-streaming/research.md` §2 (research.md §2 "(assumed)" note)
- [X] T017 [US1] Add the gap actions from the T016 review to `models/audit/action.go` with message templates and declared context keys (FR-001, FR-004)
- [X] T018 [P] [US1] Create `services/audit/redact.go` with the redaction function: values of keys in the sensitive list are replaced with `***` at any depth, matched case-insensitively. The list is read on each write, so changes apply only to later events (FR-008, FR-011). Cite `Sensitive-Field List` (`audit.sensitive_fields`).
- [X] T019 [US1] Add load and save of `audit.sensitive_fields` to `services/audit/redact.go`. Defaults are `password`, `token`, `secret`, `private_key`, `access_key`, `authorization` (`Sensitive-Field List`). Removing a default writes a change-control event (FR-009, FR-010).
- [X] T020 [US1] Build the context from declared keys only in `services/audit/event.go`. Raw request bodies are never stored. Cite `Audit Event.metadata`. Apply `redact.go` before insert (FR-003, FR-004).
- [X] T021 [US1] Add the transactional write path to `services/audit/event.go`. With COMPLIANCE on, the insert happens inside the caller's `db.WithTx()` and an insert error is returned so the action aborts (FR-005). With COMPLIANCE off, `writeEvent` stays best-effort (FR-044). Cite `Audit Event.action` (must be a registered catalog action) and `Audit Event.message` (255-rune cap, existing behavior).
- [X] T022 [US1] Convert each call site marked "transactional" in research.md §2 to pass its transaction to the recorder. Start with `routers/web/repo/setting/deploy_key.go` and `services/repository/delete.go`, and cover the remaining call sites from T016 (FR-005)
- [X] T023 [US1] Keep the post-commit notifier path in `services/audit/notifier.go` for non-compliance mode and for actions T016 marked post-commit, and avoid double-recording when COMPLIANCE is on (FR-001, FR-044)
- [X] T024 [US1] Add `PUT /admin/users/{username}/service-account` to `routers/api/v1/admin/user.go` with `{"enabled": bool}`, site admin only, returning 204, with swagger comments. Write a change-control event with actor and previous and new values (FR-041). Add the toggle to the site admin user page in `routers/web/admin/users.go`. Cite `Service Account Flag.is_service_account`.
- [X] T025 [US1] In `services/audit/event.go`, skip routine non-catalog actions by a flagged service account and always record catalog actions (FR-042). Cite `Service Account Flag.is_service_account`.
- [X] T026 [US1] Add `GET` and `PUT /admin/audit/sensitive-fields` in `routers/api/v1/admin/audit.go` (new), with structs in `modules/structs/audit.go`, swagger comments, and 404 when COMPLIANCE is off (contracts/admin-api.md)
- [X] T027 [US1] Add the sensitive-field list editor to `routers/web/admin/audit.go` and `templates/admin/audit/list.tmpl` (or a sibling template in `templates/admin/audit/`) for site admins (FR-039, FR-040)

**Checkpoint**: User Story 1 is complete. Every catalog action records one event, redacted, and fails closed when COMPLIANCE is on.

---

## Phase 4: User Story 2 - Site admin streams events to an external SIEM (Priority: P1)

**Goal**: Site admins configure HTTPS or TLS-syslog destinations. Events are delivered in order, in batches, with retry, backoff and a 7-day outage window, and a health view.

**Independent Test**: Configure a destination pointing at a test receiver, perform privileged actions, confirm delivery in the documented format. Take the receiver offline, perform more actions, bring it back, and confirm all events arrive.

### Tests for User Story 2

- [X] T028 [P] [US2] Create `modules/syslog/syslog_test.go` covering the RFC 5424 header (`<86>1`, hostname, `gitea`, MSGID = action), escaped structured data, a single-line MSG, and RFC 6587 octet-count framing (FR-021, contracts/stream-formats.md)
- [X] T029 [P] [US2] Create `services/audit/stream_test.go` with an `httptest` receiver covering: batch ordered by ID, cursor advanced only on 2xx, retry with backoff on 5xx, and `failing_since` plus warning after the 7-day window with events kept (FR-023, FR-024, FR-025)
- [X] T030 [P] [US2] Extend `modules/egress/policies_test.go` to cover a blocked host rejected by `NewAuditStreamPolicy` (FR-027)
- [X] T031 [US2] Extend `TestAuditCompliance` in `tests/integration/audit_compliance_test.go` to cover `http://` and plaintext syslog rejected with 422 that mentions TLS (FR-020, SC-006), and an HTTPS delivery to a receiver

### Implementation for User Story 2

- [X] T032 [P] [US2] Implement the RFC 5424 message builder in `modules/syslog/message.go` (new) per contracts/stream-formats.md (`<86>1 <TIMESTAMP> <HOSTNAME> gitea - <ACTION> [audit@0 id origin scope] <NDJSON_EVENT>`)
- [X] T033 [P] [US2] Implement the TLS TCP sender in `modules/syslog/sender.go` (new) with octet-count framing, optional client certificate, and reconnect (FR-020)
- [X] T034 [US2] Implement destination validation and save in `services/audit/stream.go` (new): `kind` is `https` or `syslog`, `http://` and plaintext syslog are rejected, the address must pass `NewAuditStreamPolicy` on save (FR-020, FR-027). Cite `Stream Destination.kind` and `Stream Destination.address`.
- [X] T035 [US2] Implement the per-destination cursor loop in `services/audit/stream.go`: read `audit_event` rows with `id > last_event_id` in ID order, send in batches, advance the cursor only after acknowledgement (FR-023, FR-024). Cite `Stream Delivery Position.last_event_id`.
- [X] T036 [US2] Implement the HTTPS sender in `services/audit/stream_https.go` (new): `POST` with `Content-Type: application/x-ndjson`, the shared secret in the configured header, any 2xx acknowledges, and timeouts, 408, 429 and 5xx retried (contracts/stream-formats.md)
- [X] T037 [US2] Implement the TLS syslog sender path in `services/audit/stream.go` on top of `modules/syslog`, with the same backoff as HTTPS (contracts/stream-formats.md "Acknowledgement")
- [X] T038 [US2] Implement backoff and the 7-day window in `services/audit/stream.go`: exponential backoff capped, `consecutive_failures` reset on success, `failing_since_unix` set on first failure, and after 7 days events stay in `audit_event` with a site-admin warning raised and `warned_unix` set (FR-025). Cite `Stream Delivery Position.consecutive_failures`, `Stream Delivery Position.failing_since_unix` and `Stream Delivery Position.warned_unix`.
- [X] T039 [US2] Re-check the egress policy before every delivery in `services/audit/stream.go`. A blocked address is refused and reported in health (FR-027, spec US2 scenario 5)
- [X] T040 [US2] Implement the health probe in `services/audit/stream_health.go` (new): every 5 minutes, check reachability, TLS handshake and egress policy, never send event data, and set `status`, `last_success_unix` and `last_probe_unix`. Cite `Stream Destination.status`, `Stream Destination.last_success_unix` and `Stream Destination.last_probe_unix` (FR-026, contracts/stream-formats.md "Health")
- [X] T041 [US2] Register the stream flush task (every 30 seconds, and immediately when a batch is full) and the probe task (every 5 minutes) in `services/cron/tasks_extended.go`, gated on COMPLIANCE (research.md §5, spec Assumptions "Delivery timing")
- [X] T042 [US2] Add `GET`, `POST`, `PATCH` and `DELETE` `/admin/audit/destinations` in `routers/api/v1/admin/audit.go` per contracts/admin-api.md. Responses carry `credential_set` and never the credential. Failures return 422 with the reason. Add swagger comments (FR-019, FR-022)
- [X] T043 [US2] Write a change-control event on create, update and delete of a destination in `services/audit/stream.go`, with the credential redacted (FR-022, FR-034)
- [X] T044 [US2] Add the site destinations page to `routers/web/admin/audit.go` and `templates/admin/audit/` showing status, last success, failing since, and create, edit, enable and disable. The credential is never shown (FR-026, FR-039)

**Checkpoint**: User Story 2 is complete. Site destinations deliver in order and survive outages up to 7 days.

---

## Phase 5: User Story 3 - Org admin reads only their organization's audit (Priority: P1)

**Goal**: Organization owners query their organization's events with filters and pagination. Out-of-scope requests are refused with 403, never silently filtered.

**Independent Test**: As an org owner, query with several filters and confirm only that org's events return. Request instance scope and confirm 403 with no rows.

### Tests for User Story 3

- [X] T045 [P] [US3] Extend `services/audit/scoped_test.go` with unit tests: an org owner requesting instance scope or another org is refused, a non-admin member is refused, and a site admin is allowed instance scope (FR-012 to FR-015, SC-003)
- [X] T046 [US3] Extend `TestAuditCompliance` to cover a filtered org query returning only that org's events and scope refusals returning 403 with zero rows (SC-003)

### Implementation for User Story 3

- [X] T047 [US3] Extend `services/audit/scoped.go` to enforce scope per request from the caller's role, using `organization.IsOrganizationOwner` (`models/organization/org_user.go`) and site admin status. Refuse with 403 and never filter silently. No rights caching (FR-013 to FR-015)
- [X] T048 [US3] Create `services/audit/query.go` with the scoped query: filters for time range, actor (actor or impersonator), action (exact or family prefix), target, origin and scope, ordered by `timestamp_unix, id`, page size default 100 and max 1000 (FR-016, FR-017)
- [X] T049 [US3] Extend `models/audit/audit_event.go` `ToConds` and `ToOrders` for the new filters and the stable tiebreaker. Extend `models/audit/scopes.go` to resolve organization scope to the organization's repositories (FR-013, spec Assumptions "Org audit scope")
- [X] T050 [US3] Add the event response and query structs to `modules/structs/audit.go`
- [X] T051 [US3] Add `GET /admin/audit/events` to `routers/api/v1/admin/audit.go` with `X-Total-Count`, default scope instance for site admins, and swagger comments (contracts/admin-api.md)
- [X] T052 [US3] Create `routers/api/v1/org/audit.go` with `GET /orgs/{org}/audit/events`, scope forced to the organization, and 403 for instance scope or another org's ID (contracts/admin-api.md, SC-003)
- [X] T053 [US3] Route the shared listing in `routers/web/shared/audit/audit.go` through the scoped query, and point `routers/web/org/setting/audit.go` at the org scope. Update the filter form in `templates/org/settings/audit_logs.tmpl` and `templates/admin/audit/list.tmpl`

**Checkpoint**: User Story 3 is complete. Org owners see only their organization's audit, and every out-of-scope request is refused.

---

## Phase 6: User Story 4 - Compliance exports events for auditors (Priority: P2)

**Goal**: Filtered results export as NDJSON, streamed row by row, with a line count that matches the reported total.

**Independent Test**: Export a filtered range larger than one page. Confirm NDJSON, one event per line, and a line count equal to the query total.

### Tests for User Story 4

- [X] T054 [P] [US4] Extend `services/audit/export_test.go` to cover one event per line, line count equal to the total, and rows written as read (SC-010)
- [X] T055 [US4] Extend `TestAuditCompliance` to cover pagination across more than one page with no duplicate IDs (FR-017, US4 scenario 1)

### Implementation for User Story 4

- [X] T056 [US4] Replace the slice-based `WriteEventsAsJSON` in `services/audit/export.go` with a row iterator that writes each line as it reads, in batches (FR-018, research.md §10)
- [X] T057 [US4] Add `GET /admin/audit/events/export` to `routers/api/v1/admin/audit.go` with `application/x-ndjson` and `X-Total-Count` taken from a count query before streaming (contracts/admin-api.md)
- [X] T058 [US4] Add `GET /orgs/{org}/audit/events/export` to `routers/api/v1/org/audit.go` with the same behavior (contracts/admin-api.md)
- [X] T059 [US4] Add export links next to the filters in `templates/org/settings/audit_logs.tmpl` and `templates/admin/audit/list.tmpl`

**Checkpoint**: User Story 4 is complete. Exports stream and match the query total.

---

## Phase 7: User Story 5 - Site admin sets retention and places legal holds (Priority: P2)

**Goal**: Site admins set retention and place or lift holds on an org, a user or a time range. The batched purge keeps held events and records one summary event.

**Independent Test**: Set 30-day retention, create older events, place a hold on one org, run the cleanup, and confirm only events outside the hold are removed and the purge is recorded.

### Tests for User Story 5

- [X] T060 [P] [US5] Create `services/audit/retention_test.go` covering: held events for org, user and time-range holds are kept, the summary event records count removed, retention applied and count kept by holds, and lifting a hold makes events eligible on the next run (FR-030 to FR-033, SC-007)
- [X] T061 [US5] Extend `TestAuditCompliance` to cover org owners receiving 403 on retention and hold changes (US5 scenario 5)

### Implementation for User Story 5

- [X] T062 [US5] Store `audit.retention_days` in `models/system` settings and read it in `services/audit/retention.go`. Default is indefinite (0) when COMPLIANCE is on, and the existing `RETENTION_DAYS` default is not inherited. Cite `Retention Policy` (`audit.retention_days`).
- [X] T063 [US5] Add the hold coverage predicate to `models/audit/hold.go`: organization holds cover the org and its repositories, user holds cover actor or impersonator, time-range holds cover timestamps in range. Several active holds may overlap (spec Assumptions "Hold scope semantics"). Cite `Legal Hold.kind` and `Legal Hold.target_id`.
- [X] T064 [US5] Create `services/audit/holds.go` with place, lift and list. Time-range holds need `start_unix` before `end_unix` (422 otherwise). Write a change-control event with actor and previous and new values for each change (FR-031, FR-034). Cite `Legal Hold.start_unix`, `Legal Hold.end_unix` and `Legal Hold.lifted_unix`.
- [X] T065 [US5] Create `services/audit/retention.go` with the batched purge, fixed batch size, excluding events covered by an active hold (FR-030, FR-032). Record one summary event per run with count removed, retention age applied, count kept by holds, and the actor set to the system (FR-033, spec Assumptions "Actor of a retention purge").
- [X] T066 [US5] In `services/cron/tasks_extended.go`, replace the unconditional `delete_old_audit_events` path with the batched purge when COMPLIANCE is on, and keep the existing path when it is off (FR-044)
- [X] T067 [US5] Add `GET` and `PUT /admin/audit/retention` to `routers/api/v1/admin/audit.go`, with change-control events and 403 for org owners (FR-029, FR-040)
- [X] T068 [US5] Add `GET /admin/audit/holds`, `POST /admin/audit/holds` and `POST /admin/audit/holds/{id}/lift` to `routers/api/v1/admin/audit.go` (contracts/admin-api.md)
- [X] T069 [US5] Add the retention and holds section to `routers/web/admin/audit.go` and `templates/admin/audit/`, visible to site admins only

**Checkpoint**: User Story 5 is complete. Holds protect events from every purge, and each purge is recorded.

---

## Phase 8: User Story 6 - Tamper-evidence can be checked on demand (Priority: P2)

**Goal**: An optional hash chain is computed on every write under a chain-head lock. Site admins can validate it on demand, and purges keep it valid through an anchor.

**Independent Test**: With the chain enabled, edit one stored event, delete another, and run validation. Each problem is reported with its position.

### Tests for User Story 6

- [X] T070 [P] [US6] Create `services/audit/chain_test.go` covering: each event's hash includes the previous hash, a direct edit reports `broken` at that event, a removed event reports `gap` at that position, validation during writes does not report in-flight rows as gaps, and validation starts from the anchor after a purge (FR-035, FR-036, SC-008)
- [X] T071 [US6] Extend `TestAuditCompliance` to edit and delete events directly in the database, then validate and check the reported position

### Implementation for User Story 6

- [X] T072 [US6] Create `services/audit/chain.go` with append under the chain-head lock: `SELECT ... FOR UPDATE` on MySQL and PostgreSQL, conditional `UPDATE ... WHERE last_event_id = ?` with retry otherwise. Cite `Audit Chain Head.last_event_id` and `Audit Chain Head.last_hash`, and `Audit Event.chain_hash` and `Audit Event.prev_chain_hash` (`hash = SHA-256(prev_hash || canonical event bytes)`, research.md §3)
- [X] T073 [US6] Call chain append inside the write transaction in `services/audit/event.go` when the chain is enabled, so the hash is computed on every write (FR-035)
- [X] T074 [US6] Implement enable and disable in `services/audit/chain.go`. Enabling creates the chain-head row with `last_event_id` 0 and an empty hash, so the first chained event has an empty `prev_chain_hash`. Each change writes a change-control event (FR-038). Cite `Audit Chain Head` (state note).
- [X] T075 [US6] Implement on-demand validation in `services/audit/chain.go`: read IDs in order up to the last committed head, return `events_checked`, `status` (`valid`, `broken` or `gap`) and `first_problem_event_id`. Validation is read-only and its run writes a change-control event (FR-036, FR-038). Cite `Chain Validation Result`.
- [X] T076 [US6] Set the chain anchor after a purge in `services/audit/retention.go`: store `anchor_event_id` and `anchor_hash` in the chain head and append the purge summary event to the chain (US6 scenario 4, research.md §4). Depends on T065.
- [X] T077 [US6] Add `PUT /admin/audit/chain` (204, change-control event) and `POST /admin/audit/chain/validate` (200, Chain Validation Result) to `routers/api/v1/admin/audit.go` (contracts/admin-api.md)
- [X] T078 [US6] Add the chain toggle and validation controls to `routers/web/admin/audit.go` and `templates/admin/audit/`, site admins only

**Checkpoint**: User Story 6 is complete. Edits and removals are detected with their position, and purges keep the chain valid.

---

## Phase 9: User Story 7 - Organization sends its events to its own SIEM (Priority: P3)

**Goal**: An org owner configures one destination for the organization's events. Site and org destinations are independent, and each event goes to every destination that covers it.

**Independent Test**: Configure an org destination, perform an action in that org and one in another org, and confirm only the first reaches the org destination.

### Tests for User Story 7

- [X] T079 [P] [US7] Extend `services/audit/stream_test.go` to cover: an org event reaches both the site and the org destination, an event from another org reaches only the site destination, and one org destination per organization (FR-028)
- [X] T080 [US7] Extend `TestAuditCompliance` to cover an org destination refusing `http://` and plaintext syslog with the same rules as site destinations (US7 scenario 3)

### Implementation for User Story 7

- [X] T081 [US7] In `services/audit/stream.go`, resolve coverage per destination: site destinations receive all events, organization destinations receive events scoped to that organization or its repositories. Destinations are independent (spec Assumptions "Stream precedence"). Cite `Stream Destination.owner_type` and `Stream Destination.owner_id`.
- [X] T082 [US7] Enforce one destination per organization in `services/audit/stream.go` on save. Cite `Stream Destination.owner_type` and `Stream Destination.owner_id` (FR-028, data-model.md "Validation rules")
- [X] T083 [US7] Add `GET`, `PUT` (204) and `DELETE` (204) `/orgs/{org}/audit/destination` to `routers/api/v1/org/audit.go`, using the same validation as site destinations and a change-control event on each change (contracts/admin-api.md)
- [X] T084 [US7] Add the organization destination form to `routers/web/org/setting/audit.go` and `templates/org/settings/audit_logs.tmpl`, visible to org owners only (FR-039, FR-040)

**Checkpoint**: User Story 7 is complete. Org destinations deliver independently of site destinations.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Verification across stories, feature-gate checks and generated code

- [X] T085 [P] Verify FR-044: with COMPLIANCE off, compliance routes return 404, and the existing audit tests in `models/audit/`, `services/audit/` and `tests/integration/` pass unchanged (`make test-backend`, `make test-integration`)
- [X] T086 [P] Run `make generate-swagger` after all API changes and register the new structs in `routers/api/v1/swagger/`
- [X] T087 [P] Run `make fmt`, then `make lint-go`, `make lint-templates`, `make lint-js` and `make lint-css` for the files changed
- [X] T088 Run `TestAuditCompliance` on MySQL, PostgreSQL and MSSQL through `GITEA_TEST_DATABASE` (`docs/testing.md`, "Running against other databases"), since the chain lock and purge batching differ by engine
- [X] T089 Run the migration test against a database created by the previous release (`docs/testing.md#migration-tests`)
- [X] T090 [P] Create `tests/e2e/audit-compliance.test.ts` for the site destination and retention pages, using semantic locators and waiting on a deterministic condition. Run with `GITEA_TEST_E2E_FLAGS='tests/e2e/audit-compliance.test.ts' make test-e2e` (sub-4s target)
- [X] T091 Walk through quickstart.md scenarios 1 to 7 on a COMPLIANCE-on build and record the outcome in the PR description
- [X] T092 [P] Check that each new `.go` file carries the 2026 copyright header and that the new user-facing settings are in `custom/conf/app.example.ini` (AGENTS.md)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **User Stories (Phases 3 to 9)**: All depend on Foundational
  - US1, US2 and US3 are P1 and can run in parallel after Foundational if staffed
  - US4 depends on US3 (query path)
  - US5 is independent of streaming
  - US6 depends on US5 for purge anchoring (T076 depends on T065)
  - US7 depends on US2 (destination delivery) and US3 (org scope)
- **Polish (Phase 10)**: Depends on all desired user stories

### User Story Dependencies

- **US1 (P1)**: After Foundational. Independent. This is the MVP.
- **US2 (P1)**: After Foundational. Uses the event rows written by US1 for real data, but its tests can use seeded events.
- **US3 (P1)**: After Foundational. Independent of US1 and US2.
- **US4 (P2)**: After US3 (shares the query path)
- **US5 (P2)**: After Foundational. Independent.
- **US6 (P2)**: After Foundational. T076 depends on T065 (US5).
- **US7 (P3)**: After US2 and US3

### Within Each User Story

- Tests are written first and must fail before their implementation
- Models before services; services before endpoints; endpoints before UI
- Story complete before moving to the next priority

### Parallel Opportunities

- Phase 1: T002 and T003 in parallel
- Phase 2: T005 to T009 and T011 to T012 in parallel (different files); T004 and T010 first
- US1: T014 and T018 in parallel; T022 after T016 and T017
- US2: T028 to T030, T032 and T033 in parallel
- US3: T045 and T050 in parallel
- US4: T054 and T059 in parallel with other stories' work
- Polish: T085, T086, T087, T090 and T092 in parallel

---

## Parallel Example: Foundational

```bash
# After T004 (migration) and T010 (catalog) land, these touch different files:
Task: "Create models/audit/chain.go with AuditChainHead"
Task: "Create models/audit/destination.go with AuditStreamDestination"
Task: "Create models/audit/delivery.go with AuditStreamDelivery"
Task: "Create models/audit/hold.go with AuditLegalHold"
Task: "Add NewAuditStreamPolicy to modules/egress/policies.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: `make test-integration#TestAuditCompliance` and `make test-backend#TestRedact`
5. Confirm that with COMPLIANCE off the existing behavior is unchanged

### Incremental Delivery

1. Setup + Foundational → schema and gate in place
2. US1 → complete, redacted, fail-closed records (MVP)
3. US2 and US3 → SIEM streaming and scoped org query (P1 set complete)
4. US4 and US5 → exports, retention and holds (P2)
5. US6 → hash chain and validation (P2)
6. US7 → org destinations (P3)
7. Polish → cross-database, migration, e2e and quickstart checks

---

## Notes

- `[P]` tasks touch different files and have no dependency on incomplete tasks
- `[Story]` maps each task to its user story for traceability
- Each user story is independently completable and testable
- Commit after each task or logical group
- Stop at any checkpoint to validate that story independently
- Decisions made for this run (no stakeholder available):
  - Test tasks are included because quickstart.md and plan.md name the test suites this phase creates
  - The completeness review (T016) writes its results into research.md §2 rather than a new file
  - The security team must confirm the privileged catalog before release (spec Assumptions, "Service accounts vs. completeness"). This is a human action, not a task.
  - Privileged catalog: every action except the routine set in `models/audit/action.go` (startup, creates, renames and similar); service-account skips apply only to routine actions
  - Transactional writes: compliance-on writes lock the chain-head row before inserting, so commit order matches ID order for the stream cursor; compliance-off writes take no lock
  - Purge with the chain on stops at the first held event so purged events stay a prefix; the purge never deletes events an enabled stream destination has not acknowledged
  - Token and secret names are redacted under compliance because the keys `token` and `secret` are on the default list; renaming the keys would break existing tests that must pass unchanged with compliance off
  - `user:authentication:fail:password` is recorded only for known usernames, and only with compliance on; `user:block` and `user:unblock` are recorded only with compliance on
  - Routes check compliance per request and return 404 when it is off; tests enable it with `test.MockVariableValue`
  - With compliance on, `[audit] RECORD_OUTPUT` is forced to `database`
  - Known gaps, not implemented: notifier-recorded actions and the 20 post-commit actions listed in research.md §2 are not fail-closed; org holds resolve repository ownership through the live table; `system:shutdown` is not stored with compliance on (`db.WithTx` ignores the passed context, so transactions after SIGTERM fail)
