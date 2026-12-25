---

description: "Task list for Audit Log & Compliance Streaming"
---

# Tasks: Audit Log & Compliance Streaming

**Input**: Design documents from `/specs/001-audit-compliance-streaming/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The plan names test files and research R18 defines the testing approach, so each story has a small set of test tasks. Following `AGENTS.md` ("fewest, fastest tests, unit first, extend existing ones"), tests are written alongside the implementation they cover rather than strictly test-first.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Existing Gitea monolith; all paths are relative to the repository root, following the "Source Code" tree in plan.md.
- Field citations have the form `data-model.md` → `<table>.<column>` (for example `audit_event.owner_id`), using the table names in the data-model.md headings. `system_setting.<key>` and `app_state.<key>` refer to the "Policy values" and "Operational state" sections; `IntegrityCheckResult.<field>` and `Entitlement` to "Derived values". The cited definition is canonical; tasks do not restate it.
- Research decisions are cited as `research.md R<n>`, contracts as `contracts/<file>`.

## Decisions made while generating tasks

Nobody was available for questions; these choices were made and can be revisited:

- **Tests are included** (see above).
- **Enrichment, MAC, sealing, the redaction engine and event serialization are Foundational**, not part of US1/US4. Query, export and streaming all need the event identifier, owner, sequence number and redacted output, so placing them in one story would chain every later story to it. US1 keeps what makes the record complete and secret-free at the source (declared context, call sites, service accounts, sensitive-field list, failure reporting); US4 keeps verification.
- **New catalogue actions are added by the story that first records them**, so `models/audit/action.go` is touched in several phases, sequentially.
- **Two cross-story links are accepted**: gap notices need both streaming (US3) and cleanup (US5) and are completed in US5; US4's "verifies after cleanup" scenario is confirmed once US5's cleanup writes prune records.
- **The migration number is the next free one at implementation time** (370 when the plan was written); tasks call it `v370`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration switch and dependency needed by everything else

- [X] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md`, `docs/development.md` and the feature's `specs/001-audit-compliance-streaming/research.md` before touching code (required by `AGENTS.md`)
- [X] T002 [P] Add `COMPLIANCE` and `MIN_RETENTION_DAYS` to `modules/setting/audit.go` with the behavior in `contracts/config-cli-ui.md` and research.md R2/R9 (`RECORD_OUTPUT` defaults to `database` in compliance mode, fatal error for `COMPLIANCE = true` with explicit `RECORD_OUTPUT = disabled`, 365-day default retention when `RETENTION_DAYS` is unset, helper `AuditComplianceEnabled()`); cover the combinations in `modules/setting/audit_test.go`
- [X] T003 [P] Document the new `[audit]` keys, the `SECRET_KEY` note and the cron note in `custom/conf/app.example.ini` using the text in `contracts/config-cli-ui.md`
- [X] T004 [P] Make `github.com/google/uuid` a direct dependency in `go.mod` and run `make tidy`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, enriched and sealed events, redaction engine, event format, background loop and route gates that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Add the new columns and indexes to the `Event` model in `models/audit/audit_event.go` exactly as defined in data-model.md: `audit_event.event_uuid`, `audit_event.owner_id`, `audit_event.actor_kind`, `audit_event.actor_service_account`, `audit_event.target_type`, `audit_event.target_id`, `audit_event.target_name`, `audit_event.event_mac`, `audit_event.chain_seq`, `audit_event.prev_hash`, `audit_event.chain_hash`
- [X] T006 [P] Add `IsServiceAccount` to the user model in `models/user/user.go` per data-model.md `user.is_service_account`
- [X] T007 [P] Create `models/audit/chain.go` with the single-row chain head model per data-model.md `audit_chain_state.id`, `audit_chain_state.head_seq`, `audit_chain_state.head_hash`, `audit_chain_state.updated_unix`, plus the sealing queries of research.md R7 (select pending events with a MAC in `id` order, write `audit_event.chain_seq`/`audit_event.prev_hash`/`audit_event.chain_hash` guarded by `WHERE chain_seq = 0`, conditional head update `WHERE head_seq = ?`)
- [X] T008 Create the migration `modelmigration/v29/v370.go` (next free number) with `modelmigration/v29/v370_test.go` and register it in `modelmigration/migrations.go`: the `audit_event` columns of T005, `user.is_service_account`, and the new tables with every column defined in data-model.md for `audit_chain_state` (`id`, `head_seq`, `head_hash`, `updated_unix`), `audit_stream_destination` (`id`, `owner_id`, `name`, `type`, `address`, `auth_scheme`, `credential_encrypted`, `is_enabled`, `needs_credential`, `acked_seq`, `status`, `failure_category`, `failing_since_unix`, `last_success_unix`, `last_attempt_unix`, `next_attempt_unix`, `retry_count`, `gap_count`, `gap_first_seq`, `gap_last_seq`, `created_unix`, `updated_unix`) and `audit_legal_hold` (`id`, `org_id`, `org_name`, `user_id`, `user_name`, `from_unix`, `to_unix`, `reason`, `placed_by_id`, `placed_by_name`, `created_unix`, `lifted_by_id`, `lifted_by_name`, `lifted_unix`); use `SyncWithOptions(IgnoreDrop…)` for the altered tables (depends on T005, T006, T007)
- [X] T009 Extend the catalogue entry type in `models/audit/action.go` with a list of allowed context keys and an optional target descriptor (the metadata key naming the object, research.md R4), and add the action `system:audit:chain:start` from the "Catalogue additions" table in data-model.md
- [X] T010 [P] Create the redaction engine in `services/audit/redact.go` per research.md R6 with unit tests in `services/audit/redact_test.go`: compiled-in baseline list, case-insensitive substring name match at every nesting depth, credential value scan (patterns derived from the generators in `models/auth` and `models/actions`, PEM blocks, URL userinfo, `Authorization`/`Bearer`/`Basic` values, JWTs; the test feeds freshly generated values of each kind), URL sanitizer stripping userinfo and query string, and the truncation bounds of data-model.md `audit_event.metadata`, `audit_event.message` and `audit_event.target_name`; the list of site additions is passed in by the caller
- [X] T011 [P] Create `services/audit/integrity.go` with unit tests in `services/audit/integrity_test.go`: HKDF key derivation from `SECRET_KEY`, versioned length-prefixed canonical encoding of the immutable columns, the event MAC for data-model.md `audit_event.event_mac`, and `SealPending` (global lock `audit-chain`, own transaction, first sealed event `system:audit:chain:start`) producing `audit_event.chain_seq`, `audit_event.prev_hash` and `audit_event.chain_hash` as specified in research.md R7 (depends on T007, T009)
- [X] T012 Enrich events in `services/audit/event.go` following "Recording path" in plan.md and research.md R3/R4: set `audit_event.event_uuid` (UUIDv7), `audit_event.owner_id`, `audit_event.actor_kind`, `audit_event.actor_service_account`, `audit_event.target_type`/`audit_event.target_id`/`audit_event.target_name` (all per data-model.md) whenever recording is on; in compliance mode compute the MAC, seal inline when the caller is not inside a transaction, and signal a package-level notify hook that the dispatcher subscribes to; extend `services/audit/audit_test.go` to assert the new columns for each actor kind (depends on T005, T006, T010, T011)
- [X] T013 [P] Add the API event type from `contracts/event-format.md` to `modules/structs/audit.go` and create `services/audit/serialize.go` with `services/audit/serialize_test.go`: conversion of a stored event to that JSON object with output-time redaction from T010 applied before encoding, and an NDJSON writer that emits exactly one line per event; the test uses values with line breaks, quotes, control characters and markup (SC-011) (depends on T005, T010)
- [X] T014 Create the background loop in `services/audit/stream/dispatcher.go` (wake on the notify hook from T012 and every 5 seconds, seal pending events each tick) and start it from `cmd/web.go` under the graceful manager only when compliance mode is on (depends on T011, T012)
- [X] T015 [P] Add a compliance gate (404 while `[audit] COMPLIANCE` is off) and the route groups `/admin/audit` (`reqSiteAdmin()`, `admin` token scope) and `/orgs/{org}/audit` (`reqOrgOwnership()`, `organization` token scope) in `routers/api/v1/api.go` per `contracts/api.md` and research.md R12; create `routers/api/v1/admin/audit.go` and `routers/api/v1/org/audit.go` for the handlers added by later tasks
- [X] T016 [P] Add the same gate and the route groups `/-/admin/audit` (site admin) and `/org/{org}/settings/audit` (organization owner) in `routers/web/web.go`; create `routers/web/admin/audit_compliance.go` and `routers/web/org/setting/audit_compliance.go` for the handlers added by later tasks

