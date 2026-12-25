# Tasks: Audit Log & Compliance Streaming

**Input**: Design documents from `/specs/001-audit-compliance-streaming/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/audit-api.md, contracts/stream-formats.md, quickstart.md

**Tests**: Not explicitly requested as TDD, but plan.md and AGENTS.md require a small, fast test set. Tests below are the fewest that cover each story; extend existing test files where one exists.

**Organization**: Grouped by user story. All new behavior is gated by `[audit] COMPLIANCE` (default false); with it off, existing behavior must be unchanged (FR-030).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label (US1..US6); none for Setup, Foundational and Polish
- Field constraints live in `data-model.md`; tasks cite them as `data-model.md#Entity.field` instead of restating them

## Path Conventions

Single Go project (Gitea layered layout): `modules/`, `models/`, `services/`, `routers/`, `templates/`, `cmd/`, `modelmigration/v29/`, `tests/integration/`. Read `docs/guidelines-backend.md`, `docs/testing.md` and `docs/development.md` (migrations) before starting; run `make fmt` after `.go` edits, and add the current year to copyright headers of new `.go` files.

---

## Phase 1: Setup

**Purpose**: Configuration surface and flag plumbing

- [X] T001 Add `COMPLIANCE` (default false), `RETENTION_MIN_DAYS` (90), retention grace (7 days), compliance-mode default retention (365 days), event field size limit and stream tunables (batch size, max delay, `STREAM_ALLOWED_HOST_LIST`) to `modules/setting/audit.go`, keeping the existing 30-day default when COMPLIANCE is off
- [X] T002 [P] Document the new `[audit]` options in `custom/conf/app.example.ini`
- [X] T003 [P] Add a shared "compliance enabled" route middleware returning 404 when the flag is off in `routers/common/audit.go`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, models and the hardened write path that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Create migration `modelmigration/v29/v370.go` (register it where v369 is registered) adding the `audit_event` columns `seq`, `prev_hash`, `hash`, `actor_is_service_account`, `scope_org_id`, `truncated` per `data-model.md#audit_event.seq`, `data-model.md#audit_event.prev_hash`, `data-model.md#audit_event.hash`, `data-model.md#audit_event.scope_org_id`; the `user.is_service_account` column; and the new tables `audit_chain_head`, `audit_chain_checkpoint`, `audit_legal_hold`, `audit_retention_policy`, `audit_stream_destination`, `audit_sensitive_field`; DB-agnostic (SQLite, MySQL, PostgreSQL, MSSQL)
- [X] T005 [P] Add migration test `modelmigration/v29/v370_test.go` following `v369_test.go`
- [X] T006 [P] Extend the `Event` struct in `models/audit/audit_event.go` with the new `audit_event` columns and register all new models; add `IsServiceAccount` to `models/user`
- [X] T007 [P] Add models for `audit_chain_head` and `audit_chain_checkpoint` (`data-model.md#audit_chain_checkpoint.kind`) in `models/audit/chain.go`
- [X] T008 [P] Add models for `audit_legal_hold` (`data-model.md#audit_legal_hold.type`) in `models/audit/hold.go` and `audit_retention_policy` (`data-model.md#audit_retention_policy.days`) in `models/audit/retention.go`
- [X] T009 [P] Add models for `audit_stream_destination` (`data-model.md#audit_stream_destination.format`, `data-model.md#audit_stream_destination.org_id`, `data-model.md#audit_stream_destination.health`, `data-model.md#audit_stream_destination.credential_enc` tagged `json:"-"`) in `models/audit/destination.go` and `audit_sensitive_field` (`data-model.md#audit_sensitive_field.name`) in `models/audit/sensitive_field.go`
- [X] T010 [P] Implement the redactor in `modules/audit/redact/redact.go`: case-insensitive field names at any depth (maps, slices), old/new pairs of sensitive settings, credential value shapes (Bearer/Basic, JWT, PAT-like tokens, PEM keys, URLs with userinfo), built-in names `password`, `token`, `secret`, `private_key` as code constants plus admin-added names, per-field truncation marker `…[truncated]`
- [X] T011 [P] Unit test the redactor (names, nesting, value shapes, old/new pairs, truncation) in `modules/audit/redact/redact_test.go`
- [X] T012 Implement hash-chain allocation in `models/audit/chain.go`: lock the `audit_chain_head` row, allocate `seq`, compute `hash` over the canonical serialization of `seq`, `prev_hash` and stored fields (`data-model.md#audit_event.hash`), insert inside one transaction; rows are never updated
- [X] T013 Rework `writeEvent` in `services/audit/event.go` and add `RecordE` returning an error: redact → sequence → hash → insert; with COMPLIANCE on, insert errors propagate and use the caller's DB transaction where one exists; with it off, keep best-effort logging; create the genesis checkpoint when compliance is first enabled over existing events
- [X] T014 Derive actor, credential, impersonator and source IP only from the authenticated identity and `ctx.RemoteAddr()` (trusted-proxy aware), and mark service-account actors, in `services/audit/actor.go` and `routers/common/audit.go`
- [X] T015 Unit test the write path (redaction before hash, distinct concurrent `seq`, fail-closed error, flag-off behavior) in `services/audit/audit_test.go` and `models/audit/audit_event_test.go`

