# Tasks: Audit Log & Compliance Streaming

**Input**: Design documents from `/specs/001-audit-compliance-streaming/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R16), data-model.md, contracts/audit-api.md, contracts/stream-formats.md, quickstart.md

**Tests**: The plan and quickstart call for unit tests, one integration suite (`TestAuditCompliance*`) and one e2e test. Per `AGENTS.md`, keep them few and fast: extend existing test files where possible and prefer unit tests for isolated logic.

**Organization**: Tasks are grouped by user story. Every new code path is gated by `setting.Audit.Compliance` (R16).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on incomplete tasks)
- **[Story]**: User story label (US1–US7)
- Citations like `data-model.md` `audit_event.seq` name the canonical field definition; constraints are not restated here.

## Conventions (apply to all tasks)

- Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md` (templates), `docs/testing.md` and `docs/development.md` before starting.
- Imports use `gitea.dev/...`; alias `models/audit` as `audit_model` in services/routers (existing convention).
- New `.go` files carry the 2026 copyright header; error prefixes name their own function.
- Run `make fmt` after `.go` edits; only edit `options/locale/locale_en-US.json` for locale strings.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration surface and package skeletons

- [X] T001 Add `COMPLIANCE` (default false), `CHAIN` (default true under COMPLIANCE), `MIN_RETENTION_DAYS` (default 90) and stream tunables (`BATCH_SIZE`, backoff bounds) to the audit settings in `modules/setting/audit.go`; make `COMPLIANCE = true` force recording on (R1, R15)
- [X] T002 [P] Document the new `[audit]` options in `custom/conf/app.example.ini`
- [X] T003 [P] Create API request/response structs with swagger annotations (Event, Query result, Validate result, Retention, Hold, SensitiveFields, Destination and its create/edit options with write-only `credential`) per `contracts/audit-api.md` in `modules/structs/audit.go`
- [X] T004 [P] Add `NewAuditStreamPolicy()` on `[security] ALLOWED_HOST_LIST` using the webhook policy engine, plus a unit test, in `modules/egress/policies.go` (R12)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models and the central write path that all stories build on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Write migration `modelmigration/v28/v356.go` creating `audit_event` columns `seq`, `org_id`, `outcome`, `actor_service_account`, `prev_hash`, `hash` and indexes (see `data-model.md` `audit_event.*`), tables `audit_chain_state`, `audit_checkpoint`, `audit_destination`, `audit_legal_hold` (see `data-model.md` for each table's fields), `user.is_service_account` (see `data-model.md` `user.is_service_account`), and the `org_id` backfill of existing rows (R9); register it as 356 in `modelmigration/migrations.go`
- [X] T006 [P] Add a migration test with fixture rows covering the backfill and new defaults in `modelmigration/v28/v356_test.go`
- [X] T007 Extend the `AuditEvent` model with the new columns (`audit_event.seq`, `audit_event.org_id`, `audit_event.outcome`, `audit_event.actor_service_account`, `audit_event.prev_hash`, `audit_event.hash` in `data-model.md`), outcome constants, and a keyset search (`after` seq cursor, time/actor/action/target filters, owner-org filter, bounded limit, legacy `seq = 0` rows ordered by id) in `models/audit/audit_event.go` (R10)
- [X] T008 [P] Add the new action constants (`audit.query`, `audit.export`, `audit.validate`, `audit.purge`, `audit.chain.disable`, `service_account.set`, retention, hold, destination and sensitive-field actions) in `models/audit/action.go`
- [X] T009 [P] Add `IsServiceAccount` (`user.is_service_account`, `data-model.md`) to `models/user/user.go`
- [X] T010 [P] Add the `AuditChainState` and `AuditCheckpoint` models (`audit_chain_state.*`, `audit_checkpoint.*` in `data-model.md`) in `models/audit/chain.go`
- [X] T011 [P] Add the `AuditDestination` model with CRUD, cursor and health updates (`audit_destination.*` in `data-model.md`; one instance destination and at most one per org) in `models/audit/destination.go`
- [X] T012 [P] Add the `AuditLegalHold` model with create, lift (never delete) and list, validating that exactly one criterion is primary (`audit_legal_hold.*` in `data-model.md`) in `models/audit/hold.go`
- [X] T013 Refactor `writeEvent` in `services/audit/event.go` into a single compliance-gated write path (set `org_id` from org scopes and repo owner, outcome, service-account marker; leave flag-off behavior unchanged) so later stories hook into it (R1, R8, R9, R16)
- [X] T014 Add enablement handling: on first start under `COMPLIANCE` write an `enable` checkpoint at the last pre-existing id and initialize `audit_chain_state` (see `data-model.md` `audit_checkpoint.kind`, `audit_checkpoint.from_seq`, `audit_checkpoint.to_seq`) in `services/audit/chain.go` and call it from startup init (R4)
- [X] T015 [P] Add a model unit test for keyset search, org filter and outcome defaults, extending the existing test in `models/audit/audit_event_test.go`

**Checkpoint**: Schema and write path ready; user stories can begin

---

## Phase 3: User Story 1 - Complete, attributable record (Priority: P1) 🎯 MVP

**Goal**: Every privileged action, including denied attempts, service-account and runner actions, is recorded with full attributes.

**Independent Test**: Perform one privileged action per subsystem as user, token, service account, runner and denied user; each event has all attributes (quickstart scenario 1).

- [X] T016 [US1] Record the acting token and owning user (`ActorCredential`) and runner actors (`runner:<id>`) in the audit context builders in `services/audit/event.go` and `services/audit/audit.go` (R8)
- [X] T017 [US1] Mark `actor_service_account` from the actor's `is_service_account` at event time, never suppressing recording, in `services/audit/event.go` (FR-003)
- [X] T018 [P] [US1] Audit the service-account flag change (`service_account.set`, old and new value) and add the `service_account` field to `PATCH /api/v1/admin/users/{username}` in `routers/api/v1/admin/user.go` and the user edit form in `routers/web/admin/users.go`, `templates/admin/user/edit.tmpl` (FR-006)
- [X] T019 [P] [US1] Add `RecordDenied` (outcome `denied`/`failed`, attempted identity and IP for unknown actors) in `services/audit/event.go` (FR-004)
- [X] T020 [US1] Call `RecordDenied` from the permission middleware denial branches (`reqSiteAdmin`, `reqOrgOwnership`, `reqRepoAdmin` and the web admin equivalents) in `routers/api/v1/api.go`, `routers/web/web.go` and `routers/common/` as needed (R8)
- [X] T021 [US1] Audit the coverage gaps for authentication, repositories, organizations, packages, Actions and administration against stable action names (FR-002); add missing `audit.Record*` calls in the owning services/routers and a short list of any intentionally unaudited paths in `specs/001-audit-compliance-streaming/research.md` under R8
- [X] T022 [US1] Implement the persistent retry queue `audit_retry` with a system notice and error log on first failure and on overflow; fail the action when the queue push also fails (FR-023, R5) in `services/audit/retry.go`, wired from `services/audit/event.go`
- [X] T023 [P] [US1] Unit tests for token/runner/service-account attribution, denied outcome and retry-queue fallback in `services/audit/event_test.go`

**Checkpoint**: US1 independently testable — MVP

---

## Phase 4: User Story 2 - Secrets never appear (Priority: P1)

**Goal**: No secret reaches storage, query, export or stream, whichever field or representation carries it.

**Independent Test**: Corpus of listed, unlisted, nested, array and free-text secrets yields only `***` (quickstart scenario 2).

- [X] T024 [US2] Implement name- and pattern-based redaction (case-insensitive names at any depth including arrays, built-in list, admin additions from `system_setting` `audit.sensitive_fields`, regexes for tokens, private key blocks, URL credentials, Authorization values, JWTs) in `services/audit/redact.go` (R6)
- [X] T025 [P] [US2] Implement control-character and invalid-UTF-8 stripping and truncation (value 1024 runes, context 16 KiB) in `services/audit/sanitize.go` (R7)
- [X] T026 [US2] Apply redact then sanitize before insert in `services/audit/event.go`, and enforce the message limit from `data-model.md` `audit_event` rules
- [X] T027 [US2] Review every secret-bearing call site (Actions secrets, variables, webhooks, deploy keys, tokens, OAuth apps, SSH/GPG keys, LDAP/auth source settings) so only `changed: true` is recorded, never old or new values (FR-009), in the relevant `services/**` and `routers/**` callers
- [X] T028 [US2] Add the sensitive-field list store (built-ins in code, additions only, removals of added names allowed, edits audited) in `services/audit/redact.go` and `models/audit/` setting helpers using `system_setting` key `audit.sensitive_fields` (see `data-model.md` Settings) (FR-010)
- [X] T029 [P] [US2] Unit tests for redaction (names, case, nesting, arrays, value patterns, built-in removal ignored) and sanitization in `services/audit/redact_test.go`, `services/audit/sanitize_test.go`

**Checkpoint**: US1 and US2 work independently

---

## Phase 5: User Story 3 - Scoped querying and export (Priority: P1)

**Goal**: Site admins query everything, org admins only their org, others nothing; large exports stream.

**Independent Test**: Quickstart scenario 3 as site admin, org owner, non-admin and anonymous.

- [X] T030 [US3] Implement the authorized query service (authorization first, `scope` only narrows inside the authorized slice, `org_id` forced from the path org, bounded limit, redact and sanitize again on output per R6) and an export iterator over keyset pages in `services/audit/query.go`
- [X] T031 [US3] Record `audit.query` and `audit.export` events with filters only (FR-016) in `services/audit/query.go`
- [X] T032 [P] [US3] Implement the NDJSON encoder per `contracts/stream-formats.md` in `services/audit/sanitize.go`
- [X] T033 [US3] Implement `GET /api/v1/admin/audit/events` and `/export` (NDJSON, `X-Total-Count`, 422 on malformed filters) in `routers/api/v1/admin/audit.go`
- [X] T034 [US3] Implement `GET /api/v1/orgs/{org}/audit/events` and `/export` (403 for other scopes and `scope=instance`, same response for unauthorized scopes) in `routers/api/v1/org/audit.go`
- [X] T035 [US3] Register the admin and org audit routes only when `setting.Audit.Compliance` is true, with the `read:admin`/`read:organization` token scopes, and run `make generate-swagger`, in `routers/api/v1/api.go`
- [X] T036 [US3] Integration test `TestAuditComplianceQuery` for scope matrix, pagination without gaps or duplicates, export and loss of org admin rights in `tests/integration/audit_compliance_test.go`

**Checkpoint**: US1–US3 independently functional

---

## Phase 6: User Story 4 - Tamper-evident, durable log (Priority: P1)

**Goal**: Chained, validatable log; no edit/delete/insert path; user input cannot forge events.

**Independent Test**: Quickstart scenario 4: validate clean, tamper in DB, validate reports the first broken seq.

- [X] T037 [US4] Implement canonical length-prefixed hash computation over the fields listed in `data-model.md` `audit_event` (Hashed fields) and the chain insert inside the write transaction via `UPDATE audit_chain_state SET last_seq = last_seq + 1` (R3) in `models/audit/chain.go`
- [X] T038 [US4] Use the chained insert from `writeEvent` when `CHAIN` is on; on startup with `CHAIN = false` record `audit.chain.disable` (R15) in `services/audit/event.go`
- [X] T039 [US4] Implement on-demand validation walking events by seq, recomputing hashes, accepting gaps only through matching checkpoints (`audit_checkpoint.last_hash`, `audit_checkpoint.first_prev_hash`), reporting `hash_mismatch|prev_mismatch|gap` and the first broken seq, in `services/audit/chain.go` (R4)
- [X] T040 [US4] Implement `POST /api/v1/admin/audit/validate` (site admin only, recorded as `audit.validate`) in `routers/api/v1/admin/audit.go` and register it in `routers/api/v1/api.go`
- [X] T041 [P] [US4] Verify no route, form or service edits, deletes or inserts events from external input apart from retention purge (FR-018); add a brief note under R3 in `specs/001-audit-compliance-streaming/research.md` only if a gap is found and fixed
- [X] T042 [P] [US4] Unit tests for hash chain: clean, edit, delete, insert, reorder, purge checkpoint and enablement checkpoint in `models/audit/chain_test.go`, `services/audit/chain_test.go`
- [X] T043 [US4] Extend the integration suite with `TestAuditComplianceValidate` (tamper then validate) in `tests/integration/audit_compliance_test.go`

**Checkpoint**: US1–US4 independently functional

---

## Phase 7: User Story 5 - Stream events to a SIEM (Priority: P2)

**Goal**: Durable, ordered, at-least-once delivery to HTTPS and TLS syslog destinations with health and SSRF protection.

**Independent Test**: Quickstart scenario 5 with a local TLS receiver: deliver, interrupt, recover, reject bad URLs.

- [X] T044 [US5] Implement destination URL validation (https/tls only, egress policy via `NewAuditStreamPolicy` at save; see `data-model.md` `audit_destination.url`, `audit_destination.type`) and credential encryption with `modules/secret` (`audit_destination.credential_encrypted`, never serialized; empty value on update keeps the existing one) in `services/audit/stream/destination.go` (R12, R13)
- [X] T045 [P] [US5] Implement the HTTPS sender (NDJSON POST, `X-Gitea-Audit-First-Seq`/`Last-Seq`, bearer, custom header or mTLS auth per `audit_destination.auth_type`, no redirects, dial-time policy check) in `services/audit/stream/https.go`
- [X] T046 [P] [US5] Implement the RFC 5424 formatter (PRI, SD-PARAM escaping, octet-counting framing) and the TLS ≥ 1.2 sender with verified certificates and a policy-checked dial (resolve then dial the checked IP with `ServerName` if the policy dialer is not usable, R12) in `services/audit/stream/syslog.go`
- [X] T047 [US5] Implement the delivery worker under `graceful.GetManager()`: wake on new events and every 5 s, per enabled destination read up to `BATCH_SIZE` events after `audit_destination.cursor_seq` (org destinations filtered by `org_id`), redact and sanitize, send, advance the cursor, exponential backoff 1 s–5 min, update `audit_destination.status`, `last_error` (sanitized), `last_success_unix`, in `services/audit/stream/worker.go`; new destinations start at the current `last_seq` unless `from_start`
- [X] T048 [US5] Start the worker from audit init only when `COMPLIANCE` is true, and add the 1-minute health probe cron task, in `services/audit/stream/worker.go` and `services/cron/tasks_extended.go`
- [X] T049 [US5] Implement admin destination endpoints (`GET|POST /destinations`, `GET|PATCH|DELETE /destinations/{id}`, `POST /destinations/{id}/test`; `has_credential` only, changes audited with old and new value excluding credentials) in `routers/api/v1/admin/audit.go`
- [X] T050 [US5] Implement org endpoint `GET|PUT|DELETE /api/v1/orgs/{org}/audit/destination` (single destination, `write:organization` scope, same URL and TLS rules) in `routers/api/v1/org/audit.go`, register both in `routers/api/v1/api.go`, run `make generate-swagger`
- [X] T051 [P] [US5] Unit tests for the syslog formatter and framing, NDJSON batch headers, URL rejection (http, non-TLS, loopback, metadata, redirect), backoff and cursor advance using `httptest.NewTLSServer` in `services/audit/stream/stream_test.go`
- [X] T052 [US5] Extend the integration suite with `TestAuditComplianceStream` (ordered delivery, outage and recovery, org destination isolation, site and org both receive org events) in `tests/integration/audit_compliance_test.go`

**Checkpoint**: US1–US5 independently functional

---

## Phase 8: User Story 6 - Retention and legal hold (Priority: P2)

**Goal**: Admin-editable retention with a safe minimum; holds exempt events from purge; purges are checkpointed and audited.

**Independent Test**: Quickstart scenario 6 with backdated events, with and without holds.

- [X] T053 [US6] Implement the retention setting (`audit.retention_days` default 365, never below `MIN_RETENTION_DAYS`, `confirm` required when lowering; see `data-model.md` Settings) in `services/audit/retention.go`
- [X] T054 [US6] Implement the purge query excluding events matching any active hold (`audit_legal_hold.org_id`, `audit_legal_hold.user_id`, `audit_legal_hold.from_unix`/`to_unix` where `lifted_unix = 0`) in `models/audit/hold.go`
- [X] T055 [US6] Implement batched purge that writes one `audit_checkpoint` per contiguous purged range and an `audit.purge` event, in `services/audit/retention.go`; hook it into the existing `delete_old_audit_events` cron task under `COMPLIANCE` (flag off keeps `RETENTION_DAYS` behavior) in `services/cron/tasks_extended.go`
- [X] T056 [US6] Implement site-admin endpoints `GET|PUT /api/v1/admin/audit/retention`, `GET|POST /holds`, `POST /holds/{id}/lift`, `GET|PUT /sensitive-fields` with audited old and new values (no hold delete route) in `routers/api/v1/admin/audit.go`, register in `routers/api/v1/api.go`, run `make generate-swagger`
- [X] T057 [P] [US6] Unit tests for the purge query with holds (org, user, range, lifted, deleted user), minimum and confirm rules, and checkpoint writing in `services/audit/retention_test.go`, `models/audit/hold_test.go`
- [X] T058 [US6] Extend the integration suite with `TestAuditComplianceRetention` (retention then purge, hold, lift, validate after purge, non-admin refused) in `tests/integration/audit_compliance_test.go`

**Checkpoint**: US1–US6 independently functional

---

## Phase 9: User Story 7 - Manage audit settings in the UI (Priority: P3)

**Goal**: Admin → Audit and Org → Audit pages expose the same operations as the API; invisible when the flag is off.

**Independent Test**: Quickstart scenario 7 as site admin and org owner; flag off gives 404.

- [X] T059 [P] [US7] Add all new UI strings (tabs, forms, confirmations, health labels) to `options/locale/locale_en-US.json`
- [X] T060 [US7] Implement the admin audit page handlers (events, destinations, retention and holds with confirm checkbox, sensitive fields, integrity validation) calling the same services as the API, with CSRF forms, in `routers/web/admin/audit.go`
- [X] T061 [P] [US7] Create the admin templates (tabbed, destination health and last success, no credential shown) under `templates/admin/audit/` and add the navbar link, shown only under `COMPLIANCE`, in `templates/admin/navbar.tmpl`
- [X] T062 [US7] Implement the org audit page handlers (events, destination form) in `routers/web/org/setting/audit.go` and create `templates/org/settings/audit.tmpl` plus the org settings nav entry in the existing org settings navbar template
- [X] T063 [US7] Register `/-/admin/audit` and `/org/{org}/settings/audit` routes only when `COMPLIANCE` is true (existing `/-/admin/monitor/audit_logs` stays) in `routers/web/web.go`
- [X] T064 [US7] Add the e2e test for the admin audit page using semantic locators in `tests/e2e/admin-audit.test.ts`
- [X] T065 [US7] Extend the integration suite with a flag-off check that new web and API routes return 404 in `tests/integration/audit_compliance_test.go`

**Checkpoint**: All user stories independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T066 [P] Add concise user-facing documentation of the compliance options and behavior if an appropriate docs location exists; otherwise rely on `custom/conf/app.example.ini`
- [X] T067 Run `make fmt`, `make lint-go`, `make lint-templates`, `make lint-js`, `make lint-css` (as applicable), `make generate-swagger`; fix causes without disabling linters
- [X] T068 Run the targeted tests from `quickstart.md` (`go test -run 'Redact|Sanitize|Chain|Retention|Hold|Stream|Destination' ./services/audit/... ./models/audit/ ./modules/egress/`, `TestAuditCompliance`, e2e) and the existing audit tests with `COMPLIANCE = false` to confirm SC-010
- [X] T069 Walk through the quickstart manual scenarios 1–7 and fix discrepancies

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)**: no dependencies; T002–T004 parallel after T001 where they use its names
- **Foundational (2)**: depends on Setup; blocks all stories. T005 → T007; T013 → T014; model tasks T008–T012 parallel after T005
- **User stories (3–9)**: all depend on Phase 2
- **Polish (10)**: after desired stories