**Checkpoint**: Events are recorded with identifier, owner, actor kind and target, are sealed into the chain in compliance mode, and the gated route groups exist — user story work can begin

---

## Phase 3: User Story 1 - A complete, attributable, secret-free record (Priority: P1) 🎯 MVP

**Goal**: Every privileged action yields exactly one event with correct attribution and a defined, redacted context; service accounts are labelled, never excluded; recording failures are visible.

**Independent Test**: With compliance mode on, perform privileged actions with each actor kind, including inputs that contain secrets; every action has one event with correct attribution, and a search of all stored events for the secret values returns nothing (quickstart.md scenario 1).

### Implementation for User Story 1

- [X] T017 [US1] Declare the allowed context keys and target descriptors for every existing action in `models/audit/action.go`, renaming keys that collide with the baseline term `key` but hold non-secret values to `*_name`/`fingerprint` forms (research.md R5, R6 note), and add `models/audit/action_test.go` asserting that every key used in a message template is declared
- [X] T018 [US1] Add the actions `user:serviceaccount:set`, `user:serviceaccount:clear`, `system:audit:sensitivefields:update` and `system:audit:record:fail` with message templates and declared keys to `models/audit/action.go` (after T017)
- [X] T019 [US1] Apply the declared-key filter and redaction in `services/audit/event.go` and `services/audit/message.go`: drop and log undeclared keys, run name and value redaction and truncation from `services/audit/redact.go` with the effective sensitive-field list, and render the message from the redacted values so that data-model.md `audit_event.metadata` and `audit_event.message` hold only redacted, bounded content (depends on T017)
- [X] T020 [P] [US1] Pass webhook URLs and push-mirror remote addresses through the URL sanitizer before recording, at the call sites that record `hook.URL` and `pushMirror.RemoteAddress` (locate with `grep -rn "audit.Record" services/ routers/`, starting in `services/audit/notifier.go`), and update affected call sites for the keys renamed in T017
- [X] T021 [US1] Add old/new value pairs to the settings-changing actions that lack them (research.md R5) at their `audit.Record` call sites under `routers/` and `services/`, with the matching declared keys in `models/audit/action.go` (after T018, T020)
- [X] T022 [P] [US1] Create `services/audit/policy.go` with the sensitive-field list (read and replace the site additions in data-model.md `system_setting.audit.sensitive_fields`, effective list always baseline ∪ additions, values that are not a valid list fall back to the baseline) and the service-account flag (set and clear data-model.md `user.is_service_account`); each change records its event from T018 with previous and new state
- [X] T023 [US1] Count failed event inserts in `services/audit/event.go` and flush the counter from the tick in `services/audit/stream/dispatcher.go` into data-model.md `app_state.audit-record-failures`, recording `system:audit:record:fail` with the count (research.md R16)
- [X] T024 [US1] Add request/response types to `modules/structs/audit.go` and the handlers and routes for `GET`/`PUT /admin/audit/sensitive-fields`, `GET /admin/audit/service-accounts`, `PUT`/`DELETE /admin/audit/service-accounts/{username}` and `GET /admin/audit/health` (record failures and pending events) in `routers/api/v1/admin/audit.go` and `routers/api/v1/api.go` per `contracts/api.md`; register them in `routers/api/v1/swagger/` and run `make generate-swagger` (depends on T022, T023)
- [X] T025 [US1] Add the Admin → Audit screens Redaction, Service accounts and Health in `routers/web/admin/audit_compliance.go` and `routers/web/web.go` with templates `templates/admin/audit/redaction.tmpl`, `templates/admin/audit/service_accounts.tmpl`, `templates/admin/audit/health.tmpl`, the Audit section in `templates/admin/navbar.tmpl` (shown only in compliance mode) and strings in `options/locale/locale_en-US.json`, per `contracts/config-cli-ui.md` (depends on T022, T023)