**Checkpoint**: Foundation ready; user stories can begin

---

## Phase 3: User Story 1 - Complete, trustworthy record of privileged actions (Priority: P1) 🎯 MVP

**Goal**: Every privileged action across authentication, repositories, organizations, packages, Actions and administration yields exactly one correct, redacted, attributable event, and fails closed when it cannot be stored.

**Independent Test**: With COMPLIANCE on, perform one privileged action per subsystem (including as a service account and as an impersonating admin) and confirm one event each with correct actor, action, target, time, IP, old/new values and no secrets.

- [X] T016 [US1] Audit existing `Record*` call sites under `services/` and `routers/` against FR-002 categories and list any privileged action without an event in a short comment-free checklist in the PR description; add missing `Record*` calls (e.g. in `services/audit/notifier.go` and the affected routers)
- [X] T017 [US1] Switch call sites that can fail (especially those inside a DB transaction) to `RecordE` so the action rolls back when the event cannot be stored, across `services/` and `routers/` call sites found in T016
- [X] T018 [P] [US1] Record old and new values for changed settings (e.g. `repo.visibility.change`) in `services/audit/message.go` and `services/audit/notifier.go`
- [X] T019 [P] [US1] Ensure token, runner and impersonation identity (real actor plus token/impersonated user) is set in `services/audit/actor.go`
- [X] T020 [P] [US1] Keep original actor id and name-at-time for renamed/deleted users, and store scope by org ID (`data-model.md#audit_event.scope_org_id`) so reused org names expose nothing, in `services/audit/refs.go`
- [X] T021 [US1] Integration test covering a visibility change, service-account action, impersonation, seeded secrets and spoofed forwarding headers in `tests/integration/admin_audit_test.go`

**Checkpoint**: US1 is functional and testable alone (MVP)

---

## Phase 4: User Story 2 - Scoped querying and export (Priority: P1)

**Goal**: Site admins query any scope; org admins only their own org; large exports stream as safe NDJSON.

**Independent Test**: As org A admin, query org A (ok), org B, instance, and a malformed scope (all refused); as site admin, query each slice with filters and export NDJSON.

