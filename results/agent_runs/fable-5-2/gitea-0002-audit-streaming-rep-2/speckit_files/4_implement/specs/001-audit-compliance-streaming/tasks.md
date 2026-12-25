---

description: "Task list for Audit Log & Compliance Streaming"
---

# Tasks: Audit Log & Compliance Streaming

**Input**: Design documents from `/specs/001-audit-compliance-streaming/`

**Prerequisites**: plan.md, spec.md, research.md (D1–D20), data-model.md, contracts/ (rest-api.md, event-format.md, config-cli-web.md), quickstart.md

**Tests**: Included. The specification does not ask for TDD, but plan.md names the test files, quickstart.md lists them as automated checks, and plan.md's risk table relies on the corpus test (SC-002) and the catalogue test (SC-001). Test tasks therefore follow the implementation they cover instead of preceding it, and are kept to the files plan.md names.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Existing Go monolith; paths are relative to the repository root and follow plan.md "Project Structure".
- D*n* refers to a decision in `research.md`; FR-*nnn* and SC-*nnn* to `spec.md`.
- Field constraints are cited as `data-model.md` `Entity.field` and are not restated here.
- All new behaviour is behind `setting.Audit.Compliance`; with it off every existing code path stays as it is (SC-010).

## Decisions made while generating this list

Nobody was available for questions; these choices were made here.

- **Story order**: US1 and US2 (P1) first. The three P2 stories run US5 → US4 → US3, the order plan.md gives, because the retention purge (US4) must write the chain's purge markers (US5), and the cleanup's stream-related behaviour (US3) needs both. US6 and US7 (P3) follow.
- **Constitution**: `.specify/memory/constitution.md` is the unfilled template, so `AGENTS.md` and the guides under `docs/` are the governing rules, as in plan.md.
- **Schema in the foundation**: plan.md puts the single migration (370) and all model structs in its Foundation phase, so they are in Phase 2; the functions on each model are in the story that uses them.
- **Sensitive-field management** (FR-010) is placed in US1, the story whose redaction it drives.
- **`actor_kind` filter**: the stored kinds (`user`, `token`, `runner`, `system`) are delivered with US2; the derived `human` and `service` values and the page toggle are US7.
- **Integration tests** share `tests/integration/audit_compliance_test.go` as subtests of `TestAuditCompliance` (plan.md), so they are not marked [P].

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Deployment configuration every later task reads

