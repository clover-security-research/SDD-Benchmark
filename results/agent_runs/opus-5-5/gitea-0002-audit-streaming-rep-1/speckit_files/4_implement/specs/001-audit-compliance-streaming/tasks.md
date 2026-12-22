---

description: "Task list for Audit Log & Compliance Streaming"
---

# Tasks: Audit Log & Compliance Streaming

**Input**: Design documents from `specs/001-audit-compliance-streaming/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (api.md, stream-formats.md, config-cli-ui.md), quickstart.md

**Tests**: Included. The spec's Independent Tests and Success Criteria (SC-001…SC-005) are test-defined, plan.md and quickstart.md list the unit, integration, migration and e2e tests, and `AGENTS.md` requires tests for behavior changes. Per `AGENTS.md`/`docs/testing.md`: fewest and fastest tests, unit-first, extend existing tests where possible, sub-2 s per integration test, sub-4 s per e2e test. All compliance integration tests are named `TestAuditCompliance*` so `make test-integration#TestAuditCompliance` runs them.

**Organization**: Tasks are grouped by user story in spec priority order (US1–US3 P1, US4–US6 P2, US7 P3).

**Decisions made while generating tasks** (nobody was available to ask):

- Phase order follows spec priorities, not plan.md "Phasing" literally. The plan's step 6 (completeness sweep) is placed inside US1 because it delivers SC-001; a Polish task extends it to the `audit:*` actions added by later stories.
- The single migration (data-model.md) and all new model structs are Foundational, because one migration must add every column and table. Story phases add the queries and behavior.
- `owner_id`, `target_user_id` and `actor_is_service_account` capture is Foundational, because US1 (attribution), US2 (org scoping), US5 (org streaming) and US7 (holds) all read them.
- The target user is passed to `Record`/`RecordScoped` as a typed `audit.Target(user)` value in the variadic metadata list. `buildEvent` stores it in `target_user_id` and keeps it out of `metadata`. This avoids changing the signature of ~220 call sites.
- One shared JSON shape (`structs.AuditEvent`, contracts/api.md) is built in `services/audit/export.go` and used by the API, the export and the HTTPS/syslog stream, so the three surfaces cannot diverge (FR-016). It lives in `services/audit` to avoid an import cycle with `services/convert`.
- US5 depends on US4 (streaming reads sealed `chain_seq`). US5 and US6 must ship together: US5 already dials through `modules/egress`, US6 adds the save-time validation, redirect refusal and SSRF tests. US7 depends on US4 (anchors) and US5 (delivery guard).
- New `.go` files carry the `Copyright 2026 The Gitea Authors` header. Sizes are written as multiplications. Error prefixes name their own function.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story the task belongs to (US1…US7)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Guides and configuration documentation