- [X] T022 [US2] Add keyset search on `seq` with time, actor, action, target and `scope_org_id` filters in `models/audit/audit_event.go`
- [X] T023 [US2] Implement the single read path `QueryEvents(ctx, viewer, scope, filters, cursor)` in `services/audit/query.go`, authorizing the scope on every call and re-checking org admin permission per page/chunk; denial reveals nothing about matching events
- [X] T024 [US2] Rework NDJSON export in `services/audit/export.go` to use `QueryEvents` with keyset paging and `json.Marshal` per line (constant memory, one event per line)
- [X] T025 [US2] Point the shared view helper at `QueryEvents` in `routers/web/shared/audit/audit.go`, and update `routers/web/admin/audit.go` and `routers/web/org/setting/audit.go` (including export routes)
- [X] T026 [P] [US2] Add `GET /admin/audit/events` and `/admin/audit/events/export` in `routers/api/v1/admin/audit.go` with Swagger annotations (response `{events, next_cursor}`, `X-Total-Count`, limit ≤100)
- [X] T027 [P] [US2] Add `GET /orgs/{org}/audit/events` and `/export` in `routers/api/v1/org/audit.go`, forcing scope to `{org}` and returning 403 for a differing `scope`
- [X] T028 [US2] Register the endpoints behind the compliance middleware and correct token scopes in `routers/api/v1/api.go`; run `make generate-swagger`
- [X] T029 [US2] Unit test scope authorization and hostile NDJSON values (newlines, quotes, control characters) in `services/audit/scoped_test.go` and `services/audit/export_test.go`
- [X] T030 [US2] Integration test org-admin scope matrix, non-admin/anonymous denial and flag-off 404 for the new API routes in `tests/integration/admin_audit_test.go` (add `tests/integration/org_audit_api_test.go` if clearer)

**Checkpoint**: US1 and US2 work independently

---

## Phase 5: User Story 3 - Stream events to a SIEM (Priority: P2)

**Goal**: Site and org destinations receive events (NDJSON/HTTPS or RFC 5424/TLS syslog) at-least-once, with egress-policy enforcement and write-only credentials.

**Independent Test**: Point a site and an org destination at test receivers; each gets exactly its events in the right format, survives outage/restart, and rejects non-TLS and internal URLs.

- [X] T031 [P] [US3] Implement the audit egress policy (`STREAM_ALLOWED_HOST_LIST`, falling back to webhook allowed list) and save-time URL validation (https/TLS syslog only, loopback/private/link-local/metadata blocked per `data-model.md#audit_stream_destination.url`) in `services/audit/stream/policy.go` using `modules/egress`
- [X] T032 [P] [US3] Implement the NDJSON batch formatter per `contracts/stream-formats.md` in `services/audit/stream/ndjson.go`
- [X] T033 [P] [US3] Implement the RFC 5424 formatter with octet-counted framing and escaping of PARAM-VALUEs and header tokens in `services/audit/stream/syslog.go`
- [X] T034 [P] [US3] Unit test both formatters with hostile values and the policy validator in `services/audit/stream/stream_test.go`
- [X] T035 [US3] Implement destination service CRUD in `services/audit/destination.go`: encrypt the credential with `modules/secret` into `data-model.md#audit_stream_destination.credential_enc`, expose only `has_credential`, one destination per org (`data-model.md#audit_stream_destination.org_id`), record each change as an audit event with secrets redacted
- [X] T036 [US3] Implement the cursor-based delivery worker on `modules/queue` in `services/audit/stream/worker.go`: read events after `last_seq` in `seq` order, filter org destinations by `scope_org_id`, batch, deliver over the policy dialer (HTTP `CheckRedirect` re-validation; `tls.Dialer` for syslog), advance `last_seq`/`last_hash` with compare-and-set only after ack, exponential backoff capped at 5 min, backlog = chain head seq − `last_seq`; start it from service init
- [X] T037 [US3] Add the periodic health probe (updating `data-model.md#audit_stream_destination.health`, `last_error`, `last_success_unix`) and record an event on sustained failure, in `services/audit/stream/health.go` and `services/cron/tasks_extended.go`
- [X] T038 [P] [US3] Add admin destination API (list/create/get/patch/delete/test; 422 on non-TLS or policy-rejected URL) in `routers/api/v1/admin/audit.go`
- [X] T039 [P] [US3] Add org destination API (`GET/PUT/DELETE /orgs/{org}/audit/destination`) in `routers/api/v1/org/audit.go`
- [X] T040 [US3] Register destination routes in `routers/api/v1/api.go` and run `make generate-swagger`
- [X] T041 [US3] Integration test with local TLS receivers: site vs org delivery, rejected `http://` and loopback URLs, credential never returned, resume after receiver outage, in `tests/integration/audit_stream_test.go`

**Checkpoint**: Streaming works independently

---