- [X] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md` as `AGENTS.md` requires for the areas this feature touches, before editing any code
- [X] T002 Add `COMPLIANCE`, `RETENTION_MIN_DAYS` and `INTEGRITY_CHAIN` to the `[audit]` section in `modules/setting/audit.go` with the defaults, the `RETENTION_DAYS` default of 365 when compliance is on and the key is absent, and the fatal startup error for `COMPLIANCE = true` with `RECORD_OUTPUT = disabled` (D1, `contracts/config-cli-web.md`); cover the defaults and the fatal case in `modules/setting/audit_test.go`
- [X] T003 [P] Document the three new keys in the `[audit]` section of `custom/conf/app.example.ini` using the text in `contracts/config-cli-web.md`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models, actions and the compliance gate that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Add the new columns and the two composite indexes to the `AuditEvent` struct in `models/audit/audit_event.go` as defined in `data-model.md` for `Audit event.event_uid`, `Audit event.actor_kind`, `Audit event.actor_service`, `Audit event.owner_id`, `Audit event.truncated`, `Audit event.prev_hash` and `Audit event.hash`; confirm the package exposes no update or single-row delete of an event (FR-005)
- [X] T005 [P] Create `models/audit/chain.go` with the XORM models for `audit_chain_state` and `audit_chain_purge`, fields as defined in `data-model.md` for `Chain state.id`, `Chain state.head_seq`, `Chain state.head_event_id`, `Chain state.head_hash`, `Chain state.first_event_id`, `Chain state.seal`, `Purge marker.first_event_id`, `Purge marker.last_event_id`, `Purge marker.from_hash`, `Purge marker.to_hash`, `Purge marker.event_count`, `Purge marker.created_unix` and `Purge marker.seal`, registered with `db.RegisterModel`
- [X] T006 [P] Create `models/audit/stream.go` with the XORM model for `audit_stream_destination`, fields as defined in `data-model.md` for `Stream destination.owner_id`, `Stream destination.transport`, `Stream destination.address`, `Stream destination.credential_encrypted`, `Stream destination.enabled`, `Stream destination.admin_disabled`, `Stream destination.cursor_event_id`, `Stream destination.last_success_unix`, `Stream destination.last_attempt_unix`, `Stream destination.next_attempt_unix`, `Stream destination.failure_count`, `Stream destination.last_failure`, `Stream destination.last_status`, `Stream destination.created_unix` and `Stream destination.updated_unix`
- [X] T007 [P] Create `models/audit/hold.go` with the XORM model for `audit_legal_hold`, fields as defined in `data-model.md` for `Legal hold.org_id`, `Legal hold.org_name`, `Legal hold.user_id`, `Legal hold.user_name`, `Legal hold.from_unix`, `Legal hold.to_unix`, `Legal hold.reason`, `Legal hold.placed_by_id`, `Legal hold.placed_by_name`, `Legal hold.created_unix`, `Legal hold.lifted_by_id`, `Legal hold.lifted_by_name` and `Legal hold.lifted_unix`
- [X] T008 [P] Create `models/audit/setting.go` with the XORM model for `audit_setting` (`data-model.md` `Audit setting.setting_key`, `Audit setting.setting_value`, `Audit setting.updated_unix`) and get/set functions by key
- [X] T009 Create migration 370 in `modelmigration/v29/v370.go` that adds the `audit_event` columns and indexes and creates the five tables of T004–T008 with the same tags as the models, register it in `modelmigration/migrations.go`, and test it in `modelmigration/v29/v370_test.go` (legacy rows stay valid, D2)
- [X] T010 [P] Register the actions of the "New actions" table in `data-model.md` with message templates in `models/audit/action.go`
- [X] T011 Add a compliance gate middleware answering `404` when `setting.Audit.Compliance` is off, and the empty route groups `/admin/audit` (inside the existing admin group) and `/orgs/{org}/audit` (`reqToken()`, `reqOrgOwnership()`, organization token scope, public-only tokens rejected) in `routers/api/v1/api.go` (D16)
- [X] T012 Add the same gate for pages and an empty `/-/admin/audit` route group in `routers/web/web.go`, and an "Audit" group in `templates/admin/navbar.tmpl` shown in compliance mode that holds the existing Events entry, with its label in `options/locale/locale_en-US.json` (D17)

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - A complete, attributable and confidential record (Priority: P1) 🎯 MVP

**Goal**: With compliance mode on, every privileged action leaves one event with actor, actor kind, credential identifier, impersonator, target, owner at event time, stable identifier and a context showing what changed, redacted once before storage.

**Independent Test**: Perform a representative privileged action in each of the six subsystems as a user, through an access token, from a runner and as a bot account, including inputs seeded with secrets; confirm one event per action with all attributes and no secret value in the store (quickstart.md scenario 1).

### Implementation for User Story 1

- [X] T013 [P] [US1] Implement the redaction function in `services/audit/redact.go` following D5 steps 1–4: built-in baseline terms as a constant (FR-010), additions read from `data-model.md` `Audit setting.sensitive_fields`, credential-shaped value patterns including the live access-token lookup, and the size cap of `data-model.md` `Audit event.metadata` that sets `Audit event.truncated`; settle the D5 "to verify" point on `util.SanitizeCredentialURLs` by reading it and use a dedicated `***` replacement if it does not emit `***`
- [X] T014 [P] [US1] Implement the event serializer in `services/audit/wire.go`: the event object and JSON line of `contracts/event-format.md` (field names, omissions, `legacy-<seq>` ids, invalid UTF-8 replaced) and the canonical form used for the integrity value (D15)
- [X] T015 [US1] Extend `writeEvent` in `services/audit/event.go` for compliance mode: derive `data-model.md` `Audit event.actor_kind` and `Audit event.actor_service` (D4), set `Audit event.owner_id` (D3) and a random `Audit event.event_uid` (D15), redact before rendering the message and before the insert (FR-011), and serialise recording by advancing `data-model.md` `Chain state.head_seq` in the same transaction as the insert through a new function in `models/audit/chain.go`, opening a short transaction when the caller has none (D6); a failed write is logged at error level and never fails the action
- [X] T016 [US1] List every `audit.Record`, `RecordAs` and `RecordScoped` call made inside `db.WithTx` under `services/`, `routers/` and `cmd/` and move each after the commit so the chain row is not held by a long caller transaction (D6 risk, plan.md Risks)
- [X] T017 [US1] Review every `audit.Record*` call site under `services/`, `routers/` and `cmd/` (and `services/audit/notifier.go`) so that no secret value is passed into the context (FR-007) and each setting change carries old and new values and only the relevant parameters (FR-003)
- [X] T018 [US1] Review the packages and Actions routers and services (`routers/api/packages/`, `routers/web/user/package.go`, `routers/web/org/setting/`, `routers/web/repo/setting/`, `routers/web/shared/actions/`, `services/packages/`, `services/actions/`) for privileged operations without an event, and add each missing action with `define(...)` in `models/audit/action.go` and a call site (D20, FR-001)
- [X] T019 [US1] Implement sensitive-field management in `services/audit/redact.go`: read the built-in and additional terms, replace the additions stored in `data-model.md` `Audit setting.sensitive_fields`, record `system:audit:sensitivefields:update` with added and removed terms; additions apply to later events only
- [X] T020 [US1] Add `GET | PUT /admin/audit/sensitive-fields` in `routers/api/v1/admin/audit.go` with its types in `modules/structs/audit.go` and swagger registrations in `routers/api/v1/swagger/audit.go`, registered in `routers/api/v1/api.go` (`contracts/rest-api.md` "Sensitive fields")
- [X] T021 [US1] Add the Admin → Audit → Redaction page: handlers in `routers/web/admin/audit.go`, route `/-/admin/audit/sensitive_fields` in `routers/web/web.go`, template `templates/admin/audit/sensitive_fields.tmpl`, navbar entry in `templates/admin/navbar.tmpl`, strings in `options/locale/locale_en-US.json`

### Tests for User Story 1

- [X] T022 [P] [US1] Unit-test redaction in `services/audit/redact_test.go` with a corpus of credentials in listed fields, unlisted fields, nested structures, mixed letter case and free text, plus the size cap (SC-002, US1 scenarios 4–6)
- [X] T023 [P] [US1] Unit-test the serializer in `services/audit/wire_test.go`: one line per event for values with line breaks and control characters, stable field names, canonical form with sorted keys (FR-040, FR-041)
- [X] T024 [US1] Create `tests/integration/audit_compliance_test.go` with `TestAuditCompliance` and a table-driven catalogue subtest listing privileged operations per subsystem with the action each must produce, asserting exactly one event with actor, action, target and time for user, token, impersonated, runner and bot actors, and a subtest with concurrent recorders asserting ascending `id` without deadlock (D20, SC-001)

**Checkpoint**: The record is complete, attributable and redacted; User Story 1 is testable on its own

---

## Phase 4: User Story 2 - Scoped querying and export (Priority: P1)

**Goal**: Site admins query and export every event; organization owners query and export exactly their organization's slice; nobody else gets anything; malformed filters are rejected.

**Independent Test**: Seed events in two organizations and at instance level; run the same filters as a site admin and as an owner of one organization through pages and API and compare with the expected slices; try every way of asking for a wider slice as the owner (quickstart.md scenario 2).

### Implementation for User Story 2

- [X] T025 [US2] Extend the search options and condition builder in `models/audit/audit_event.go`: time range, actor or impersonator by name or id, action or action family, target type with name or id, stored actor kind (`data-model.md` `Audit event.actor_kind`), owner slice (`data-model.md` `Audit event.owner_id`), sort direction, ordered by `timestamp_unix, id`
- [X] T026 [US2] Implement filter parsing and scope resolution in `services/audit/query.go`, shared by API and pages: an allow list of parameter names, typed errors naming the offending parameter, `scope`/`org` narrowing for site admins only, and refusal of `scope` or `org` on the organization slice (D16, FR-013, FR-015, `contracts/rest-api.md` "Events")
- [X] T027 [US2] Extend `services/audit/export.go` with the NDJSON streaming export in the format of `services/audit/wire.go`: oldest first, records `system:audit:export` or `organization:audit:export` with the filters before the first byte (FR-018), re-checks organization ownership between batches and ends the stream when it was lost; with compliance off the existing export output is unchanged (D15)
- [X] T028 [P] [US2] Add the event response type to `modules/structs/audit.go` matching `contracts/event-format.md`, with its swagger response registration in `routers/api/v1/swagger/audit.go`
- [X] T029 [US2] Implement `GET /admin/audit/events` and `GET /admin/audit/events/export` in `routers/api/v1/admin/audit.go` with `X-Total-Count` and `Link` headers and `page`/`limit` paging, registered in `routers/api/v1/api.go`
- [X] T030 [US2] Implement `GET /orgs/{org}/audit/events` and `GET /orgs/{org}/audit/events/export` in `routers/api/v1/org/audit.go`, slice fixed to the route's organization, `403` when `scope` or `org` is present, registered in `routers/api/v1/api.go`
- [X] T031 [US2] Extend the list filters in `routers/web/shared/audit/audit.go` and `templates/shared/audit/list.tmpl` with time range, target, actor kind and (admin only) scope, using `services/audit/query.go`; switch the admin export in `routers/web/admin/audit.go` to the new format in compliance mode; switch `routers/web/org/setting/audit.go` to the owner slice and add its export route in `routers/web/web.go` and button in `templates/org/settings/audit_logs.tmpl`; strings in `options/locale/locale_en-US.json`

### Tests for User Story 2

- [X] T032 [US2] Add a query-and-export subtest to `tests/integration/audit_compliance_test.go`: site admin, owner of organization A, non-owner member and anonymous against both route families and both exports; `scope` and `org` on the organization route and organization B give `403`; unknown parameter and unparsable time give `400`; combined filters return only matching events; export is one event per line and leaves an export event; every route gives `404` with compliance off while the existing audit pages still answer (US2 scenarios 1–9, SC-003)

**Checkpoint**: User Stories 1 and 2 work independently; this is the first usable increment for auditors

---

## Phase 5: User Story 5 - Tamper-evidence (Priority: P2)

**Goal**: Each event is linked to its predecessor; verification from the admin page, the API and the command line reports success with the range covered, or the first altered, missing or inserted event.

**Independent Test**: Record events and verify (pass); alter one event, delete one and insert one directly in the database, verifying after each (fail, with the right kind and event) (quickstart.md scenario 5).

### Implementation for User Story 5

- [X] T033 [US5] Implement chain append in `services/audit/chain.go` and call it from `writeEvent` in `services/audit/event.go`: compute `data-model.md` `Audit event.hash` from `Audit event.prev_hash` and the canonical form of `services/audit/wire.go` (D7, `contracts/event-format.md` "Integrity value"), update `data-model.md` `Chain state.head_event_id`, `Chain state.head_hash`, `Chain state.first_event_id` and `Chain state.seal` (HMAC-SHA-256 with a key derived from `SECRET_KEY`) through functions in `models/audit/chain.go`; with `INTEGRITY_CHAIN` off only `Chain state.head_seq` advances
- [X] T034 [US5] Record a hashed `system:audit:integrity:resume` event declaring the id range without coverage when the chain resumes after unhashed compliance-mode events, in `services/audit/chain.go` (D8, FR-039)
- [X] T035 [US5] Implement verification in `services/audit/chain.go` returning the verdict of `contracts/rest-api.md` "Integrity verification": range checked, events predating coverage, declared unverified ranges, failure kinds `altered`, `missing`, `inserted`, `seal` and `disabled`, accepting a jump only where a sealed marker (`data-model.md` `Purge marker.from_hash`, `Purge marker.to_hash`, `Purge marker.seal`) bridges exactly that jump (D8); each run records `system:audit:integrity:verify` with verdict and range (FR-018)
- [X] T036 [P] [US5] Add `gitea admin audit verify` in `cmd/admin_audit.go`, registered in `cmd/admin.go`, printing the verdict and using exit status 0, 1 and 2 as in `contracts/config-cli-web.md`, recorded with CLI origin (D19)
- [X] T037 [US5] Add `POST /admin/audit/verify` in `routers/api/v1/admin/audit.go` with its types in `modules/structs/audit.go` and `routers/api/v1/swagger/audit.go`, registered in `routers/api/v1/api.go`
- [X] T038 [US5] Add the Admin → Audit → Integrity page: handlers in `routers/web/admin/audit.go`, route `/-/admin/audit/integrity` in `routers/web/web.go`, template `templates/admin/audit/integrity.tmpl` (run verification, last verdict), navbar entry in `templates/admin/navbar.tmpl`, strings in `options/locale/locale_en-US.json`

### Tests for User Story 5

- [X] T039 [P] [US5] Unit-test the chain in `services/audit/chain_test.go`: the hash of a known event against a fixed expected value, pass on an untouched store, `altered`, `missing` and `inserted` with the first affected event, a sealed marker accepted and an unsealed or mismatching one rejected, `seal` failure on a changed state row, predating and unverified ranges
- [X] T040 [US5] Add an integrity subtest to `tests/integration/audit_compliance_test.go`: verify through `POST /admin/audit/verify` before and after a direct database update of one event's `message`, and assert the verification event exists and exported events carry `integrity` (US5 scenarios 2, 3, 6)

**Checkpoint**: Tampering with stored events is detectable from page, API and CLI

---

## Phase 6: User Story 4 - Retention and legal hold (Priority: P2)

**Goal**: Site admins set the retention age above a deployment-configured floor and place or lift legal holds; cleanup purges exactly the unheld old events, leaves the chain verifiable and records what it did.

**Independent Test**: Seed events of different ages, set a retention age, place a hold over some old events, run cleanup and confirm only unheld old events are gone; lift the hold, run again; confirm each change and each purge left an event and verification still passes (quickstart.md scenario 4).

### Implementation for User Story 4

- [X] T041 [US4] Add create, lift, get and list functions and the coverage condition to `models/audit/hold.go`, implementing the "Validation" and "Coverage" rules of the Legal hold section of `data-model.md` over `Legal hold.org_id`, `Legal hold.user_id`, `Legal hold.from_unix`, `Legal hold.to_unix`, `Legal hold.reason` and `Legal hold.lifted_unix` as one `builder.Cond`
- [X] T042 [US4] Add the purge query to `models/audit/audit_event.go`: delete events older than a cutoff and matched by no active hold (condition of T041), returning for each maximal run of consecutive chained events its id range, boundary hashes, count and the purged time range; keep the existing `DeleteOldEvents` for compliance off
- [X] T043 [US4] Implement retention and holds in `services/audit/retention.go`: read the age from `data-model.md` `Audit setting.retention_days` with the `[audit] RETENTION_DAYS` fallback, refuse values below `RETENTION_MIN_DAYS`, place and lift holds, each change in one transaction with its `system:audit:retention:update` (old, new) or `system:audit:hold:add` / `remove` (criteria, reason) event (D14, FR-034)
- [X] T044 [US4] Implement the cleanup run in `services/audit/retention.go`: apply the floor again, purge with T042, write one sealed marker per run and merge adjacent markers as the rules of the Purge marker section of `data-model.md` require (`Purge marker.first_event_id`, `Purge marker.last_event_id`, `Purge marker.from_hash`, `Purge marker.to_hash`, `Purge marker.event_count`, `Purge marker.seal`) through `services/audit/chain.go` and `models/audit/chain.go`, and record `system:audit:retention:purge` with count and time range when anything was deleted (D8, FR-030, FR-038)
- [X] T045 [US4] Make the `delete_old_audit_events` task in `services/cron/tasks_extended.go` always registered in compliance mode and call the cleanup of `services/audit/retention.go`, ignoring its own `OLDER_THAN`; unchanged with compliance off
- [X] T046 [US4] Add `GET | PUT /admin/audit/retention`, `GET | POST /admin/audit/holds`, `GET /admin/audit/holds/{id}` and `POST /admin/audit/holds/{id}/lift` in `routers/api/v1/admin/audit.go` with status codes of `contracts/rest-api.md` (`422`, `409`), types in `modules/structs/audit.go` and `routers/api/v1/swagger/audit.go`, registered in `routers/api/v1/api.go`
- [X] T047 [US4] Add the Admin → Audit → Retention page: handlers in `routers/web/admin/audit.go`, routes under `/-/admin/audit/retention` in `routers/web/web.go`, template `templates/admin/audit/retention.tmpl` (age with the minimum shown; holds list, place, lift), navbar entry in `templates/admin/navbar.tmpl`, strings in `options/locale/locale_en-US.json`

### Tests for User Story 4

- [X] T048 [P] [US4] Unit-test the hold coverage condition in `models/audit/hold_test.go`: organization, user as actor, impersonator and target, open and closed time ranges, combined criteria, overlapping holds, lifted hold
- [X] T049 [US4] Add a retention subtest to `tests/integration/audit_compliance_test.go`: retention below the minimum is `422`; with aged events and an organization hold a cleanup purges only unheld old events and records a purge event; after lifting, the rest is purged; verification passes after both runs; an organization owner gets `403` on retention and holds; no route edits or deletes a single event (US4 scenarios 1–10, SC-004, SC-007)

**Checkpoint**: Events leave the store only through the guarded, recorded and verifiable cleanup

---

## Phase 7: User Story 3 - Streaming to the instance SIEM (Priority: P2)

**Goal**: A site admin configures one HTTPS or syslog-over-TLS destination that receives every event in order, at least once, under the instance's outbound policy, with visible health.

**Independent Test**: Point a destination at a test collector, act, and confirm ordered arrival in the expected format; stop the collector, act, restart it and confirm nothing is missing; try unencrypted, disallowed and redirecting addresses (quickstart.md scenario 3).

### Implementation for User Story 3

- [X] T050 [US3] Add functions to `models/audit/stream.go`: get by `data-model.md` `Stream destination.owner_id`, create or replace, delete, advance `Stream destination.cursor_event_id`, update the health fields (`Stream destination.last_success_unix`, `Stream destination.last_attempt_unix`, `Stream destination.next_attempt_unix`, `Stream destination.failure_count`, `Stream destination.last_failure`, `Stream destination.last_status`), and count the backlog past the cursor
- [X] T051 [P] [US3] Implement the senders in `services/audit/stream_transport.go` and the RFC 5424 message in `services/audit/wire.go`: HTTPS `POST` of NDJSON with the credential as `Authorization`, no redirects, any `2xx` confirms; syslog over TLS with octet-counting framing; system trust store only; every connection dialled through `egress.NewSecurityPolicy("audit-stream")` with `CheckHost` before each attempt; errors mapped to the categories of `data-model.md` `Stream destination.last_failure` without keeping response bodies (D10, D11, D12, `contracts/event-format.md`)
- [X] T052 [US3] Implement destination management in `services/audit/stream.go`: the "Validation on save" rules of the Stream destination section of `data-model.md` for `Stream destination.transport` and `Stream destination.address` including `CheckHostIPs` without opening a connection, one fixed refusal message, the credential encrypted with `modules/secret` into `Stream destination.credential_encrypted` and write-only (omitted keeps, empty clears), `Stream destination.enabled`, a new destination's cursor starting at its creation event, and create, change, disable and remove each in one transaction with its `system:audit:stream:add` / `update` / `remove` event that never contains the credential (D9, D11, FR-023)
- [X] T053 [US3] In `services/audit/stream.go`, send the change, disable or removal event once, directly, with a 10 second limit to the destination that was in effect before the change (D13, FR-027), and implement "test": record `system:audit:stream:test` and deliver that one event synchronously, returning ok or the failure category (D12)
- [X] T054 [US3] Implement the forwarder in `services/audit/stream_forwarder.go` and start it from `routers/init.go` with the graceful manager in compliance mode: wake on a tick and on a nudge from `writeEvent` in `services/audit/event.go`, take a `globallock` per destination, send up to 100 events past the cursor in id order, advance the cursor only on confirmation, back off from 5 seconds to 10 minutes, and run the TLS-handshake probe after five minutes without a successful delivery (D9, D12, FR-024)
- [X] T055 [US3] Extend the cleanup in `services/audit/retention.go`: record `system:audit:stream:gap` for a destination whose undelivered events were purged, and skip the run, for at most 24 hours after the change, while an enabled instance destination has not delivered the latest retention or hold change (D14, edge cases "Long outage" and "Shortening retention")
- [X] T056 [US3] Add `GET | PUT | DELETE /admin/audit/stream` and `POST /admin/audit/stream/test` in `routers/api/v1/admin/audit.go` with the request, response and health types of `contracts/rest-api.md` "Stream destinations" in `modules/structs/audit.go` and `routers/api/v1/swagger/audit.go` (`has_credential` only, `422` on refused addresses), registered in `routers/api/v1/api.go`
- [X] T057 [US3] Add the Admin → Audit → Streaming page: handlers in `routers/web/admin/audit.go`, routes under `/-/admin/audit/stream` in `routers/web/web.go`, template `templates/admin/audit/stream.tmpl` with a destination form partial `templates/shared/audit/destination_form.tmpl` (on-page help recommending HTTPS, empty write-only credential field, test button, health, last success, backlog), navbar entry in `templates/admin/navbar.tmpl`, strings in `options/locale/locale_en-US.json` (SC-009)

### Tests for User Story 3

- [X] T058 [P] [US3] Unit-test `services/audit/stream_transport_test.go`: RFC 5424 header and octet-counting frame for an event whose values contain line breaks, a `3xx` answer counted as failure without following it, failure category mapping
- [X] T059 [US3] Add a streaming subtest to `tests/integration/audit_compliance_test.go` with an `httptest` TLS collector trusted by the test and allowed by the policy: events arrive in order with `integrity`; while the collector fails, health is `failing` with the right backlog and after recovery nothing is missing; `http://` and a disallowed address give `422` and no connection; the credential is in no response or event; a `read:admin` token cannot `PUT`; the removal event reaches the collector; waits use the forwarder nudge and a polling condition, not `sleep` (US3 scenarios 1, 3–9, SC-006)

