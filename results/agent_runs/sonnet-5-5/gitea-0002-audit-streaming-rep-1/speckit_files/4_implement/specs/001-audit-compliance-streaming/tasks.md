# Tasks: Audit Log & Compliance Streaming

**Input**: Design documents from `/specs/001-audit-compliance-streaming/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/audit-api.md, contracts/stream-formats.md, quickstart.md

**Tests**: plan.md specifies unit tests for pure logic and extending `tests/integration/admin_audit_test.go`. Tests are kept few and fast (AGENTS.md); each is listed next to the story it covers.

**Organization**: Tasks are grouped by user story. Foundational work is shared by all stories.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1..US6 from spec.md
- Constraints are cited as `data-model.md` `Entity.field`; the canonical definition lives there.
- Before Go work read `docs/guidelines-backend.md`; for tests `docs/testing.md`; for config/migrations `docs/development.md`; for templates also `docs/guidelines-frontend.md`. New `.go` files carry the current year (2026) in the copyright header. Run `make fmt` after `.go` edits.

## Phase 1: Setup

- [X] T001 Add settings `COMPLIANCE` (default false), `CHAIN` (default false), `MAX_BUFFERED`, batch/timeout limits and `AuditComplianceEnabled()` (also requires `RECORD_OUTPUT=database`) in `modules/setting/audit.go`
- [X] T002 [P] Document the new `[audit]` keys and the "cannot defeat DB-level admin; use out-of-band chain head and external streaming" limitation in `custom/conf/app.example.ini`
- [X] T003 [P] Create package skeletons `modules/audit/redact/`, `services/audit/stream/` and a `COMPLIANCE` route/page guard helper (404 when off) in `routers/common/` or alongside existing API middleware

---

## Phase 2: Foundational (Blocking Prerequisites)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Write migration `modelmigration/v29/v370.go` (register in the v29 list) adding `audit_event` columns per `data-model.md` `audit_event.actor_type`, `audit_event.scope_org_id`, `audit_event.chain_seq`, `audit_event.chain_hash`; `user.is_service_account` per `data-model.md` `user.is_service_account`; and tables `audit_stream_destination`, `audit_stream_outbox`, `audit_legal_hold`, `audit_chain_checkpoint` with the indexes/uniques in `data-model.md`
- [X] T005 [P] Migration test for v370 in `modelmigration/v29/v370_test.go`
- [X] T006 [P] Extend `Event` with new fields and register new models in `models/audit/` (event.go plus new `destination.go`, `outbox.go`, `hold.go`, `checkpoint.go`); `models/user/user.go` gets `IsServiceAccount`
- [X] T007 [P] Implement pure redaction in `modules/audit/redact/redact.go`: case-insensitive key match at any depth over maps/slices, built-in minimum list unioned with extras, free-text/URL scrubbing (userinfo, `key=value`, `Bearer`, PEM, token prefixes), values become `***`, per research.md decision 2
- [X] T008 [P] Unit tests for redaction (named, nested, other casing, free text, URL) in `modules/audit/redact/redact_test.go`
- [X] T009 Add sensitive-field loader (built-in ∪ `system_setting` key `audit.sensitive_fields_extra` per `data-model.md` `system_setting keys`) in `services/audit/sensitive.go`
- [X] T010 Wire redaction into `buildEvent`/`writeEvent` in `services/audit/` (redact message/metadata before insert), derive `ActorType` and credential type from `ActorCredential`, and surface insert failures (error log, failure counter, system notice) per FR-022; no event or actor is ever excluded (FR-002)
- [X] T011 Add `audit.Changes(...)` old/new helper storing `metadata.changes[field]={old,new}` in `services/audit/changes.go`
- [X] T012 Add the read-path event DTO (`modules/structs/audit.go`) and converter in `services/convert/` that re-applies redaction on every read/export/stream path

**Checkpoint**: Foundation ready

---

## Phase 3: User Story 1 - Complete, confidential, attributable record (P1) 🎯 MVP

**Goal**: Every privileged action recorded with actor type, credential type, old/new changes, and no secrets.

**Independent Test**: Perform privileged actions as human, service account, token and runner; stored events have all fields and no secret value.

- [X] T013 [US1] Add service-account flag toggle to admin user edit (web `routers/web/admin/users.go` and API `routers/api/v1/admin/user.go`), recording `user.service_account.set`/`unset` with old/new (FR-003); add audit event types in `modules/audit/` or `models/audit/` action constants
- [X] T014 [US1] Mark `actor_type=service_account` when the actor has the flag, `token` for API-token requests, `runner` for runner requests, `system`/`cli` otherwise, in `services/audit/` actor resolution
- [X] T015 [US1] Record impersonator/on-behalf-of in `services/audit/` (both identities stored)
- [X] T016 [US1] Add old/new change context to repository visibility change in `services/repository/` and `routers/web/repo/setting/` using `audit.Changes`
- [X] T017 [US1] Sweep the privileged-action matrix (auth, repositories, organizations, packages, actions, admin) and add missing events or `Changes` context where absent, in the corresponding `services/*` callers (start from `docs`-listed categories in spec FR-001); keep a checklist of covered actions in the PR description
- [X] T018 [US1] Stop deleting/skipping events for service or bot accounts anywhere in `services/audit/` and `routers/web/admin/audit.go` (reader-side filter only)
- [X] T019 [P] [US1] Unit/integration tests: visibility old/new, secret redaction in stored row, service-account flagged event, token/runner credential type, in `services/audit/audit_test.go` and `tests/integration/admin_audit_test.go`

**Checkpoint**: US1 independently testable

---

## Phase 4: User Story 2 - Scoped query and export (P1)

**Goal**: Server-enforced scope; filters, pagination, NDJSON export.

**Independent Test**: Two orgs plus instance events; query as site admin, each org admin, regular user.

- [X] T020 [US2] Implement keyset and offset query with filters (`since`, `until`, `actor`, `action`, `target`, `scope`) in `models/audit/query.go` using `scope_org_id` index
- [X] T021 [US2] Implement `ResolveReadScope(doer, org)` in `services/audit/scope.go`: site admin any, org owner/admin forced to own org (scope param only narrows), others denied
- [X] T022 [US2] Implement `GET /admin/audit`, `/admin/audit/export` in `routers/api/v1/admin/audit.go` (pagination headers, NDJSON streamed per page via `json.Marshal`, flush per page)
- [X] T023 [US2] Implement `GET /orgs/{org}/audit`, `/export` in `routers/api/v1/org/audit.go`
- [X] T024 [US2] Register routes in `routers/api/v1/api.go` behind COMPLIANCE guard and token scopes `read:admin`/`read:organization`; add swagger structs in `routers/api/v1/swagger/` and run `make generate-swagger`
- [X] T025 [P] [US2] Integration tests (scope isolation incl. `scope=org:B` from A's admin, non-admin/anonymous denied, filters, pagination, NDJSON one-record-per-line with newline/JSON-like actor) in `tests/integration/admin_audit_test.go`

---

## Phase 5: User Story 3 - Stream events to a SIEM (P2)

**Goal**: Durable, ordered, at-least-once delivery over HTTPS NDJSON and RFC 5424 TLS syslog, SSRF-safe, org-scoped.

**Independent Test**: Local TLS receiver; delivery, batching, outage recovery, org filtering, rejected URLs.

- [X] T026 [P] [US3] Add `NewAuditStreamPolicy()` (dial-time IP check, redirects treated as failure, DNS-safe) in `modules/egress/policies.go` with tests in `modules/egress/policies_test.go`
- [X] T027 [P] [US3] RFC 5424 renderer with SD-PARAM escaping, printable-ASCII header fields, single-line JSON MSG and octet-counted framing in `services/audit/stream/syslog.go` and tests (control chars, `]`, `"`, `\`, newlines) in `services/audit/stream/syslog_test.go`
- [X] T028 [P] [US3] NDJSON renderer (batch id header, chain head header) in `services/audit/stream/ndjson.go`
- [X] T029 [US3] Destination model CRUD and validation in `models/audit/destination.go` honoring `data-model.md` `audit_stream_destination.owner_type`, `.owner_org_id`, `.format`, `.url`, `.credential_enc`, `.health_status`; credentials via `secret.EncryptSecret`, never returned or logged
- [X] T030 [US3] Destination service in `services/audit/stream/destination.go`: validate TLS scheme and egress policy on save, one per org (409), disable on org delete; all changes recorded in the same DB transaction (FR-016)
- [X] T031 [US3] Outbox enqueue in the event-insert transaction (org events to org and site destinations; site gets all) per `data-model.md` `audit_stream_outbox.seq`/`.destination_id` in `services/audit/stream/outbox.go`
- [X] T032 [US3] Delivery worker in `services/audit/stream/worker.go`: batching, ordered per destination, exponential backoff, at-least-once cursor `data-model.md` `audit_stream_destination.last_sent_seq`, cap `MAX_BUFFERED` with drop-oldest and `audit.stream.overflow` event (`data-model.md` `audit_stream_outbox`); register in `services/audit/` init gated by COMPLIANCE
- [X] T033 [US3] Health probe through the same policy, updating `data-model.md` `audit_stream_destination.health_status` (unknown→healthy⇄failing) with redacted `last_error`, plus cron task in `services/cron/tasks_extended.go`
- [X] T034 [US3] Site destination API (`GET/POST /admin/audit/destinations`, `PATCH/DELETE .../{id}`, `POST .../{id}/test`) in `routers/api/v1/admin/audit_destination.go`
- [X] T035 [US3] Org destination API (`GET/PUT/DELETE /orgs/{org}/audit/destination`) in `routers/api/v1/org/audit_destination.go`; register both, swagger structs, `make generate-swagger`
- [X] T036 [P] [US3] Integration test with local TLS receiver: delivery, outage/restart without loss, org destination receives only its org, `http://`/loopback/redirect URLs rejected, credential not echoed, in `tests/integration/audit_stream_test.go`

---

## Phase 6: User Story 4 - Retention and legal hold (P2)

**Goal**: Hold-aware retention purge; audited configuration.

**Independent Test**: Seed aged events, set retention, hold, run cleanup, lift, rerun.

- [X] T037 [P] [US4] Hold model/service in `models/audit/hold.go` and `services/audit/hold.go` honoring `data-model.md` `audit_legal_hold.scope_type`, `.from_unix`, `.to_unix`, `.lifted_unix`; lifted holds are not reactivatable; changes audited in the same transaction
- [X] T038 [US4] Retention setting service (`system_setting` `audit.retention_days`, default 365 when COMPLIANCE on, 0 = never) in `services/audit/retention.go`, audited with old/new
- [X] T039 [US4] Make the existing `delete_old_audit_events` cron task hold-aware (`NOT` matching active org id, actor id, or overlapping time range; batched by id) in `models/audit/` purge function and `services/cron/tasks_extended.go`; this is the only deletion path (FR-017)
- [X] T040 [US4] Sensitive-fields API plus retention/holds API (`GET/PUT /admin/audit/retention`, `GET/POST /admin/audit/holds`, `DELETE .../{id}`) in `routers/api/v1/admin/audit_settings.go`, site-admin only (org admins refused); register and update swagger
- [X] T041 [P] [US4] Unit/integration tests: purge respects holds (org/user/range/open-ended), lifted hold becomes eligible, config changes audited, org admin refused, in `models/audit/hold_test.go` and `tests/integration/audit_retention_test.go`

---

## Phase 7: User Story 5 - Tamper-evidence (P3)

**Goal**: Optional hash chain with checkpoints and verification.

**Independent Test**: Enable chain, record, tamper directly in DB, verify reports first broken position; purge stays valid.

- [X] T042 [P] [US5] Pure chain hashing (`SHA256(prev_hash || canonical(fields))`) and verification walker in `services/audit/chain/chain.go` with tests for edit, mid-deletion, insertion, purge checkpoint, expected-head mismatch in `services/audit/chain/chain_test.go`
- [X] T043 [US5] Serialized chain write under `globallock` in `services/audit/` writeEvent when `CHAIN` on; start checkpoint when enabling on an existing log per `data-model.md` `audit_chain_checkpoint.kind`
- [X] T044 [US5] Write a `purge` checkpoint (`data-model.md` `audit_chain_checkpoint.through_seq`, `.through_hash`) in the purge path from T039
- [X] T045 [US5] `POST /admin/audit/verify` (`{expected_head?}` → `{valid, first_broken_seq?, reason?, head}`) in `routers/api/v1/admin/audit_settings.go` and CLI `gitea admin audit verify [--expected-head]` in `cmd/admin_audit.go`
- [X] T046 [US5] Include chain head in stream batches (`X-Gitea-Audit-Chain-Head`, syslog SD) in `services/audit/stream/`
- [X] T047 [P] [US5] Test asserting no mutating per-event audit routes exist (route table) in `tests/integration/audit_immutability_test.go`

---

## Phase 8: User Story 6 - Manage audit settings (P3)

**Goal**: Admin → Audit and Org → Audit pages; flag-off inertness.

**Independent Test**: Each persona against each page; flag off returns 404.

- [X] T048 [P] [US6] Add UI strings to `options/locale/locale_en-US.json` only
- [X] T049 [US6] Admin → Audit pages (destinations, retention, holds, sensitive fields incl. read-only built-ins, verify, store-failure counter) in `routers/web/admin/audit_settings.go` and `templates/admin/audit/*.tmpl`, calling the same service layer; add nav entry, routes in `routers/web/web.go`
- [X] T050 [US6] Org → Audit page (org destination and org events only) in `routers/web/org/setting/audit.go` and `templates/org/settings/audit.tmpl`, with nav entry
- [X] T051 [US6] Ensure built-in sensitive minimum cannot be removed in service validation (`services/audit/sensitive.go`) and that later events use the edited list
- [X] T052 [P] [US6] Integration tests: flag off ⇒ new endpoints and pages 404 and existing pages unchanged; org admin sees only own org page; site-only settings refused, in `tests/integration/audit_settings_test.go`

---

## Phase 9: Polish & Cross-Cutting

- [X] T053 [P] Brief user docs for the feature are added to the existing docs location referenced by `custom/conf/app.example.ini` comments (concise, user-facing)
- [X] T054 Org deletion/rename and user deletion handling: events keyed by `scope_org_id`/actor id+name, org destination disabled on delete, in `services/org/` and `services/user/`
- [X] T055 Run `make fmt`, `make lint-go`, `make lint-templates`, `make generate-swagger` (confirm no diff), `make tidy` if `go.mod` changed
- [X] T056 Run quickstart.md scenarios and the targeted `go test -run 'Audit|Redact|Syslog|Chain|Hold'` suites

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 (blocks all) → stories.
- **US1** (P1) after Phase 2; no story dependencies.
- **US2** after Phase 2; benefits from US1 data but testable alone with seeded events.
- **US3** after Phase 2; T031 depends on T029/T030; T032 depends on T026–T031.
- **US4** after Phase 2; T039 is reused by US5 (T044).
- **US5** after Phase 2; T043 touches the same `writeEvent` as T010 (sequential); T046 depends on US3 renderers.
- **US6** after the services it fronts (US3, US4, US5 settings); API tasks T040/T045 share `audit_settings.go` (sequential).
- Polish last.

## Parallel Examples

- Phase 2: T005, T006, T007, T008 together after T004.
- US3: T026, T027, T028 together; T036 after worker is done.
- US4: T037 alongside T038.
- US5: T042 and T047 together.

## Implementation Strategy

- **MVP**: Phases 1–2 plus US1 (complete, redacted, attributable record); then US2 (scoped query/export), the other P1.
- Then US3 and US4 (P2), then US5 and US6 (P3), validating each at its checkpoint; the flag keeps unfinished work inert.

## Notes

- Tests are few and fast; extend existing files where possible.
- Never add a route or function that edits or deletes a single event.