## Phase 6: User Story 4 - Retention and legal hold (Priority: P2)

**Goal**: Hold- and floor-aware purge with graced retention changes; events leave the store only through the retention job.

**Independent Test**: With short retention and old events across scopes plus one hold, run the cleanup job: only unheld expired events are removed, and the purge is recorded.

- [X] T042 [P] [US4] Implement the retention service in `services/audit/retention.go`: reject `days` below `RETENTION_MIN_DAYS` (`data-model.md#audit_retention_policy.days`), store a shortened value as `pending_days` with `effective_unix` after the 7-day grace, record changes as events
- [X] T043 [P] [US4] Implement the hold service in `services/audit/hold.go`: place/lift holds of the types in `data-model.md#audit_legal_hold.type`, lifted state terminal, future-extending time ranges allowed, record each change as an event
- [X] T044 [US4] Implement hold-aware chunked purge in `models/audit/audit_event.go` (`DeleteOldEvents` replacement): exclude events matching any hold snapshotted at run start (org, user, time range) and events past the lowest cursor of an enabled destination
- [X] T045 [US4] Replace the `delete_old_audit_events` body in `services/cron/tasks_extended.go` and `services/audit/purge.go`: snapshot holds → purge → write a `purge` checkpoint (`data-model.md#audit_chain_checkpoint.kind`) → record a purge event with the count; keep legacy age-only behavior when COMPLIANCE is off
- [X] T046 [P] [US4] Add admin retention and hold APIs (`GET/PUT /admin/audit/retention`, `GET/POST /admin/audit/holds`, `POST /admin/audit/holds/{id}/lift`) in `routers/api/v1/admin/audit.go`
- [X] T047 [P] [US4] Add read-only org retention API `GET /orgs/{org}/audit/retention` in `routers/api/v1/org/audit.go`
- [X] T048 [US4] Register routes in `routers/api/v1/api.go` and run `make generate-swagger`; confirm no event edit/delete route exists anywhere (FR-006)
- [X] T049 [US4] Unit test purge selection (overlapping holds, hold lifted mid-run, future range, floor, grace) in `services/audit/purge_test.go`

**Checkpoint**: Retention and holds work independently

---

## Phase 7: User Story 5 - Tamper-evidence and integrity verification (Priority: P2)

**Goal**: On-demand verification detects edits, deletions, insertions, reordering and tail truncation, and stays valid across purges.

**Independent Test**: Verify a healthy log (valid); then modify, delete, insert and reorder rows in separate trials and confirm each reports the first broken position; verify after a purge.

- [X] T050 [US5] Implement `VerifyChain(ctx, from, to, expect)` in `services/audit/verify.go`: stream events in `seq` order from the nearest checkpoint, report seq gap, prev-hash mismatch, hash mismatch, and optional `expect_seq`/`expect_hash` tail check
- [X] T051 [P] [US5] Add `POST /admin/audit/verify` in `routers/api/v1/admin/audit.go` and register it in `routers/api/v1/api.go`; run `make generate-swagger`
- [X] T052 [P] [US5] Add `gitea admin audit verify [--from-seq] [--to-seq] [--expect-seq --expect-hash]` in `cmd/admin_audit.go` (exit 0 valid; non-zero with first broken seq on stdout) and register it in `cmd/admin.go`
- [X] T053 [US5] Unit test tamper cases (edit, delete, insert, reorder, truncation, post-purge) in `services/audit/verify_test.go`, and a CLI exit-code test in `cmd/admin_audit_test.go`

**Checkpoint**: Integrity verification works independently

---

## Phase 8: User Story 6 - Manage audit settings from the UI and API (Priority: P3)

**Goal**: Admin → Audit and Org → Audit pages and the service-account and sensitive-field APIs mirror the API.

**Independent Test**: Perform each management action as the right admin via UI and API; unauthorized roles are refused; each change is recorded; flag off hides everything.