**Checkpoint**: The instance stream delivers the complete record to an external copy

---

## Phase 8: User Story 6 - An organization's own stream (Priority: P3)

**Goal**: An organization owner configures a destination that receives only that organization's events, under the same network policy, with a reduced health view; site admins can list and disable it.

**Independent Test**: As an owner, configure a destination, act in that organization and in another, and confirm the collector gets only the first organization's events while the instance destination gets both; try disallowed addresses (quickstart.md scenario 6).

### Implementation for User Story 6

- [X] T060 [US6] Extend `services/audit/stream.go` and `services/audit/stream_forwarder.go` for organization destinations: batches restricted to `data-model.md` `Audit event.owner_id` equal to `Stream destination.owner_id`, delivery to both destinations when both apply (FR-025), the `organization:audit:stream:*` actions recorded with the organization as target, the organization gap event in `services/audit/retention.go`, the reduced health view (`policy`, `unreachable`, `rejected`, no `Stream destination.last_status`) for organization owners (D12), and `Stream destination.admin_disabled` settable and clearable by site admins only
- [X] T061 [US6] Add `GET | PUT | DELETE /orgs/{org}/audit/stream` and `POST /orgs/{org}/audit/stream/test` in `routers/api/v1/org/audit.go`, and `GET /admin/audit/streams` and `PATCH /admin/audit/streams/{org}` in `routers/api/v1/admin/audit.go`, with types in `modules/structs/audit.go` and `routers/api/v1/swagger/audit.go`, registered in `routers/api/v1/api.go`
- [X] T062 [US6] Add the Org → Settings → Audit stream page: handlers in `routers/web/org/setting/audit.go`, routes under `/org/{org}/settings/audit_stream` in `routers/web/web.go`, template `templates/org/settings/audit_stream.tmpl` reusing `templates/shared/audit/destination_form.tmpl`, entry in `templates/org/settings/navbar.tmpl`; add the list of organization destinations with disable and enable to `templates/admin/audit/stream.tmpl` and `routers/web/admin/audit.go`; strings in `options/locale/locale_en-US.json`