- [X] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md`, `docs/development.md` and `docs/guidelines-refactoring.md` (all areas are touched: Go, templates, TS for e2e, migration, config, the key-rename refactor) and run `make help` to list targets
- [X] T002 [P] Document `[audit] COMPLIANCE` and `[audit] STREAM_MAX_BACKLOG`, and the note that `RETENTION_DAYS` is ignored in compliance mode, in `custom/conf/app.example.ini` per contracts/config-cli-ui.md "app.ini"

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Settings, migration, model structs, shared event shape and attribution columns needed by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Add `Audit.Compliance` and `Audit.StreamMaxBacklog` to `modules/setting/audit.go` per data-model.md "In-memory and config" (`[audit] COMPLIANCE`, `[audit] STREAM_MAX_BACKLOG`, `[audit] RETENTION_DAYS`): loading returns an error naming both `COMPLIANCE` and `RECORD_OUTPUT` when compliance is on without `database` output (the caller turns it into `log.Fatal`), and logs a warning when `RETENTION_DAYS` is set explicitly while compliance is on
- [X] T004 [P] Extend `modules/setting/audit_test.go` with cases for the defaults, `COMPLIANCE` without database output (error), and the `RETENTION_DAYS` warning path
- [X] T005 Add the columns `owner_id`, `target_user_id`, `actor_is_service_account`, `chain_seq`, `prev_hash`, `chain_hash` to the `Event` struct in `models/audit/audit_event.go` with XORM tags and indexes as defined in data-model.md `audit_event.owner_id`, `audit_event.target_user_id`, `audit_event.actor_is_service_account`, `audit_event.chain_seq`, `audit_event.prev_hash`, `audit_event.chain_hash`
- [X] T006 [P] Create `models/audit/chain.go` with the `ChainAnchor` struct (table `audit_chain_anchor`, registered via `db.RegisterModel`) per data-model.md `audit_chain_anchor.kind`, `audit_chain_anchor.from_seq`, `audit_chain_anchor.to_seq`, `audit_chain_anchor.hash`, `audit_chain_anchor.event_id`, `audit_chain_anchor.created_unix`, with `ChainAnchorKindGenesis`/`ChainAnchorKindPurge` constants
- [X] T007 [P] Create `models/audit/state.go` with the single-row `State` struct (table `audit_state`, `id = 1`) and `GetState(ctx)` that creates the row on first read, with all columns per data-model.md `audit_state.*` (`compliance_enabled`, `genesis_event_id`, `head_seq`, `head_hash`, `retention_days`, `pending_retention_days` (default -1), `pending_retention_effective_unix`, `pending_retention_requested_by`, `org_streaming_enabled` (default false), `extra_sensitive_fields`, `last_verify_unix`, `last_verify_result`, `last_verify_seq`, `health_probe_unix`); every update uses an explicit `WHERE id = 1`
- [X] T008 [P] Create `models/audit/hold.go` with the `LegalHold` struct (table `audit_legal_hold`) and `HoldSubjectType`/`HoldStatus` string types per data-model.md `audit_legal_hold.subject_type`, `audit_legal_hold.subject_id`, `audit_legal_hold.subject_name`, `audit_legal_hold.range_from_unix`, `audit_legal_hold.range_to_unix`, `audit_legal_hold.reason`, `audit_legal_hold.status`, `audit_legal_hold.lift_requested_by_id`, `audit_legal_hold.lift_effective_unix`, `audit_legal_hold.lifted_unix`
- [X] T009 [P] Create `models/audit/destination.go` with the `StreamDestination` struct (table `audit_stream_destination`) and `DestinationType`/`HealthStatus`/`ErrorCategory` string types per data-model.md `audit_stream_destination.owner_id`, `audit_stream_destination.name`, `audit_stream_destination.type`, `audit_stream_destination.endpoint`, `audit_stream_destination.auth_header`, `audit_stream_destination.auth_secret_encrypted`, `audit_stream_destination.enabled`, `audit_stream_destination.delivered_seq`, `audit_stream_destination.health_status`, `audit_stream_destination.failing_since_unix`, `audit_stream_destination.last_error_category`, `audit_stream_destination.last_success_unix`, `audit_stream_destination.last_attempt_unix`; declare the unique index on (`owner_id`, `name`) in the model
- [X] T010 Create `modelmigration/v29/v370.go` that adds the six `audit_event` columns and creates the four tables using frozen struct copies (T005–T009), then backfills `audit_event.owner_id` per research.md R5 (user/org scope → `scope_id`, repository scope → current `repository.owner_id`, deleted repo → 0, system → 0); register it as `newMigration(370, …)` in `modelmigration/migrations.go`
- [X] T011 [P] Add `modelmigration/v29/v370_test.go` following the `v369_test.go` pattern, covering the `owner_id` backfill for org, user, repository, deleted-repository and system rows
- [X] T012 Add the `audit:*` action constants from research.md R14 to `models/audit/action.go`, with `audit:destination:*` registered through the existing `ScopedActions` pattern (system scope for site, organization scope for org destinations)
- [X] T013 Extend `buildEvent` in `services/audit/event.go` to fill `owner_id` (R5), `actor_is_service_account` (actor `Type == user_model.UserTypeBot`, R1) and `target_user_id` from a new `audit.Target(*user_model.User)` metadata value (add the type next to `metaPairs`, and keep it out of `metadata`), per data-model.md `audit_event.owner_id`, `audit_event.target_user_id`, `audit_event.actor_is_service_account`
- [X] T014 [P] Create `modules/structs/audit.go` with `AuditEvent`, `AuditEventActor`, `AuditEventRef` per contracts/api.md "AuditEvent" (omit-when-absent `impersonator`, `target`, `seq`, `prev_hash`, `hash`), plus the settings, hold, destination, verification and option structs from contracts/api.md, with swagger comments
- [X] T015 Add `ToAPIEvent(ctx, *audit_model.Event) *structs.AuditEvent` in `services/audit/export.go` (actor type derived from the `actor_credential` prefix per data-model.md `audit_event` rules; target name resolved from `target_user_id`) and switch `WriteEventsAsJSON` to write that shape, keeping the existing fields so the change is additive (research.md R12)
- [X] T016 [P] Extend `services/audit/export_test.go` to assert the new fields (`id`, `owner_id`, `target`, `actor.type`, `actor.service_account`, and `seq`/`hash` omitted for unsealed events) and that existing keys are unchanged
- [X] T017 Run `make fmt`, `go test ./models/audit/... ./services/audit/... ./modules/setting/` and `make test-migration`, and fix failures

**Checkpoint**: Foundation ready, compliance-off behavior unchanged (FR-002) apart from additive columns and export fields

---

## Phase 3: User Story 1 - Complete, attributable record of every privileged action (Priority: P1) 🎯 MVP

**Goal**: Every privileged action produces exactly one correctly attributed event, privileged writes fail closed when the store is unwritable, and service accounts are flagged, never excluded

**Independent Test**: With compliance mode on, perform a representative privileged action per subsystem as a regular user, site admin, impersonating admin, `bot`-type account, access token and Actions runner, and confirm one event each with correct actor, credential, target, time, source address and context; make the store unwritable and confirm privileged writes return 503 (quickstart.md "Completeness and attribution", "Fail closed")

### Tests for User Story 1

- [X] T018 [P] [US1] Unit test the fail-closed health flag (failed insert in compliance mode → unhealthy; successful probe → healthy; compliance off → never flips) in `services/audit/health_test.go`
- [X] T019 [P] [US1] Integration test `TestAuditComplianceFailClosed` in `tests/integration/audit_compliance_failclosed_test.go`: force the store unhealthy, assert a signed-in POST returns 503 and the action did not happen, a GET still returns 200, and after recovery the POST succeeds
- [X] T020 [P] [US1] Integration test `TestAuditComplianceAttribution` in `tests/integration/audit_compliance_attribution_test.go` covering US1 acceptance scenarios 1–3, 5 and 7: team member add (actor, `target`, team and role in metadata), `bot` actor shows `actor.service_account: true`, impersonation records impersonator, forged `X-Forwarded-For` from an untrusted proxy is ignored, and `user:type:update` is recorded
- [X] T021 [US1] Integration test `TestAuditComplianceCoverage` in `tests/integration/audit_compliance_coverage_test.go` (research.md R13): table-driven over auth, repo, org, package, Actions and admin privileged operations via API, asserting exactly one event per operation with correct action, actor type (user, access-token, gitea-actions) and target

### Implementation for User Story 1

- [X] T022 [US1] Create `services/audit/health.go`: atomic health flag, `IsHealthy()`, `markUnhealthy(err)`, and a probe goroutine (every 10 s, started from `services/audit` init only in compliance mode) that writes `audit_state.health_probe_unix` via `models/audit/state.go` and restores health on success (research.md R2)
- [X] T023 [US1] Change `writeEvent` in `services/audit/event.go` to call `markUnhealthy` and log at error level on insert failure when compliance mode is on; compliance-off logging stays as today
- [X] T024 [US1] Add `AuditFailClosed` middleware to `routers/common/audit.go` that, in compliance mode while unhealthy, returns 503 for POST/PUT/PATCH/DELETE from signed-in users before the handler runs; mount it in `routers/web/web.go`, `routers/api/v1/api.go` and `routers/private/` route setup (no-op when compliance is off)
- [X] T025 [US1] Verify `getIPAddress` in `services/audit/event.go` and `routers/common/audit.go` only uses `httplib.RemoteHost(req)` after `ForwardedHeadersHandler` (no direct header reads); fix any path that reads forwarded headers itself (FR-005)
- [X] T026 [US1] Pass `audit.Target(user)` at call sites where the acted-upon user is not the scope: team member add/remove, collaborator add/remove/change, org member add/remove/owner change, user block, admin user edits, in `services/org/`, `services/repository/collaboration.go`, `models/organization/` callers and `services/user/` (grep `audit.Record` for member/collaborator actions)
- [X] T027 [US1] Add `setting`/`old`/`new` metadata to `system:config:update` and repository settings change events in `routers/web/admin/config.go` and `services/repository/` setting updaters (research.md R13, US1 scenario 4)
- [X] T028 [US1] Close the known coverage gaps from research.md R13 by adding actions to `models/audit/action.go` and `Record`/`RecordScoped` calls: org member add and owner change (`services/org/`), package create/publish and package settings (`services/packages/`), runner registration and workflow run cancel/approve/rerun (`services/actions/`, `routers/web/repo/actions/`), repository unit and settings changes beyond visibility (`services/repository/`), team access-mode details (`services/org/team.go`)
- [X] T029 [US1] Diff `routers/api/v1/api.go` and `routers/web/web.go` mutating routes against recorded actions, add any further missing privileged actions to `models/audit/action.go` and their call sites, and extend the T021 table so each is covered
- [X] T030 [US1] Add locale strings for the new action messages to `options/locale/locale_en-US.json` and message templates in `services/audit/message.go`
- [X] T031 [US1] Run `make fmt`, `make lint-go`, and the US1 unit and integration tests

**Checkpoint**: US1 delivers a complete, attributed, fail-closed record (MVP)

---

## Phase 4: User Story 2 - Scoped query and export (Priority: P1)

**Goal**: Site admins query/export all events; org owners query/export only their org's events including its repositories; the scope parameter only narrows; reads are recorded

**Independent Test**: Two orgs with separate owners; each owner queries with and without scope parameters and attempts the other org and instance scope; only own-org events (including repo events) are returned, everything else is rejected (quickstart.md "Scope")

### Tests for User Story 2

- [X] T032 [P] [US2] Unit test `EventSearchOptions.ToConds` for `OwnerID`, `TargetUserID`, `Since`/`Before`, `ServiceAccounts` include/exclude/only, and keyset `AfterID` in `models/audit/audit_event_test.go`
- [X] T033 [P] [US2] Integration test `TestAuditComplianceScope` in `tests/integration/audit_compliance_scope_test.go`: owner A gets org A and A-repo events; org B → 403; `repo=B/x` on org A → 422; `scope_type=system` on org A → 422; non-owner member → 403; owner A on `/admin/audit/events` → 403; site admin sees all; token without `read:organization`/`read:admin` → 403; each query records `audit:log:query`
- [X] T034 [P] [US2] Integration test `TestAuditComplianceExport` in `tests/integration/audit_compliance_export_test.go`: org and admin export return `application/x-ndjson`, one valid JSON object per line, ascending by id across more than one keyset page (set the page size via a test hook), and `audit:log:export` is recorded before the body

### Implementation for User Story 2

- [X] T035 [US2] Extend `EventSearchOptions` in `models/audit/audit_event.go` with `OwnerID`, `TargetUserID`, `Since`, `Before`, `Origin`, `ServiceAccounts` and `AfterID`, and add `IterateEvents(ctx, opts, pageSize, fn)` using keyset pagination `id > last ORDER BY id` (research.md R12)
- [X] T036 [US2] Extend `SearchOptionsFromRequest` in `routers/web/shared/audit/audit.go` to parse `since`, `before`, `target`, `repo`, `origin`, `service_accounts`; take the authorized scope (`OwnerID` or none) from the caller, reject `repo` not owned by the org and widening `scope_type` with an error the caller maps to 422 (research.md R5, R12)
- [X] T037 [US2] Add `RecordRead(ctx, action, scope, opts)` to `services/audit/event.go` that records `audit:log:query`/`audit:log:export` with scope and filters only in compliance mode (research.md R11)
- [X] T038 [US2] Switch the org view in `routers/web/org/setting/audit.go` to `OwnerID = org.ID` (includes the org's repositories), add filters and an export handler, and record queries; add the route in `routers/web/web.go` next to the existing org `/audit_logs`
- [X] T039 [US2] Switch the admin export in `routers/web/admin/audit.go` to `IterateEvents` (keyset pages of 1000) with `WriteEventsAsJSON`, record `audit:log:export` before the first byte, and record queries on the listing
- [X] T040 [US2] Add the new filter fields (time range, target, repo, service accounts) and the org Export button to `templates/admin/audit/list.tmpl` and `templates/org/settings/audit_logs.tmpl`, with strings in `options/locale/locale_en-US.json`
- [X] T041 [P] [US2] Create `routers/api/v1/admin/audit.go` with `ListAuditEvents` and `ExportAuditEvents` per contracts/api.md "Events" (`page`/`limit`, `X-Total-Count`, `sort`, NDJSON export via `IterateEvents`), with swagger annotations
- [X] T042 [P] [US2] Create `routers/api/v1/org/audit.go` with `ListOrgAuditEvents` and `ExportOrgAuditEvents`, scope fixed to `OwnerID = org.ID`, 422 for widening/foreign repo, with swagger annotations
- [X] T043 [US2] Register `/admin/audit/events[/export]` (`reqSiteAdmin`, `read:admin`) and `/orgs/{org}/audit/events[/export]` (`reqOrgOwnership`, `read:organization`) in `routers/api/v1/api.go`, only when `RECORD_OUTPUT = database`; add response definitions in `routers/api/v1/swagger/audit.go` and run `make generate-swagger`
- [X] T044 [US2] Run `make fmt`, `make lint-go`, `make lint-templates` and the US2 tests

**Checkpoint**: US1 and US2 work independently; scoped reads are recorded

---

## Phase 5: User Story 3 - Confidential by construction (Priority: P1)

**Goal**: No secret value reaches storage, export, UI or stream: per-action context only, key-based redaction with an append-only list, credential-format redaction, truncation before redaction

**Independent Test**: Drive every secret-bearing flow and put token-shaped values in free text, then search the database, exports and UI for each secret value: zero hits (quickstart.md "Confidentiality")

### Tests for User Story 3

- [X] T045 [P] [US3] Unit tests in `services/audit/redact_test.go`: nested and case-insensitive key matching, substring keys (`bind_password`), admin-added keys, `gto_`/`gta_` values, PEM private keys, JWTs, URL userinfo, 40-hex/40-alnum tokens, SHA-key exemption (`commit`, `sha`, `*_sha`, `*_commit`), and a secret straddling the truncation cut is still redacted
- [X] T046 [P] [US3] Integration test `TestAuditComplianceRedaction` in `tests/integration/audit_compliance_redaction_test.go`: create an Actions secret and variable, an access token, a webhook with secret, an LDAP source with bind password, a password change, SSH/GPG keys, a runner registration, and a token-shaped issue title; assert none of the seeded values appear in `audit_event` rows, the admin export or the API listing, and that `secret_name`/`token_name` are present
- [X] T047 [P] [US3] Integration test `TestAuditComplianceSensitiveFields` in `tests/integration/audit_compliance_sensitivefields_test.go`: `PUT /admin/audit/sensitive-fields/ssn` → 204 and idempotent, invalid name → 422, no `DELETE` route (405/404), the addition is recorded, and a new event with key `ssn` is redacted

### Implementation for User Story 3

- [X] T048 [US3] Create `services/audit/redact.go` (research.md R8): truncate string values to `4 * 1024` runes and metadata to `64 * 1024` bytes with marker `…[truncated]`, then redact by key against the baseline list plus data-model.md `audit_state.extra_sensitive_fields`, then redact credential formats (reuse `util.SanitizeCredentialURLs`), replacing values with `***`
- [X] T049 [US3] Call the redactor in `buildEvent` in `services/audit/event.go` before the message is rendered and before insert, for every event in every mode (data-model.md `audit_event` rule: metadata holds only redacted content), caching the extra-field list with invalidation on change
- [X] T050 [US3] Rename conflicting metadata keys at call sites and in `services/audit/message.go` templates: `secret` → `secret_name`, `token` → `token_name`, `credential` → `credential_name` (grep `"secret",`, `"token",`, `"credential",` in `services/`, `routers/`, `models/` callers of `audit.Record*`); follow `docs/guidelines-refactoring.md`
- [X] T051 [US3] Audit secret-bearing call sites (Actions secrets, webhooks, auth sources, access tokens, OAuth2 apps, runner tokens, keys, password changes) in `services/secrets/`, `services/webhook/`, `services/auth/source/`, `routers/web/admin/auths.go`, `services/actions/` and `routers/api/v1/user/app.go` so they pass only names and identifiers (FR-012)
- [X] T052 [US3] Add `AddExtraSensitiveField(ctx, name)` to `models/audit/state.go` enforcing data-model.md `audit_state.extra_sensitive_fields` (lowercase, dedupe, append-only) and a service wrapper in `services/audit/redact.go` that records `audit:sensitivefield:add`
- [X] T053 [US3] Add `PUT /admin/audit/sensitive-fields/{field}` in `routers/api/v1/admin/audit.go` and register it in `routers/api/v1/api.go` (`write:admin`, 404 unless compliance), no `DELETE`; run `make generate-swagger`
- [X] T054 [US3] Add the Admin → Audit "Sensitive fields" tab (built-in read-only, custom add-only) in `templates/admin/audit/sensitive_fields.tmpl` and handlers in `routers/web/admin/audit.go` with routes in `routers/web/web.go`, strings in `options/locale/locale_en-US.json`
- [X] T055 [US3] Run `make fmt`, `make lint-go`, `make lint-templates` and the US3 tests

**Checkpoint**: P1 stories complete; no secret reaches any surface

---

## Phase 6: User Story 4 - Tamper-evidence against a privileged insider (Priority: P2)

**Goal**: Every compliance event is sealed into a SHA-256 chain that cannot be disabled; a verifier detects edits, gaps and broken links; mode switches are recorded; no surface edits or deletes events

**Independent Test**: Alter, delete in the middle, and truncate events directly in the database, then run `gitea admin audit verify` and compare against streamed checkpoints (quickstart.md "Tamper-evidence")

### Tests for User Story 4

- [X] T056 [P] [US4] Unit tests in `services/audit/chain/verify_test.go`: canonical encoding is independent of metadata key order and whitespace; `ok`, `altered`, `gap`, `broken_link` reported at the first failing seq; anchors covering purged runs with held events in between verify as `ok`
- [X] T057 [P] [US4] Integration test `TestAuditComplianceChain` in `tests/integration/audit_compliance_chain_test.go`: events get sealed (`seq`, `prev_hash`, `hash` present in the API), direct `UPDATE` → `altered`, direct `DELETE` → `gap`, the genesis anchor and `audit:compliance:enable` exist, and no API route edits or deletes events

### Implementation for User Story 4

- [X] T058 [US4] Implement canonical encoding and hashing in `models/audit/chain.go` per research.md R3 (length-prefixed fields, metadata re-encoded with sorted keys, `SHA-256(canonical ‖ seq ‖ prev_hash)`), the genesis hash per data-model.md `audit_chain_anchor.hash`, and anchor insert/list queries
- [X] T059 [US4] Add sealing queries to `models/audit/audit_event.go`: list unsealed rows with `id > genesis_event_id` ordered by `id`, and `UPDATE … SET chain_seq, prev_hash, chain_hash WHERE id = ? AND chain_seq = 0` per data-model.md `audit_event.chain_seq`, `audit_event.prev_hash`, `audit_event.chain_hash`, plus head update of `audit_state.head_seq`/`audit_state.head_hash`
- [X] T060 [US4] Create `services/audit/chain/sealer.go`: a background sealer under `globallock` key `audit_chain_sealer`, woken by a channel signalled from `writeEvent` after commit and at least every second, sealing in one transaction per batch; started via `modules/graceful` only in compliance mode
- [X] T061 [US4] Create `services/audit/chain/verify.go`: stream sealed events in `seq` order in batches (constant memory), check hashes, links and anchors, return result and seq, store data-model.md `audit_state.last_verify_result`, `audit_state.last_verify_seq`, `audit_state.last_verify_unix`, and record `audit:chain:verify`
- [X] T062 [US4] Create `services/audit/compliance.go` (research.md R10): on startup compare config with data-model.md `audit_state.compliance_enabled`; on first enable write the genesis anchor, `audit_state.genesis_event_id`, `audit_state.retention_days = 365` and `audit:compliance:enable`; on disable record `audit:compliance:disable`, seal it, and hand off to stream drain mode (wired in US5, T076)
- [X] T063 [US4] Add the cron tasks `audit_verify_chain` (`@midnight`) and `audit_chain_checkpoint` (`@every 1h`, records `audit:chain:checkpoint` with `head_seq`/`head_hash` when the head moved) to `services/cron/tasks_extended.go`, registered only in compliance mode
- [X] T064 [P] [US4] Create `cmd/admin_audit.go` with `gitea admin audit verify [--from-seq N]` per contracts/config-cli-ui.md "CLI" (prints `ok head=<seq>` or `<result> at seq=<seq>`, exit 0/1/2, origin `cli`), registered in `cmd/admin.go`, with a test in `cmd/admin_audit_test.go`
- [X] T065 [US4] Add `GET`/`POST /admin/audit/verification` to `routers/api/v1/admin/audit.go` (202 start unless running) and register in `routers/api/v1/api.go`; run `make generate-swagger`
- [X] T066 [US4] Add the Admin → Audit "Integrity" tab (chain head, last result, "Run verification" running the cron task) in `templates/admin/audit/integrity.tmpl` and `routers/web/admin/audit.go`, strings in `options/locale/locale_en-US.json`
- [X] T067 [US4] Run `make fmt`, `make lint-go` and the US4 tests

**Checkpoint**: Stored events are chained and verifiable

---

## Phase 7: User Story 5 - Stream events to a SIEM (Priority: P2)

**Goal**: Site and (opt-in) org destinations receive events at least once, in order, over HTTPS NDJSON or TLS syslog, durably across restarts, with health reporting and a backlog limit

**Independent Test**: Configure HTTPS and TLS syslog test receivers, generate events, take receivers down, restart Gitea, bring receivers back; every seq arrives in order and health reflects the outage (quickstart.md "Streaming")

### Tests for User Story 5

- [X] T068 [P] [US5] Unit tests in `services/audit/stream/syslog_test.go` and `services/audit/stream/https_test.go`: hostile values (`\n`, `"`, `]`, `\`, NUL, U+2028) never end a record or forge SD params; octet-counting framing length is correct; batches respect 500 events / `1024 * 1024` bytes
- [X] T069 [P] [US5] Integration test `TestAuditComplianceStreaming` in `tests/integration/audit_compliance_streaming_test.go` with local `httptest.NewTLSServer` and a TLS syslog listener (trusted via the test's egress/root setup): delivery in seq order, receiver failure → `failing` with category and no body, recovery resumes from first undelivered seq, org destination receives only its org's events while the site destination still gets them, org destinations paused while org streaming is off, auth secret never returned

### Implementation for User Story 5

- [X] T070 [US5] Add destination CRUD and cursor queries to `models/audit/destination.go`: list by owner, get by owner+id, insert with `delivered_seq` = current head per data-model.md `audit_stream_destination.delivered_seq`, update health columns, advance cursor with explicit `WHERE id = ?`; add `ListSealedEventsAfter(seq, ownerID, limit)` to `models/audit/audit_event.go`
- [X] T071 [US5] Create `services/audit/stream/destination.go`: create/update/delete/enable/disable with name uniqueness per data-model.md `audit_stream_destination.name`, type per `audit_stream_destination.type`, `auth_header` default per `audit_stream_destination.auth_header`, secret encryption with `secret.EncryptSecret(setting.SecretKey, …)` per `audit_stream_destination.auth_secret_encrypted` (omit keeps, `""` clears), org destinations only while data-model.md `audit_state.org_streaming_enabled`; records `audit:destination:*` with name and id only
- [X] T072 [P] [US5] Create `services/audit/stream/https.go`: NDJSON batch POST of `ToAPIEvent` lines with `Content-Type: application/x-ndjson`, `User-Agent: Gitea-Audit/<version>`, optional auth header, client built from `egress.NewSecurityPolicy("audit-stream").NewHTTPTransport`, 2xx advances, response body read up to `64 * 1024` bytes and discarded (contracts/stream-formats.md "HTTPS")
- [X] T073 [P] [US5] Create `services/audit/stream/syslog.go`: RFC 5424 formatter (PRI 133, HOSTNAME from `AppURL`, MSGID = action, SD-ELEMENT `gitea-audit@32473`, SD-PARAM escaping, control characters as `\uXXXX`, MSG = compact JSON) and RFC 5425 octet-counting writer over `crypto/tls` with the egress `NewDialContext`, default port 6514 (contracts/stream-formats.md "Syslog")
- [X] T074 [US5] Create `services/audit/stream/manager.go`: one worker per enabled destination under `globallock` key `audit_stream_<id>`, 1 s flush, exponential back-off 1 s–5 min with jitter, health updates per data-model.md `audit_stream_destination.health_status`, `audit_stream_destination.failing_since_unix`, `audit_stream_destination.last_error_category` (closed category set), idle TLS-handshake probe every 5 min, backlog limit from `[audit] STREAM_MAX_BACKLOG` jumping the cursor and recording `audit:stream:drop`; workers start/stop on destination changes and org-streaming toggles; never runs in the request path
- [X] T075 [US5] Add the org-streaming toggle service (records `audit:orgstreaming:update`, pauses/resumes org workers) in `services/audit/stream/destination.go`, and include `org_streaming_enabled` in `PATCH /admin/audit/settings` handling (settings endpoint skeleton in `routers/api/v1/admin/audit.go`, completed in US7)
- [X] T076 [US5] Implement drain mode for `audit:compliance:disable` in `services/audit/stream/manager.go` (deliver until every enabled site destination passes that seq, then stop) and wire it from `services/audit/compliance.go`
- [X] T077 [US5] Add `/admin/audit/destinations` and `/orgs/{org}/audit/destinations` CRUD to `routers/api/v1/admin/audit.go` and `routers/api/v1/org/audit.go` per contracts/api.md "Stream destinations" (org writes → 403 while org streaming is off; `has_auth_secret`, health with computed backlog) and register them in `routers/api/v1/api.go` (`write:admin`/`write:organization`); delete org destinations on org deletion in `services/org/org.go` with a recorded event; run `make generate-swagger`
- [X] T078 [US5] Add the Admin "Streaming" tab (`templates/admin/audit/streaming.tmpl`, org-streaming toggle, health columns) and the Org "Streaming" page (`templates/org/settings/audit_streaming.tmpl`, disabled controls with notice when org streaming is off) with handlers in `routers/web/admin/audit.go` and `routers/web/org/setting/audit.go`, routes in `routers/web/web.go`, strings in `options/locale/locale_en-US.json`; secrets rendered as write-only inputs
- [X] T079 [US5] Run `make fmt`, `make lint-go`, `make lint-templates` and the US5 tests

**Checkpoint**: Events stream to SIEMs; ship together with US6

---

## Phase 8: User Story 6 - Safe outbound connections (Priority: P2)

**Goal**: Destinations and probes cannot reach internal services: egress policy at save and connect time, no redirects, HTTPS/TLS only with verification

**Independent Test**: As an org owner, try loopback, link-local, private, non-allowed, redirecting and rebinding destinations plus `http://` and `syslog://`; each is rejected at save or blocked at connect, with a generic message (quickstart.md "Outbound safety")

### Tests for User Story 6

- [X] T080 [P] [US6] Unit tests in `services/audit/stream/destination_test.go`: scheme validation, userinfo rejection, policy rejection message contains no resolved address
- [X] T081 [P] [US6] Integration test `TestAuditComplianceEgress` in `tests/integration/audit_compliance_egress_test.go`: org owner saves to `https://169.254.169.254/`, `https://10.0.0.1/`, loopback (not allowed), `http://…`, `syslog://…` → 422 generic; a TLS receiver answering 302 → `failing`/`redirect`; disallowed address at connect time → `failing`/`policy`

### Implementation for User Story 6

- [X] T082 [US6] Add save-time validation in `services/audit/stream/destination.go` per data-model.md `audit_stream_destination.endpoint` (scheme `https` or `syslog+tls` only, no userinfo) and `egress.NewSecurityPolicy("audit-stream").CheckHostIPs`, returning a generic validation error mapped to 422 by the API and a flash error in the UI
- [X] T083 [US6] Set `CheckRedirect` to return `http.ErrUseLastResponse` in `services/audit/stream/https.go` and classify 3xx as `redirect`; classify egress policy dial errors as `policy` in `services/audit/stream/manager.go` without storing the address
- [X] T084 [US6] Ensure TLS verification is always on for HTTPS and syslog (no skip-verify option in structs, forms or transport config) in `services/audit/stream/https.go`, `services/audit/stream/syslog.go` and `modules/structs/audit.go`
- [X] T085 [US6] Run `make fmt`, `make lint-go` and the US5 + US6 tests

**Checkpoint**: Streaming is safe to enable for org owners

---

## Phase 9: User Story 7 - Retention and legal hold (Priority: P3)

**Goal**: Database-managed retention (365 default, 90 floor, 0 = forever), legal holds by stable ID, 7-day delay on weakening, purge that respects holds and delivery and leaves verifiable anchors

**Independent Test**: Set retention, place org/user/time-range holds, backdate events, run cleanup; only unheld, delivered old events are purged, each change and purge is recorded, verification still passes, and retention below 90 is rejected (quickstart.md "Retention and holds")

### Tests for User Story 7

- [X] T086 [P] [US7] Unit tests in `services/audit/retention_test.go`: shortening vs. lengthening vs. 0 classification, pending apply after 7 days, cancel, hold matching (org via `owner_id`; user as actor, impersonator, target or user scope; time range; overlapping holds; `pending_lift` still protects)
- [X] T087 [P] [US7] Integration test `TestAuditComplianceRetention` in `tests/integration/audit_compliance_retention_test.go`: `retention_days: 30` → 422; `120` → 200 with `pending_retention`; holds on org, user and range; backdated events; run cleanup; only unheld delivered events purged; `audit:retention:purge` has count, range and anchors; verifier still `ok`; undelivered events to a site destination are kept

### Implementation for User Story 7

- [X] T088 [US7] Add hold queries to `models/audit/hold.go`: create, list by status with pagination, lift request, cancel lift, apply due lifts, and the matching condition builder for purge per research.md R9, enforcing data-model.md `audit_legal_hold.reason`, `audit_legal_hold.range_from_unix`/`audit_legal_hold.range_to_unix` and the `audit_legal_hold.status` transitions
- [X] T089 [US7] Add retention update and pending-change methods to `models/audit/state.go` enforcing data-model.md `audit_state.retention_days`, `audit_state.pending_retention_days`, `audit_state.pending_retention_effective_unix`, `audit_state.pending_retention_requested_by`
- [X] T090 [US7] Add `PurgeEvents(ctx, olderThan, maxSeq, holdCond)` to `models/audit/audit_event.go` that deletes matching sealed events with `0 < chain_seq ≤ maxSeq` and pre-compliance events by age, and returns contiguous purged seq runs and the time range
- [X] T091 [US7] Create `services/audit/retention.go`: retention changes (`audit:retention:update`, `audit:retention:shorten:request|apply|cancel`), holds (`audit:hold:place`, `audit:hold:lift:request|apply`, subject resolved to a stable ID), `ApplyPendingChanges`, and `Purge` computing `maxSeq = min(delivered_seq of enabled site destinations)` (or head if none), writing one purge anchor per run via `models/audit/chain.go` and recording `audit:retention:purge`, all under a global lock
- [X] T092 [US7] Make `delete_old_audit_events` in `services/cron/tasks_extended.go` call `retention.Purge` in compliance mode (unchanged otherwise), and add `audit_apply_pending_changes` (`@every 1h`, compliance only)
- [X] T093 [US7] Complete `GET`/`PATCH /admin/audit/settings` and add `/admin/audit/holds` list/create, `/{id}/lift`, `/{id}/cancel-lift` in `routers/api/v1/admin/audit.go` per contracts/api.md "Settings" and "Legal holds"; register in `routers/api/v1/api.go`; run `make generate-swagger`
- [X] T094 [US7] Add the Admin "Retention & holds" tab (retention form, pending-change banner with Cancel, hold list, place hold, request/cancel lift) in `templates/admin/audit/retention.tmpl` and `routers/web/admin/audit.go`, routes in `routers/web/web.go`, strings in `options/locale/locale_en-US.json`
- [X] T095 [US7] Run `make fmt`, `make lint-go`, `make lint-templates` and the US7 tests

**Checkpoint**: All user stories independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Cross-story coverage, e2e, docs and validation

- [X] T096 Extend `TestAuditComplianceCoverage` in `tests/integration/audit_compliance_coverage_test.go` with every `audit:*` configuration action from research.md R14 (FR-010)
- [X] T097 [P] Add `tests/e2e/audit.test.ts`: admin opens Audit tabs and filters events; org owner exports events and sees streaming disabled notice; semantic locators, sub-4 s
- [X] T098 [P] Add a test asserting compliance-off behavior is unchanged (no sealing, no read events, legacy retention, no 503 gate) by extending `tests/integration/admin_audit_test.go`
- [X] T099 [P] Review templates `templates/admin/audit/*.tmpl` and `templates/org/settings/audit_*.tmpl` for escaping of hostile event values and absence of secrets; run `make lint-templates`, `make lint-js`
- [X] T100 Run `make fmt`, `make lint-go`, `make generate-swagger` (no diff), `make test-migration`, `make test-integration#TestAuditCompliance` and the e2e test, then walk through `specs/001-audit-compliance-streaming/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; blocks all stories
- **US1, US2, US3 (P1)**: after Foundational; independent of each other (US2 and US3 both edit `routers/api/v1/admin/audit.go`; US1 and US3 both edit `services/audit/event.go`, so sequence those tasks)
- **US4 (P2)**: after Foundational; independent of P1 stories
- **US5 (P2)**: after US4 (reads sealed `chain_seq`); US3 recommended first so streamed data is redacted
- **US6 (P2)**: after US5 (hardens its files); ship US5 and US6 together
- **US7 (P3)**: after US4 (anchors) and US5 (delivery guard)
- **Polish**: after the desired stories

### Within Each User Story

- Tests first, then models → services → routers/API → templates → lint/test task
- `make generate-swagger` after each API change

### Parallel Opportunities

- Foundational: T004, T006, T007, T008, T009, T011, T014, T016 in parallel
- After Foundational: US1, US2, US3 and US4 by different developers
- Within stories: all test tasks marked [P]; T041/T042 (US2 API files); T072/T073 (HTTPS and syslog); T064 (CLI)

---

## Parallel Example: User Story 5

```bash
Task: "Unit tests for syslog/NDJSON escaping in services/audit/stream/syslog_test.go and https_test.go"
Task: "Integration test TestAuditComplianceStreaming in tests/integration/audit_compliance_streaming_test.go"
Task: "Create services/audit/stream/https.go"
Task: "Create services/audit/stream/syslog.go"
```

## Parallel Example: User Story 2

```bash
Task: "Create routers/api/v1/admin/audit.go list/export"
Task: "Create routers/api/v1/org/audit.go list/export"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 + Phase 2
2. Phase 3 (US1): complete, attributed, fail-closed record
3. Validate with T019–T021 and quickstart.md "Completeness and attribution" / "Fail closed"

### Incremental Delivery

1. Foundation → US1 (MVP) → US2 (scoped query/export) → US3 (redaction): P1 complete, a usable compliance trail
2. US4 (chain) → US5 + US6 together (streaming, safe outbound)
3. US7 (retention and holds)
4. Polish: coverage of configuration actions, e2e, quickstart walkthrough

### Parallel Team Strategy

After Foundational: developer A on US1, B on US2, C on US3, D on US4; then D continues to US5/US6 and US7.

---

## Notes

- [P] = different files, no dependencies on incomplete tasks
- Compliance-off behavior must remain unchanged (FR-002); guard every new behavior on `setting.Audit.Compliance`
- No task adds any surface that edits or deletes individual events (FR-026)
- Commit after each task or logical group using Conventional Commits with the `Assisted-by` trailer

## Implementation Notes

Decisions made during `/speckit-implement` (nobody was available to ask):

- The repository's JSON handler is `encoding/json/v2`: canonical metadata uses `json.MarshalDeterministic` (v2 does not sort map keys), and API structs use `omitzero` for numbers. U+2028/U+2029 are escaped explicitly in export and stream lines.
- Redaction exempts keys ending in `_name`, `_id` or `_scope`, so the renamed `secret_name`/`token_name`/`credential_name` keep the object name while substring matching (`bind_password`) still applies. A unit test asserts no message placeholder is a sensitive key.
- Truncation backs off to the start of a word cut in half, so no fragment of a token survives the cut.
- Compliance startup, sealer and stream workers are started from `routers/init.go` (`audit.InitCompliance`, `chain.Init`, `stream.Init`) instead of from `services/audit/compliance.go`, which avoids an import cycle; drain mode after `audit:compliance:disable` is in memory only (a restart during the drain ends it).
- The fail-closed gate on internal routes covers the pre-receive hook only (pushes); other internal routes are not user actions.
- Package API routes now publish the signed-in user and origin to the audit context, so package events are attributed.
- Added `audit:hold:lift:cancel`, `organization:member:add`, `organization:owner:add|remove`, `user:block|unblock`, `*:runner:register`, `*:package:publish|link|unlink`, `actions:run:cancel|approve|rerun`, `repository:settings:update` and `repository:units:update` while closing coverage gaps (T028/T029).
- The Actions-token actor type (`gitea-actions`) is not driven in `TestAuditComplianceCoverage`, it needs a running task; the derivation is unit-tested.
- T097/T100: the e2e test was written and the e2e instance enables compliance mode, but neither the e2e test nor `make lint-js` could run here (no `node_modules`, pnpm download fails). All Go lint, template lint, swagger, migration, unit and `TestAuditCompliance*` integration tests pass.