- [X] T054 [P] [US6] Implement the sensitive-field service in `services/audit/sensitive_field.go`: add-only, built-ins non-removable (`data-model.md#audit_sensitive_field.name`), record changes as events, feed the redactor
- [X] T055 [P] [US6] Add service-account setter (admin-only, audited) in `services/audit/service_account.go`, updating `data-model.md#user.is_service_account`
- [X] T056 [US6] Add sensitive-field API (`GET/POST /admin/audit/sensitive-fields`, built-in delete ⇒ 422) and `PUT /admin/users/{username}/service-account` in `routers/api/v1/admin/audit.go` and `routers/api/v1/admin/user.go`; register in `routers/api/v1/api.go`; run `make generate-swagger`
- [X] T057 [US6] Add Admin → Audit settings page (destinations, retention, holds, sensitive fields, verify) handlers in `routers/web/admin/audit.go` with route `/-/admin/audit/settings` in `routers/web/web.go`, and template `templates/admin/audit/settings.tmpl`
- [X] T058 [US6] Add Org → Audit destination page handlers in `routers/web/org/setting/audit.go` (route `/{org}/settings/audit_destination`) with template `templates/org/settings/audit_destination.tmpl`, a read-only retention view, and a navbar entry in `templates/org/settings/navbar.tmpl`
- [X] T059 [US6] Add the service-account toggle to the admin user edit page in `routers/web/admin/users.go` and its template under `templates/admin/user/`
- [X] T060 [P] [US6] Add new strings to `options/locale/locale_en-US.json` only
- [X] T061 [US6] Integration test UI/API permissions, built-in removal refusal, audited changes and flag-off 404 for pages in `tests/integration/admin_audit_test.go`

**Checkpoint**: All stories functional

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T062 [P] Concise user-facing docs for the `[audit]` options are covered in `custom/conf/app.example.ini`; verify no stale text remains
- [X] T063 Run `make fmt`, `make lint-go`, `make lint-templates`, and `make generate-swagger`; fix causes rather than disabling linters
- [X] T064 Run `go test -run 'Audit|Redact|Chain|Stream' ./models/audit/ ./services/audit/... ./modules/audit/...` and the integration tests per `docs/testing.md`
- [X] T065 Walk through `specs/001-audit-compliance-streaming/quickstart.md` scenarios 1–6, including the flag-off check

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** (blocks all stories) → **US1, US2 (P1)** → **US3, US4, US5 (P2)** → **US6 (P3)** → **Polish**
- US1 and US2 both need only Phase 2; US2 may run in parallel with US1 (different files).
- US3 and US4 are independent; US4's purge honors destination cursors (T044) so it reads the destination model from T009 only.
- US5 needs checkpoints from Phase 2 (T007) and benefits from US4's purge checkpoints for the post-purge test.
- US6 depends on the services from US3 (destinations), US4 (retention, holds), US5 (verify) for its pages.

### Within Each Story

Models → services → endpoints/pages → tests. Tasks that edit the same file (`routers/api/v1/admin/audit.go`, `routers/api/v1/api.go`) must not run in parallel.

### Parallel Opportunities

- Phase 2: T005–T011 can run together once T004 is drafted.
- US2: T026 and T027; US3: T031–T034, then T038 and T039; US4: T042 and T043, T046 and T047; US5: T051 and T052; US6: T054, T055 and T060.

## Parallel Example: Foundational models

```text
Task: "Add chain head and checkpoint models in models/audit/chain.go"
Task: "Add hold and retention models in models/audit/hold.go and models/audit/retention.go"
Task: "Add destination and sensitive-field models in models/audit/destination.go and models/audit/sensitive_field.go"
Task: "Implement the redactor in modules/audit/redact/redact.go"
```

## Implementation Strategy

### MVP First (US1 only)

1. Phases 1–2 (flag, schema, redaction, chained fail-closed write path)
2. Phase 3 (complete, attributable events)
3. Validate US1 independently, then add US2 (P1) for query access

### Incremental Delivery

Add US3, US4 and US5 in any order (each independently testable), then US6 for the management UI. The flag stays off by default throughout.

## Notes

- [P] = different files, no dependencies on incomplete tasks
- Don't add comments narrating code; keep tests few and fast (integration < 2s)
- Commit after each task or logical group, using Conventional Commits