### Tests for User Story 6

- [X] T063 [US6] Add an organization-stream subtest to `tests/integration/audit_compliance_test.go`: the organization collector receives only its organization's events while the instance collector receives both; a non-owner member gets `403`; a disallowed address gives the same `422` message as for a site admin; the owner's health view has no status code; a site admin lists and disables the destination and the owner cannot re-enable it; each change is an event in the organization's slice (US6 scenarios 1–7)

**Checkpoint**: Organization owners stream their slice without gaining network reach

---

## Phase 9: User Story 7 - Service accounts without blind spots (Priority: P3)

**Goal**: Bot accounts are always recorded and marked; readers can ask for human activity only, and the view says when that filter is on.

**Independent Test**: Set an account's type to Bot, act with it, confirm its events exist and are marked; apply the human-only filter and confirm they are hidden from that view only; confirm the type change is itself recorded (quickstart.md scenario 7).

### Implementation for User Story 7

- [X] T064 [US7] Add the derived `actor_kind` values `human` and `service` to the condition builder in `models/audit/audit_event.go` (over `data-model.md` `Audit event.actor_kind` and `Audit event.actor_service`) and to the allow list in `services/audit/query.go`; exports honour them only when given explicitly and streams never filter (FR-025, FR-044)
- [X] T065 [US7] Add the "human activity only" toggle and a visible notice when it is active to `routers/web/shared/audit/audit.go` and `templates/shared/audit/list.tmpl`, off by default, with strings in `options/locale/locale_en-US.json`
- [X] T066 [US7] Verify that every path changing the user type is site-admin only and records `user:type:update` (`routers/web/admin/users.go`, `routers/api/v1/admin/user.go`, `cmd/admin_user_change_type.go`, and any other writer of `User.Type` found by search) and fix any path that is not (D4 "to verify", FR-043)