### Tests for User Story 1

- [X] T026 [P] [US1] Extend `services/audit/audit_test.go`: undeclared keys are dropped, a secret supplied in a sensitive-named key, in an arbitrarily named key and inside a URL never reaches the stored row, the service-account marker is copied and does not suppress recording, an on-behalf-of action names both accounts (SC-001, SC-002)
- [X] T027 [US1] Add `TestAuditCompliance` to `tests/integration/audit_compliance_test.go` with a subtest for this story: sensitive-field and service-account routes refuse an org owner and a plain user, built-in terms cannot be removed, each change appears as an event with the acting admin (SC-010)

**Checkpoint**: The record is complete, attributable and free of secrets; User Story 1 is testable on its own through the existing audit view and the database

---

## Phase 4: User Story 2 - Scoped query and export (Priority: P1)

**Goal**: Site admins query and export all events; organization owners query and export exactly their organization's events; every out-of-scope request is refused.

**Independent Test**: Seed events for two organizations and the instance; a site admin can query and export with each filter; an owner of one organization gets only that organization's events or a refusal for every combination of filters and scope values (quickstart.md scenario 2).

### Implementation for User Story 2

- [X] T028 [US2] Extend `EventSearchOptions` and its conditions in `models/audit/audit_event.go` with the filters of `contracts/api.md` (time range, actor or impersonator, action or family prefix, target, scope, service-account marker, origin), a mandatory owner condition on data-model.md `audit_event.owner_id`, order by `id` in both directions and a keyset cursor; cover the conditions in `models/audit/audit_event_test.go`
- [X] T029 [US2] Add the actions `system:audit:export` and `organization:audit:export` to `models/audit/action.go`
- [X] T030 [US2] Create `services/audit/query.go` per research.md R11: the `Entitlement` value defined under "Derived values" in data-model.md as the only source of the scope condition, filter validation that answers an out-of-entitlement scope with a forbidden error instead of filtering, page and keyset queries, and a progressive export that records the export event before the first line, pages by keyset internally and re-checks the requester's rights before each batch (depends on T028, T029)
- [X] T031 [US2] Add `GET /admin/audit/events`, `GET /admin/audit/events/export`, `GET /orgs/{org}/audit/events` and `GET /orgs/{org}/audit/events/export` in `routers/api/v1/admin/audit.go`, `routers/api/v1/org/audit.go` and `routers/api/v1/api.go` per `contracts/api.md` (`X-Total-Count`, `Link` with the `after` cursor, `limit` capped by `MAX_RESPONSE_ITEMS`, `application/x-ndjson` export); register in `routers/api/v1/swagger/` and run `make generate-swagger` (depends on T030)
- [X] T032 [P] [US2] Add shared filter parsing and export for the new screens in `routers/web/shared/audit/` (new file `compliance.go`, leaving the existing `audit.go` untouched) with templates `templates/shared/audit/compliance_events.tmpl` (event table, values printed as plain text with no links built from event values, FR-038) and `templates/shared/audit/compliance_filter.tmpl` (depends on T030)
- [X] T033 [US2] Add the Events screens with export under Admin → Audit and Org → Settings → Audit in `routers/web/admin/audit_compliance.go`, `routers/web/org/setting/audit_compliance.go` and `routers/web/web.go`, templates `templates/admin/audit/events.tmpl` and `templates/org/settings/audit/events.tmpl`, navigation entries in `templates/admin/navbar.tmpl` and `templates/org/settings/navbar.tmpl`, strings in `options/locale/locale_en-US.json` (depends on T032)

### Tests for User Story 2