### User Story Dependencies

- **US1 (P1)**: after Phase 2; no story dependencies
- **US2 (P1)**: after Phase 2; shares `services/audit/event.go` with US1, so run after US1's edits to that file
- **US3 (P1)**: after Phase 2; needs US2's redaction for output redaction (T030 uses T024/T025)
- **US4 (P1)**: after Phase 2; edits `event.go` after US1/US2
- **US5 (P2)**: after Phase 2 and US2 (redaction) and US3's NDJSON encoder (T032)
- **US6 (P2)**: after US4 (checkpoints) and Phase 2; the sensitive-field endpoints use T028
- **US7 (P3)**: after the API stories (US3–US6) since pages call the same services

### Within Each Story

- Models before services, services before endpoints, endpoints before integration tests
- Tasks touching the same file (`services/audit/event.go`, `routers/api/v1/admin/audit.go`, `routers/api/v1/api.go`, `tests/integration/audit_compliance_test.go`) run sequentially

### Parallel Opportunities

- Setup: T002, T003, T004
- Foundational: T006, T008–T012, T015
- US1: T018, T019, T023; US2: T025, T029; US4: T041, T042; US5: T045, T046, T051; US6: T057; US7: T059, T061
- After Phase 2, US5/US6 service work (`services/audit/stream/*`, `services/audit/retention.go`) can proceed alongside US3/US4 by different developers

## Parallel Example: User Story 5

```text
Task: "HTTPS sender in services/audit/stream/https.go"
Task: "RFC 5424 formatter and TLS sender in services/audit/stream/syslog.go"
Task: "Stream unit tests in services/audit/stream/stream_test.go"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 Setup → Phase 2 Foundational
2. Phase 3 (US1); stop and validate quickstart scenario 1
3. Because US2 (redaction) gates safe exposure, ship US1 and US2 together before enabling any read interface

### Incremental Delivery

1. Setup + Foundational
2. US1 → US2 → US3 → US4 (all P1; the compliance core)
3. US5 and US6 (P2), then US7 (P3)
4. Each increment stays behind `COMPLIANCE = false`; validate flag-off behavior at every checkpoint

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks
- Commit per task or logical group using Conventional Commits and the `Assisted-by` trailer per `AGENTS.md`
- Do not add code for theoretical edge cases; comment briefly where one is ignored deliberately