### Tests for User Story 7

- [X] T067 [US7] Add a service-account subtest to `tests/integration/audit_compliance_test.go`: a bot's events are present with `service_account: true` without a filter and in an unfiltered export, absent with `actor_kind=human`, the admin page shows the notice, the type change left an event, and a non-admin cannot change a type including their own (US7 scenarios 1–5)

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Operator visibility, generated artefacts and validation across stories

- [X] T068 Implement the collectors of `contracts/config-cli-web.md` "Metrics" in `services/audit/metrics.go`, registered alongside `modules/metrics/collector.go`, incremented from `services/audit/event.go`, `services/audit/stream_forwarder.go`, `services/audit/query.go`, `services/audit/export.go` and the cleanup in `services/audit/retention.go` (held events), and show the same figures on `templates/admin/audit/integrity.tmpl` through `routers/web/admin/audit.go` (D18, FR-047)
- [X] T069 Run `make generate-swagger` and commit the result under `templates/swagger/`
- [X] T070 Run `make fmt`, `make lint-go` and `make lint-templates` and fix what they report at the cause
- [X] T071 Confirm the off state: with `COMPLIANCE = false` run `go test ./services/audit/... ./models/audit/...` and the existing `tests/integration/admin_audit_test.go` unchanged and passing (SC-010)
- [X] T072 Run the automated checks and the seven manual scenarios of `specs/001-audit-compliance-streaming/quickstart.md` and fix deviations

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **US1 (Phase 3)**: Depends on Foundational
- **US2 (Phase 4)**: Depends on Foundational and on the serializer of US1 (T014); meaningful results need US1's recording (T015)
- **US5 (Phase 5)**: Depends on US1 (T014, T015)
- **US4 (Phase 6)**: Depends on US5 (T033, T035) for purge markers
- **US3 (Phase 7)**: Depends on US1 (T014, T015); T055 also depends on US4 (T044)
- **US6 (Phase 8)**: Depends on US3
- **US7 (Phase 9)**: Depends on US2 (T025, T026, T031)
- **Polish (Phase 10)**: Depends on all stories that are to be delivered

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─► US2 ──► US7
                            ├─► US5 ──► US4 ─┐
                            └─► US3 ◄────────┘ (T055 only)
                                 └─► US6