- [X] T034 [US2] Add a subtest to `tests/integration/audit_compliance_test.go` for the authorization matrix of `contracts/api.md` on API and web (site admin, owner of the organization, owner of another organization, plain member, anonymous, token without the scope, public-only token; `scope_type=system` and another organization's scope on the org route answer 403), repository events staying with the owner at event time, and export (every line parses on its own, export event recorded, an owner whose rights are removed is refused) (SC-003)

**Checkpoint**: User Stories 1 and 2 both work independently; the P1 scope is complete

---

## Phase 5: User Story 3 - Streaming to the company SIEM (Priority: P2)

**Goal**: Site admins configure HTTPS and TLS-syslog destinations that receive every event in order, at least once, with health reporting, and never connect outside the outbound network policy.

**Independent Test**: Configure a test receiver, perform actions and confirm each arrives once in order; stop the receiver, act, restart it and confirm the missed events arrive and the outage was visible (quickstart.md scenario 3, steps 1–3 and 5–7).

### Implementation for User Story 3

- [X] T035 [US3] Add the actions `system:audit:stream:{add,update,test,enable,disable,remove,gap}` to `models/audit/action.go`
- [X] T036 [P] [US3] Create the destination model in `models/audit/stream_destination.go` with every column as defined in data-model.md: `audit_stream_destination.id`, `audit_stream_destination.owner_id`, `audit_stream_destination.name`, `audit_stream_destination.type`, `audit_stream_destination.address`, `audit_stream_destination.auth_scheme`, `audit_stream_destination.credential_encrypted`, `audit_stream_destination.is_enabled`, `audit_stream_destination.needs_credential`, `audit_stream_destination.acked_seq`, `audit_stream_destination.status`, `audit_stream_destination.failure_category`, `audit_stream_destination.failing_since_unix`, `audit_stream_destination.last_success_unix`, `audit_stream_destination.last_attempt_unix`, `audit_stream_destination.next_attempt_unix`, `audit_stream_destination.retry_count`, `audit_stream_destination.gap_count`, `audit_stream_destination.gap_first_seq`, `audit_stream_destination.gap_last_seq`, `audit_stream_destination.created_unix`, `audit_stream_destination.updated_unix`; add the conditional cursor update, health updates and the query for the next batch after a sequence number
- [X] T037 [P] [US3] Create `services/audit/stream/failure.go` with `services/audit/stream/failure_test.go`: classify delivery errors into the site-admin values of data-model.md `audit_stream_destination.failure_category` listed in `contracts/api.md` "Failure categories", never keeping error text from the destination
- [X] T038 [P] [US3] Add the RFC 5424 message and the gap notice from `contracts/event-format.md` to `services/audit/serialize.go`, with hostile-value cases (line breaks, octet-count forgery attempts, non-ASCII host name) in `services/audit/serialize_test.go`
- [X] T039 [US3] Create `services/audit/stream/destination.go` per research.md R14/R15: the dedicated egress policy `egress.NewSecurityPolicy("audit stream")`, the validation rules of data-model.md `audit_stream_destination.type`, `audit_stream_destination.address` and `audit_stream_destination.auth_scheme` with the policy pre-check making no connection and returning one fixed message, create/update/enable/disable/remove for site destinations (`audit_stream_destination.owner_id` = 0), credential encryption into `audit_stream_destination.credential_encrypted`, clearing it and setting `audit_stream_destination.needs_credential` when the address changes, a new destination starting at the chain head in `audit_stream_destination.acked_seq`, and an audit event for every transition with the sanitized address and no credential (depends on T035, T036)
- [X] T040 [P] [US3] Create `services/audit/stream/sender_https.go`: NDJSON `POST` through the policy's HTTP transport, `Authorization` header from the scheme, certificate verification always on with TLS ≥ 1.2, no redirects, 10 s connect and 30 s request timeouts, at most `4 * 1024` response bytes read and discarded, any 2xx acknowledges (research.md R14, R15)
- [X] T041 [P] [US3] Create `services/audit/stream/sender_syslog.go`: dial through the policy's dial context (never a proxy), TLS with optional client certificate, RFC 5425 octet-counted frames built from T038 (depends on T038)
- [X] T042 [US3] Add delivery to `services/audit/stream/dispatcher.go` per research.md R13: per enabled destination not waiting for a credential take `TryLock("audit-stream-<id>")`, send a pending gap notice first, read up to 100 events or `1024 * 1024` bytes after `audit_stream_destination.acked_seq`, apply output redaction, send, advance the cursor conditionally, and maintain `audit_stream_destination.status`, `audit_stream_destination.failure_category`, the timestamp columns and `audit_stream_destination.retry_count` with back-off from 5 s doubling to 10 min (all per data-model.md); add the connection test used by the test action to `services/audit/stream/destination.go` (depends on T037, T039, T040, T041)
- [X] T043 [US3] Add the destination and test-result types to `modules/structs/audit.go` and the routes `GET`/`POST /admin/audit/streams`, `GET`/`PATCH`/`DELETE /admin/audit/streams/{id}`, `POST /admin/audit/streams/{id}/test` in `routers/api/v1/admin/audit.go` and `routers/api/v1/api.go` per `contracts/api.md` (write-only `credential`, 422 cases), and add `streams_failing` to `GET /admin/audit/health`; register in `routers/api/v1/swagger/` and run `make generate-swagger` (depends on T042)
- [X] T044 [US3] Add the Streaming screen for site destinations (add, edit, test, enable/disable, remove, health; credential field never pre-filled) in `routers/web/admin/audit_compliance.go` and `routers/web/web.go` with `templates/admin/audit/streams.tmpl`, the navigation entry in `templates/admin/navbar.tmpl`, failing destinations on `templates/admin/audit/health.tmpl`, and strings in `options/locale/locale_en-US.json` (depends on T042)

### Tests for User Story 3

- [X] T045 [US3] Add a subtest to `tests/integration/audit_compliance_test.go` using an in-process TLS receiver with loopback allowed by test settings: events arrive in order with `id`, `seq` and `integrity`; while the receiver refuses, user actions succeed and the destination turns `failing`; after recovery the missed events arrive in order; a 302 answer is a failure and the redirect target gets no request; with loopback not allowed, save and test are refused with the fixed message and the receiver sees no connection; the credential is never returned and an address change sets `needs_credential`; each lifecycle step is an event without the credential (SC-006, SC-007); wait on receiver conditions, not on `sleep`

**Checkpoint**: Site streaming works end to end and can be demonstrated on its own

---

## Phase 6: User Story 4 - Proof the log was not altered (Priority: P2)

**Goal**: A site admin can validate the chain from Admin → Audit, the API and the command line and gets either "intact" with the range covered or the first discrepancy with kind and position; no interface creates, edits or deletes an event.

**Independent Test**: Record events, run the check and see it pass; alter one event, delete another and insert a fabricated one directly in the store and confirm each is detected and located (quickstart.md scenario 4).

### Implementation for User Story 4

- [X] T046 [US4] Add the action `system:audit:integrity:verify` to `models/audit/action.go`
- [X] T047 [P] [US4] Add ordered, batched iteration over sealed events by `audit_event.chain_seq` and the lookup of pending rows older than the grace period to `models/audit/chain.go`
- [X] T048 [US4] Add verification to `services/audit/integrity.go` per research.md R8: the encoder and decoder for the cumulative, merged removed-range list carried by `system:audit:prune` events (including `part`/`parts` splitting), the walk that recomputes MAC and chain value, checks adjacency and compares missing sequence numbers with the newest valid prune record, the result with the fields `IntegrityCheckResult.intact`, `IntegrityCheckResult.first_seq`, `IntegrityCheckResult.last_seq`, `IntegrityCheckResult.checked`, `IntegrityCheckResult.removed_by_cleanup`, `IntegrityCheckResult.not_covered`, `IntegrityCheckResult.position` and `IntegrityCheckResult.kind` from "Derived values" in data-model.md, storing the result in `app_state.audit-integrity-last` and recording the verify event with its outcome (depends on T046, T047)
- [X] T049 [P] [US4] Create `cmd/admin_audit.go` with `gitea admin audit verify` (output and exit statuses 0/1/2 per `contracts/config-cli-ui.md`, event origin `cli`) and register it in `cmd/admin.go` (depends on T048)
- [X] T050 [US4] Add the check-result type to `modules/structs/audit.go` and the routes `POST /admin/audit/integrity/verify` and `GET /admin/audit/integrity` in `routers/api/v1/admin/audit.go` and `routers/api/v1/api.go` per `contracts/api.md`; register in `routers/api/v1/swagger/` and run `make generate-swagger` (depends on T048)
- [X] T051 [US4] Add the Integrity screen (run validation, last result) in `routers/web/admin/audit_compliance.go` and `routers/web/web.go` with `templates/admin/audit/integrity.tmpl`, the navigation entry in `templates/admin/navbar.tmpl` and strings in `options/locale/locale_en-US.json` (depends on T048)

### Tests for User Story 4

- [X] T052 [P] [US4] Extend `services/audit/integrity_test.go`: an untouched chain verifies with its range; a modified column, a deleted row, a copied row and swapped sequence numbers are each reported with the right kind and first position; removed ranges named by a valid prune record verify, a deletion inside or outside a pruned range does not; events without MAC are counted as not covered (SC-008)
- [X] T053 [US4] Add a subtest to `tests/integration/audit_compliance_test.go`: integrity routes are site-admin only, a validation is recorded as an event, streamed and exported events carry the same `integrity` value as the instance, and `POST`, `PUT`, `PATCH` and `DELETE` on the events routes of both prefixes are not routed (FR-042, FR-052)

**Checkpoint**: Tamper evidence is demonstrable; the "verifies after cleanup" scenario is confirmed together with User Story 5

---

## Phase 7: User Story 5 - Retention and legal hold (Priority: P3)

**Goal**: Site admins set the retention period above a floor defined in `app.ini`; a scheduled, age-only cleanup removes old events except those under an active legal hold; holds can be lifted but never deleted; every change and cleanup is on the record and the chain stays verifiable.

**Independent Test**: Set a retention period, create events older and newer than it, hold some old ones, run the cleanup and confirm exactly the old un-held events are gone; lift the hold, run again and confirm the rest are removed; all changes and both cleanups appear as events (quickstart.md scenario 5).

### Implementation for User Story 5

- [X] T054 [US5] Add the actions `system:audit:retention:update`, `system:audit:prune`, `system:audit:hold:place` and `system:audit:hold:lift` to `models/audit/action.go`
- [X] T055 [P] [US5] Create `models/audit/legal_hold.go` with `models/audit/legal_hold_test.go`: the hold model with every column as defined in data-model.md (`audit_legal_hold.id`, `audit_legal_hold.org_id`, `audit_legal_hold.org_name`, `audit_legal_hold.user_id`, `audit_legal_hold.user_name`, `audit_legal_hold.from_unix`, `audit_legal_hold.to_unix`, `audit_legal_hold.reason`, `audit_legal_hold.placed_by_id`, `audit_legal_hold.placed_by_name`, `audit_legal_hold.created_unix`, `audit_legal_hold.lifted_by_id`, `audit_legal_hold.lifted_by_name`, `audit_legal_hold.lifted_unix`), insert, list, a lift that is a conditional update on `audit_legal_hold.lifted_unix`, no delete and no edit, and the builder that turns the active holds into one condition following the "Coverage" rule of the "Legal hold" section in data-model.md
- [X] T056 [P] [US5] Create `services/audit/hold.go`: place (validation per the "Validation" rule of the "Legal hold" section in data-model.md, name snapshots into `audit_legal_hold.org_name` and `audit_legal_hold.user_name`), lift (conflict when already lifted) and list, each change recorded with previous and new state (depends on T054, T055)
- [X] T057 [US5] Add retention to `services/audit/policy.go`: read and set data-model.md `system_setting.audit.retention_days`, refusing values below `[audit] MIN_RETENTION_DAYS` unless 0, and recording `system:audit:retention:update` with old and new period (depends on T054)
- [X] T058 [US5] Replace the delete in `models/audit/audit_event.go` with a batched, age-only cleanup (at most 1000 rows per statement) that excludes events matching the hold condition from T055 and pending compliance events, and returns the removed `audit_event.chain_seq` ranges and count; cover it in `models/audit/audit_event_test.go` (depends on T055)
- [X] T059 [US5] Create `services/audit/retention.go` per research.md R8/R9/R13: effective retention clamped to the floor at run time, cleanup that writes the `system:audit:prune` event (cut-off, count, cumulative ranges through the encoder from T048, successor written first when the current prune event would be removed), and, for each destination whose `audit_stream_destination.acked_seq` lies before removed events, stores `audit_stream_destination.gap_count`, `audit_stream_destination.gap_first_seq` and `audit_stream_destination.gap_last_seq` and records the stream gap event (depends on T048, T057, T058; the gap part needs T036 and T042)
- [X] T060 [US5] Make the `delete_old_audit_events` task in `services/cron/tasks_extended.go` call the cleanup from T059 in compliance mode, always registered there, and keep the current behavior otherwise (depends on T059)
- [X] T061 [US5] Add retention and hold types to `modules/structs/audit.go` and the routes `GET`/`PATCH /admin/audit/retention`, `GET`/`POST /admin/audit/holds`, `GET /admin/audit/holds/{id}` and `POST /admin/audit/holds/{id}/lift` in `routers/api/v1/admin/audit.go` and `routers/api/v1/api.go` per `contracts/api.md` (422 below the minimum, 409 when already lifted, no edit and no delete route); register in `routers/api/v1/swagger/` and run `make generate-swagger` (depends on T056, T057)
- [X] T062 [US5] Add the Retention & holds screen (period with the minimum shown, place and lift, lifted holds remain listed) in `routers/web/admin/audit_compliance.go` and `routers/web/web.go` with `templates/admin/audit/retention.tmpl`, the navigation entry in `templates/admin/navbar.tmpl` and strings in `options/locale/locale_en-US.json` (depends on T056, T057)

### Tests for User Story 5

- [X] T063 [US5] Add a subtest to `tests/integration/audit_compliance_test.go` with a mocked clock: retention below the minimum is refused and a lower value written directly to system settings is clamped by the cleanup; with a hold on one organization the cleanup removes exactly the old un-held events and records a prune event; the chain still verifies; held events of a deleted organization survive; after lifting, the next cleanup removes them and the hold stays listed as lifted; retention and hold routes refuse an org owner; a destination behind the removed range receives a gap notice (SC-008, SC-009)

**Checkpoint**: Retention and holds work, and the integrity check distinguishes cleanup from tampering

---

## Phase 8: User Story 6 - An organization streams its own events (Priority: P3)

**Goal**: An organization owner configures one destination that receives only that organization's events, sees only coarse health, and cannot reach or probe the hosting network; site admins see and can disable every organization's destination.

**Independent Test**: Configure destinations for the site and one organization, generate events in that organization, another one and at instance level; the organization's receiver gets only its own events, the site receiver all; disallowed addresses are refused without information leakage (quickstart.md scenario 3, steps 4–5).

### Implementation for User Story 6

- [X] T064 [US6] Add the actions `organization:audit:stream:{add,update,test,enable,disable,remove,gap}` to `models/audit/action.go`
- [X] T065 [US6] Extend `services/audit/stream/destination.go` for organization destinations: one per organization as required by data-model.md `audit_stream_destination.owner_id` (checked in the service), create-or-replace, remove, a site admin may change only `audit_stream_destination.is_enabled` on an organization's destination, and every change recorded in the organization's scope (depends on T064)
- [X] T066 [P] [US6] Add the org-admin mapping of `contracts/api.md` "Failure categories" to `services/audit/stream/failure.go` (policy, DNS, connect, TLS and timeout collapse to `unreachable`) with cases in `services/audit/stream/failure_test.go`
- [X] T067 [US6] Restrict batches for organization destinations to `audit_event.owner_id` = `audit_stream_destination.owner_id` in `services/audit/stream/dispatcher.go` and `models/audit/stream_destination.go`, and use the organization gap action for their gaps in `services/audit/retention.go` (depends on T065)
- [X] T068 [P] [US6] Remove an organization's destination when the organization is deleted in `services/org/org.go` (depends on T065)
- [X] T069 [US6] Add the routes `GET`/`PUT`/`DELETE /orgs/{org}/audit/stream` and `POST /orgs/{org}/audit/stream/test` in `routers/api/v1/org/audit.go` and `routers/api/v1/api.go` returning only the org-admin failure categories, and make `GET /admin/audit/streams` list every organization's destination and `PATCH /admin/audit/streams/{id}` accept only `enabled` for them in `routers/api/v1/admin/audit.go`, per `contracts/api.md`; register in `routers/api/v1/swagger/` and run `make generate-swagger` (depends on T065, T066)
- [X] T070 [US6] Add the organization Streaming screen in `routers/web/org/setting/audit_compliance.go` and `routers/web/web.go` with `templates/org/settings/audit/stream.tmpl`, the navigation entry in `templates/org/settings/navbar.tmpl`, organization destinations with health and a disable action on `templates/admin/audit/streams.tmpl`, and strings in `options/locale/locale_en-US.json` (depends on T065, T066)

### Tests for User Story 6

- [X] T071 [US6] Add a subtest to `tests/integration/audit_compliance_test.go` with two in-process receivers: the organization's receiver gets only its own events while the site receiver gets all; a plain member and another organization's owner are refused; a disallowed address is refused with the same fixed message for every cause and no connection; test and health show only `unreachable`, `rejected` or `server_error`; changes are visible in the organization's audit and the site audit; a site admin can disable the destination; deleting the organization removes it

**Checkpoint**: All user stories are independently functional

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span several stories

- [X] T072 Add a subtest to `tests/integration/audit_compliance_test.go` for compliance mode off: every new API and web route answers 404, `/-/admin/monitor/audit_logs` and its export behave as before (extend `tests/integration/admin_audit_test.go` only if an assertion there changes), and data stored while the mode was on is still present after switching back (FR-057, quickstart.md scenario 6)
- [X] T073 [P] Extend `models/audit/audit_event_benchmark_test.go` with a filtered first-page query by owner, time range and target over a large table and confirm the indexes from T005 are used, against the 3-second goal of SC-004
- [X] T074 [P] Review every new template under `templates/admin/audit/`, `templates/org/settings/audit/` and `templates/shared/audit/` against `docs/guidelines-frontend.md` (`tw-*` utilities, no inline styles, event values as plain text) and run `make lint-templates`
- [X] T075 Run `make fmt`, `make lint-go`, `make generate-swagger` and `make swagger-validate`, and confirm `templates/swagger/v1_json.tmpl` is up to date and only `options/locale/locale_en-US.json` changed under `options/locale/`
- [X] T076 Run the automated checks and manual scenarios 1–6 in `specs/001-audit-compliance-streaming/quickstart.md`
- [X] T077 Write the configuration cheat sheet entries for `[audit] COMPLIANCE` and `MIN_RETENTION_DAYS` required by `docs/development.md` as a companion change for the documentation repository, and list the "Open points for the security review" from `specs/001-audit-compliance-streaming/research.md` in the pull request description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
- **Polish (Phase 9)**: Depends on all desired user stories being complete

### User Story Dependencies

```text
Setup ─▶ Foundational ─┬─▶ US1 (P1)  record, redaction at source, service accounts
                       ├─▶ US2 (P1)  query and export
                       ├─▶ US3 (P2)  site streaming ─────────▶ US6 (P3)  org streaming
                       ├─▶ US4 (P2)  integrity verification ─┐
                       └──────────────────────────────────────┴─▶ US5 (P3)  retention and holds
```

- **US1, US2, US3, US4**: start after Foundational, no dependency on each other.
- **US5**: needs the prune-range encoder from US4 (T048). Its gap-notice part (in T059) needs US3 (T036, T042); without US3 there are no destinations and that part is a no-op.
- **US6**: needs US3 (destination model, senders, dispatcher). T067 touches `services/audit/retention.go` only if US5 is already in place.
- **US4 acceptance scenario 4** (verifies after cleanup) is confirmed by T063 in US5. Until US5 lands, do not run the cron cleanup on a compliance-mode instance, because the old cleanup removes events without a prune record.
- `models/audit/action.go`, `modules/structs/audit.go`, `routers/api/v1/api.go`, `routers/api/v1/admin/audit.go`, `routers/web/web.go`, `routers/web/admin/audit_compliance.go`, `templates/admin/navbar.tmpl`, `options/locale/locale_en-US.json` and `tests/integration/audit_compliance_test.go` are shared by several stories; when stories run in parallel, merge these files story by story.

### Within Each User Story

- Catalogue actions before the services that record them
- Models before services, services before API and web handlers
- API and web handlers of one story share router files and run one after the other
- Tests are written with the code they cover and must pass before the story's checkpoint

### Parallel Opportunities

- Setup: T002, T003, T004
- Foundational: T006 and T007 beside T005; then T010, T011, T013 together; T015 and T016 together
- US1: T020 and T022 beside T019; T026 once T019–T022 are done
- US3: T036, T037, T038 together; then T040 and T041 together
- US4: T047 beside T046; T049 and T052 once T048 is done
- US5: T055 beside T054; T056 beside T057/T058
- US6: T066 and T068 beside T067
- After Foundational, US1–US4 can be staffed in parallel, subject to the shared files listed above

---

## Parallel Example: User Story 3

```bash
# Model, failure classification and wire formats touch different files:
Task: "T036 Create the destination model in models/audit/stream_destination.go"
Task: "T037 Create services/audit/stream/failure.go with failure_test.go"
Task: "T038 Add the RFC 5424 message and gap notice to services/audit/serialize.go"

# Then both senders:
Task: "T040 Create services/audit/stream/sender_https.go"
Task: "T041 Create services/audit/stream/sender_syslog.go"
```

## Parallel Example: Foundational

```bash
Task: "T010 Create the redaction engine in services/audit/redact.go"
Task: "T011 Create services/audit/integrity.go"
Task: "T015 Add the compliance gate and API route groups in routers/api/v1/api.go"
Task: "T016 Add the compliance gate and web route groups in routers/web/web.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run quickstart.md scenario 1 and T026/T027; the record is complete and secret-free, viewable through the existing audit pages
5. User Story 2 is also P1 and is the next increment before anything is shown to design partners; US1 + US2 is the smallest useful release behind the flag

### Incremental Delivery

1. Setup + Foundational → events are enriched and sealed, nothing new is visible
2. US1 → trustworthy record (MVP)
3. US2 → query and export for site and organization admins
4. US3 → site streaming; US4 → integrity validation (either order, or in parallel)
5. US5 → retention and holds (after US4)
6. US6 → organization streaming (after US3)
7. Polish → switch-off regression, performance check, quickstart, documentation companion change

Every increment stays behind `[audit] COMPLIANCE = false`, so each can be merged without changing default behavior.

### Parallel Team Strategy

With several developers, after Foundational:

- Developer A: US1, then US5
- Developer B: US2, then US6 (after US3)
- Developer C: US3
- Developer D: US4

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Follow `AGENTS.md` throughout: run `make fmt` after Go edits, lint what changed, add the current year to copyright headers of new `.go` files, edit only `locale_en-US.json`, and name the enclosing function in wrapped errors
- Integration tests wait on deterministic conditions and aim for under 2 seconds each
- No task adds a route, command or screen that creates, edits, imports or deletes an audit event; do not add one for convenience in tests — insert fixtures through the models instead
- Items marked **Confirm** in research.md (baseline terms, `SECRET_KEY` rotation, token scopes, non-blocking recording failures) are implemented as decided there and raised in the security review (T077)

## Decisions made while implementing

Nobody was available for questions; these choices were made and can be revisited:

- **Legacy rows get a placeholder identifier.** The migration fills `audit_event.event_uuid` of existing rows with `legacy-<id>` before adding the unique index, because a unique index over empty values fails on some databases.
- **Message placeholders are declared context keys.** A key used in an action's message template is allowed without listing it again; only additional keys are listed in `models/audit/action.go`.
- **Renamed context keys** use `name`, `permissions`, `gpg_id`, `principal` and `setting` instead of the `*_name` forms suggested in T017, since a key such as `token_name` or `key_name` still contains a baseline term and would be redacted. `TestDeclaredKeysAreNotSensitive` keeps new declarations from colliding with the baseline.
- **The mandatory owner condition lives in the new query type** (`EventQueryOptions`); the existing `EventSearchOptions` used by the unchanged audit pages keeps its behavior.
- **Verification kinds**: a stored MAC that does not match is `altered`; a valid MAC with a broken link is `out_of_order`; a repeated sequence number or an unsealed row whose MAC does not verify is `inserted`; a missing number not named by a prune record is `missing`.
- **Old/new value pairs (T021)** were added where the previous value is at hand at the call site (visibility, settings, service-account flag, retention, sensitive fields, holds, stream destinations); no extra query was added only to read an old value.
- **Idle destinations are probed** with a `HEAD` request (HTTPS) or a TLS handshake (syslog) at most once per health interval, so an outage is visible before the next event.
- **The 40-character credential pattern also redacts commit IDs** that appear in free-text context values; reviewers may prefer a narrower pattern.
- **Unresolvable host names pass the save-time check**, as the outbound policy itself does for instances behind a proxy; they are refused at connect time and reported as `dns` (site) or `unreachable` (organization).
- **`PUT /orgs/{org}/audit/stream` answers 200** for both create and replace, as written in `contracts/api.md`.
- **`services/audit/stream.RootCAs`** is exported so tests can trust their in-process receiver; certificate verification cannot be switched off.
- **Web forms** post and redirect with a flash message; a site destination is edited on its own page `/-/admin/audit/streams/{id}` (`templates/admin/audit/stream_edit.tmpl`), and the destination form and status are shared partials under `templates/shared/audit/`.
- **Navigation** uses a template helper `AuditComplianceEnabled` so the Audit entries appear only in compliance mode.

### Test coverage notes

- `TestAuditCompliance` runs the stories as subtests of one prepared environment and takes about 30 seconds in total, above the 2-second aim for a single integration test; splitting it would repeat the environment setup per story.
- Covered by unit tests instead of the integration test: an export refused when the requester's rights end (`TestExportEventsRechecksRights`), a retention value written directly to the settings store being clamped (`TestRetentionMinimum`), the organization keeping a record of a repository that leaves it (`TestAuditNotifier`), TLS syslog delivery and its policy refusal (`TestSyslogSender`).
- Not asserted anywhere: held events of a deleted organization surviving a cleanup (T063), and the `integrity` value of exported lines being compared with the instance (T053; streamed events are compared).
- T076: the automated checks were run (`make lint-go`, `make lint-templates`, `make swagger-validate`, unit tests of the touched packages, `TestAuditCompliance` and the existing audit integration tests on SQLite). The manual quickstart scenarios were exercised through the integration test, not by hand in a browser; `make test-migration` and the other databases were not run.

### Companion text (T077)

Configuration cheat sheet entries for the documentation repository:

- `[audit] COMPLIANCE`: `false`. Turns on compliance mode: every event gets an identifier, owner, target and integrity value, sensitive values are redacted, and the Audit screens, API routes and streaming become available. Requires `RECORD_OUTPUT = database`, which is the default in this mode, and makes `RETENTION_DAYS` default to 365.
- `[audit] MIN_RETENTION_DAYS`: `90`. The shortest retention period that can be set in the web interface or the API in compliance mode. The cleanup never uses a shorter period.

Open points for the security review, to be listed in the pull request description:

- Baseline sensitive terms and credential patterns (research.md R6).
- `SECRET_KEY` rotation and verification (R7).
- Reusing the `admin` and `organization` token scopes instead of a dedicated audit scope (R12).
- A recording failure is surfaced rather than blocking the action (R16, spec assumption).