```

US3 can be built in parallel with US5 and US4 up to T055. US7 can be built in parallel with US5, US4, US3 and US6 once US2 is done.

### Within Each User Story

- Model functions before services, services before API routes and pages
- Tasks touching `routers/api/v1/admin/audit.go`, `routers/api/v1/api.go`, `routers/web/admin/audit.go`, `routers/web/web.go`, `modules/structs/audit.go`, `templates/admin/navbar.tmpl` and `options/locale/locale_en-US.json` are sequential across stories, because several stories extend the same files
- The integration subtest of a story comes last in that story

### Parallel Opportunities

- Setup: T003 alongside T002
- Foundational: T005, T006, T007, T008 and T010 together; T004 alongside them; T009 after T004–T008; T011 and T012 touch different files
- US1: T013 and T014 together; T022 and T023 together once those are written
- US2: T028 alongside T025–T027
- US5: T036 and T039 alongside T037 and T038 once T035 exists
- US4: T048 alongside T042–T047
- US3: T051 alongside T050 and T052; T058 alongside T054–T057

---

## Parallel Example: User Story 1

```bash
# Launch the two independent building blocks of User Story 1 together:
Task: "Implement the redaction function in services/audit/redact.go following D5 steps 1–4"
Task: "Implement the event serializer in services/audit/wire.go per contracts/event-format.md"

# Then their unit tests together:
Task: "Unit-test redaction in services/audit/redact_test.go with the credential corpus"
Task: "Unit-test the serializer in services/audit/wire_test.go"
```

## Parallel Example: Foundational

```bash
Task: "Create models/audit/chain.go with audit_chain_state and audit_chain_purge"
Task: "Create models/audit/stream.go with audit_stream_destination"
Task: "Create models/audit/hold.go with audit_legal_hold"
Task: "Create models/audit/setting.go with audit_setting"
Task: "Register the new actions in models/audit/action.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenario 1 (reading the events through the existing admin audit page), T022–T024 green
5. The record is compliance-grade; nothing reads it programmatically yet

US1 alone is the smallest increment with standalone value. US2 is also P1 and is what design partners will use first, so the first release candidate should contain US1 and US2.

### Incremental Delivery

1. Setup + Foundational → schema and gate in place, no behaviour change
2. US1 → complete, redacted record
3. US2 → query and export for site admins and organization owners
4. US5 → integrity chain and verification
5. US4 → retention with floor, legal holds, verifiable purges
6. US3 → instance stream
7. US6 → organization streams
8. US7 → human-only filter
9. Polish → metrics, swagger, lint, quickstart

Each step keeps compliance-off behaviour unchanged and can be validated with its own subtest of `TestAuditCompliance`.

### Parallel Team Strategy

After US1:

- Developer A: US2, then US7
- Developer B: US5, then US4
- Developer C: US3 (T055 once US4's T044 is merged), then US6

Coordinate edits to the shared router, struct, navbar and locale files listed under "Within Each User Story".

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Follow `AGENTS.md`: `make fmt` after `.go` edits, copyright header with the current year on new `.go` files, only `locale_en-US.json` among locales, `tw-*` utilities in templates, sizes as multiplications, error prefixes naming their own function, almost no comments
- Run one integration test with `make test-integration#TestAuditCompliance`, one unit test with `go test -run '^TestName$' ./path/`
- Commit after each task or logical group, using Conventional Commits
- Open points left for the security review by spec.md (recording failure does not block the action; completeness catalogue and redaction corpus) are not tasks here
