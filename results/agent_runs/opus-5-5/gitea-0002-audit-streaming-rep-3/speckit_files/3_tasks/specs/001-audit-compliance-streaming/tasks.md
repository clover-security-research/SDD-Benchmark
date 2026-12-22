---

description: "Task list for Audit Log & Compliance Streaming"
---

# Tasks: Audit Log & Compliance Streaming

**Input**: Design documents from `specs/001-audit-compliance-streaming/`

**Prerequisites**: plan.md, spec.md, research.md (R1–R18), data-model.md, contracts/ (rest-api.md, stream-formats.md, config-cli-ui.md), quickstart.md

**Tests**: Included. The plan (Testing, R18) and quickstart.md name specific unit, integration, migration and e2e tests, and the spec's Independent Tests and SC-001–SC-004 and SC-007 depend on them. Following AGENTS.md, write the fewest and fastest tests and extend existing ones where possible. Long-duration criteria (SC-005, SC-006, SC-008, SC-009) use shortened parameters or benchmarks.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

**Citations**: Field constraints are canonical in `data-model.md` and are cited as `data-model.md` `table.field`. Tasks do not restate them.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: The user story the task belongs to (US1–US6)
- Paths are relative to the repository root (Gitea monolith: `cmd → routers → services → models → modules`)

## Decisions taken while generating tasks (no stakeholder available)

- **The chainer is foundational, not US3.** `seq` is part of the event model (FR-010). US2 keyset export, US4 delivery cursors and US5 purge all depend on it. Checkpoints, verification and the edit and delete absence checks stay in US3.
- **One migration for every table** (plan: "One migration"). The model files for later stories (destination, hold) are written inside those stories. `audit_setting` and `audit_service_account` models are foundational or US1 because recording reads them.
- **All new audit actions are registered once** in the Foundational phase, so every story can record its own events without editing `models/audit/action.go` again.
- **Audit service start-up**: `services/audit` has no `Init` today (only a notifier `init()`). A new `audit.Init(ctx)` is added in `services/audit/chain.go` and registered with `mustInitCtx` in `routers/init.go`. Later stories add the stream workers and the config snapshot to it.
- **`scope_former_owner_id` on transfer** is written in US2, the story that needs it, even though it changes recording.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Read the guides that apply and document the configuration surface.

- [ ] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md`, `docs/development.md` and `AGENTS.md`. All later tasks touch Go, templates, tests, config and a migration. Run `make help` to list the targets used below (no file changes).
- [ ] T002 [P] Add the `[audit]` keys `COMPLIANCE`, `CHECKPOINT_INTERVAL`, `STREAM_BATCH_SIZE`, `STREAM_BACKLOG_CAP`, `HEALTH_PROBE_INTERVAL`, the compliance-mode note on `RETENTION_DAYS`, and the `[cron.audit_chain_checkpoint]` section to `custom/conf/app.example.ini`. Copy the text from contracts/config-cli-ui.md.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Settings, schema, model columns, the action catalog and gap-free sequencing that every story needs.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T003 Parse `COMPLIANCE`, `CHECKPOINT_INTERVAL` (default 1h), `STREAM_BATCH_SIZE` (500), `STREAM_BACKLOG_CAP` (1,000,000) and `HEALTH_PROBE_INTERVAL` (5m) in `modules/setting/audit.go`. Expose `AuditComplianceEnabled()`. Fail startup with `log.Fatal` when `COMPLIANCE = true` and `RECORD_OUTPUT = disabled` (FR-002, R14).
- [ ] T004 [P] Extend (or create) `modules/setting/audit_test.go` with defaults and the compliance-without-database configuration error.
- [ ] T005 Write migration `modelmigration/v29/v370.go` ("Add audit compliance tables and columns") with local structs and `SyncWithOptions(IgnoreDrop…)`, and register `newMigration(370, …)` in `modelmigration/migrations.go`. New `audit_event` columns and indexes: `data-model.md` `audit_event.seq`, `audit_event.prev_hash`, `audit_event.hash`, `audit_event.actor_type`, `audit_event.actor_is_service_account`, `audit_event.scope_owner_id`, `audit_event.scope_former_owner_id`, `audit_event.target_type`, `audit_event.target_id`, `audit_event.target_name`, and the §1 "Indexes added" list. New tables with every column of `data-model.md` §2 `audit_chain_state`, §4 `audit_destination`, §5 `audit_setting`, §6 `audit_hold` and §7 `audit_service_account`. Existing rows keep `audit_event.scope_owner_id = 0` with no backfill (R10).
- [ ] T006 [P] Add `modelmigration/v29/v370_test.go` (fixture under the existing v29 test fixture convention) asserting that the new columns, indexes and tables exist and that existing `audit_event` rows survive with `seq = 0` and `scope_owner_id = 0`.
- [ ] T007 Add the new columns and xorm index tags to the `Event` struct in `models/audit/audit_event.go`: `data-model.md` `audit_event.seq`, `audit_event.prev_hash`, `audit_event.hash`, `audit_event.actor_type`, `audit_event.actor_is_service_account`, `audit_event.scope_owner_id`, `audit_event.scope_former_owner_id`, `audit_event.target_type`, `audit_event.target_id`, `audit_event.target_name`. Every index must be declared on the struct, because `SyncAllTables` drops undeclared ones. Add an `ActorType` string type with the allowed values of `audit_event.actor_type`.
- [ ] T008 Add `CanonicalContent(e *Event) []byte` to `models/audit/audit_event.go`, following data-model.md §1 "Canonical hashed content": a fixed struct of every column except `audit_event.seq`, `audit_event.prev_hash` and `audit_event.hash`, marshalled with `modules/json`, then `\x00<seq>\x00<prev_hash>` appended.
- [ ] T009 Add a `Privileged bool` attribute to `define` in `models/audit/action.go` (for example a `definePrivileged` variant or an option), mark the existing catalog actions that change security-relevant state, and register every new action in data-model.md §9 (`system:audit:config`, `:checkpoint`, `:purge`, `:verify`, `:streamgap`, `:retention`, `:hold:place`, `:hold:lift`, `:sensitivefields`, `:serviceaccount`, `:orgdestinations`, `:destination:add|update|remove`, `:read`, `:export`, and `organization:audit:destination:add|update|remove`, `organization:audit:read|export`) with messages. Make `AllActions()` return action, family and privileged (FR-012).
- [ ] T010 [P] Create `models/audit/setting.go` with the `audit_setting` singleton: `GetSetting(ctx)` creates row id=1 on first use, seeding `data-model.md` `audit_setting.retention_days` from `setting.Audit.RetentionDays` (R14 seed rule) and `audit_setting.org_destinations_enabled`. Add `UpdateSetting(ctx, cols…)`. Columns: `data-model.md` `audit_setting.id`, `audit_setting.retention_days`, `audit_setting.previous_retention_days`, `audit_setting.retention_grace_until_unix`, `audit_setting.sensitive_fields`, `audit_setting.org_destinations_enabled`, `audit_setting.config_snapshot`, `audit_setting.updated_unix`.
- [ ] T011 [P] Create `models/audit/chain.go` with the `audit_chain_state` row (`data-model.md` `audit_chain_state.id`, `audit_chain_state.last_seq`, `audit_chain_state.last_hash`, `audit_chain_state.updated_unix`). Add `GetChainHead(ctx)`, `FindUnchained(ctx, limit)` (`seq = 0` ordered by `id`) and `AssignChain(ctx, events, oldSeq, newSeq, newHash)`. In one `db.WithTx`, `AssignChain` writes `seq`/`prev_hash`/`hash` only where `seq = 0` and advances the head with `UPDATE … WHERE id=1 AND last_seq=?`, returning a "lost race" result on 0 affected rows (R2, no `ForUpdate`).
- [ ] T012 Create the chainer in `services/audit/chain.go`: hash = hex `SHA-256(CanonicalContent)`, a non-blocking `signalChainer()` channel, a 1 s ticker fallback and a retry on a lost race, running under `graceful`. Add `Init(ctx)` that starts the chainer when `setting.AuditRecordEnabled()`, and register it with `mustInitCtx` in `routers/init.go`. Make `writeEvent` in `services/audit/event.go` call `signalChainer()` after insert.
- [ ] T013 [P] Add `services/audit/chain_test.go`: events inserted concurrently from several goroutines get gap-free, strictly increasing `seq`, each `prev_hash` equals the predecessor's `hash`, and `hash` recomputes from `CanonicalContent`.

**Checkpoint**: Schema, settings, action catalog and sequencing ready. User stories can start.

---

## Phase 3: User Story 1 - Complete, attributable, confidential record of privileged actions (Priority: P1) 🎯 MVP

**Goal**: In compliance mode every privileged catalog action yields exactly one fully attributed, redacted event, recorded fail-closed.

**Independent Test**: Enable compliance mode, run privileged actions as session user, token, impersonating admin, Actions task and service account, including requests carrying secrets in listed, unlisted, nested, URL and header positions. Each action has exactly one event with all attributes, and no secret value is in `audit_event`. A failing audit insert rolls the action back (quickstart scenarios 1–3).

### Tests for User Story 1

- [ ] T014 [P] [US1] Write the table-driven redaction corpus (≥ 200 cases, SC-002) in `services/audit/redact_test.go`: baseline names at any depth and inside arrays, delimiter-token matches (`auth_token`, `client-secret`, `config.auth_header`, `webhook_secret`), URL userinfo, credential query params, `Bearer|Basic|token|Splunk` values, PEM and OpenSSH private-key blocks, admin-added entries, 40-hex commit SHAs left untouched, truncation after redaction never exposing a secret prefix, and a 64 KiB total cap.
- [ ] T015 [P] [US1] Extend `services/audit/audit_test.go` for `buildEvent`: `actor_type` derived from each `ActorCredential` prefix and from CLI or cron (R12), target defaulting to the scope (R11), `scope_owner_id` set for repository scopes, `actor_is_service_account` from the flag table, the impersonator kept, and no IP or timestamp accepted from `RecordParams` (FR-011).
- [ ] T016 [US1] Create `tests/integration/audit_compliance_test.go` with `TestAuditCompliance` subtests: (a) an org owner changes repo visibility private→public through the API with a token and gets one event with `old_visibility`, the org as scope owner and `seq > 0`; (b) creating Actions secret `DEPLOY_KEY` leaves no value in any `audit_event` column; (c) a webhook with an `authorization_header` config and a `https://u:p@host/` URL is stored with `***`; (d) a flagged service account creating a deploy key is recorded and labelled; (e) an impersonating admin changing a user's email is found by an actor filter on either account; (f) with the `audit_event` insert forced to fail, a privileged repo-setting change returns an error and the setting is unchanged.

### Implementation for User Story 1

- [ ] T017 [P] [US1] Create `services/audit/redact.go` implementing R9: `BaselineSensitiveFields` (data-model.md §8), `redact(metadata, extra []string)` with name, location and format passes in one walk, then truncation. Comment why 40-hex tokens are not format-matched. Read admin-added entries from `data-model.md` `audit_setting.sensitive_fields` through a cached getter, invalidated on update.
- [ ] T018 [P] [US1] Create `models/audit/service_account.go`: `IsServiceAccount(ctx, userID)`, `FlagServiceAccount(ctx, userID, byID)`, `UnflagServiceAccount(ctx, userID)` and `ListServiceAccounts(ctx)` over `data-model.md` `audit_service_account.user_id`, `audit_service_account.flagged_by_id`, `audit_service_account.created_unix`. Add a 60 s TTL in-memory lookup cache in `services/audit/event.go` (or a helper beside it), invalidated by the flag functions.
- [ ] T019 [US1] Extend `RecordParams` and `buildEvent` in `services/audit/event.go`, `services/audit/actor.go` and `services/audit/refs.go`: an optional explicit target (`data-model.md` `audit_event.target_type`, `audit_event.target_id`, `audit_event.target_name`), defaulting to the scope; derive `data-model.md` `audit_event.actor_type` from the credential (R12); set `data-model.md` `audit_event.actor_is_service_account` through the cached lookup; set `data-model.md` `audit_event.scope_owner_id` from `repo.OwnerID` in `ScopeFromRepository`; run `redact` before message rendering in `services/audit/message.go` and before insert. Keep `data-model.md` `audit_event.actor_credential` a reference only. Render `data-model.md` `audit_event.message` and store `data-model.md` `audit_event.metadata` only from redacted, truncated metadata. Set `data-model.md` `audit_event.ip_address` and `audit_event.timestamp_unix` only from server state. (Depends on T017, T018.)
- [ ] T020 [US1] Add `RecordTx(ctx, action, scope, metadata…) error` (and `RecordAsTx` if needed) to `services/audit/event.go`. It inserts in the caller's transaction and returns the error. In compliance mode, make `Record` of a `Privileged` action log an error and trip the write guard on failure. Outside compliance mode, `Record` stays best-effort (FR-001, FR-014, R1).
- [ ] T021 [US1] Add `AuditWriteGuard` middleware to `routers/common/audit.go`. In compliance mode, after a failed audit insert, answer POST/PUT/PATCH/DELETE with 503 until a write probe on `audit_event` succeeds. Register it in `routers/web/web.go` and `routers/api/v1/api.go` (R1 safety net).
- [ ] T022 [US1] Record `old_visibility` next to `visibility` for `repository:visibility:update`: update the message in `models/audit/action.go` and the call sites in `services/repository/repository.go`, `routers/api/v1/repo/repo.go` and `routers/private/hook_post_receive.go` (US1 #1).
- [ ] T023 [US1] Move privileged auth and account call sites to `RecordTx` inside the change's transaction, or record before external effects and abort on error: `services/auth/`, `services/auth/source/{ldap,pam,smtp}/`, `services/externalaccount/`, `services/asymkey/`, `routers/web/auth/`, `routers/web/user/setting/`, `routers/web/user/setting/security/`, `routers/api/v1/user/`, `routers/api/v1/token/`. Keep secret values out of metadata (FR-013, FR-020).
- [ ] T024 [P] [US1] Same treatment for repository call sites: `services/repository/`, `services/mirror/`, `services/migrations/`, `services/release/`, `services/wiki/`, `routers/web/repo/`, `routers/web/repo/setting/`, `routers/api/v1/repo/`. Pass an explicit target where the affected entity is not the scope (for example a deploy key or webhook).
- [ ] T025 [P] [US1] Same treatment for organization, package and project call sites: `services/org/`, `services/projects/`, `services/audit/notifier.go` (package and repository notifier events), `routers/web/org/`, `routers/api/v1/org/`.
- [ ] T026 [P] [US1] Same treatment for Actions and secret call sites: `services/actions/`, `routers/web/shared/actions/`, `routers/web/shared/secrets/`, `routers/api/v1/shared/`, `routers/api/v1/utils/`. Assert that only the secret name and scope are recorded (US1 #2).
- [ ] T027 [P] [US1] Same treatment for admin and system call sites: `services/user/`, `routers/web/admin/`, `routers/api/v1/admin/`, `routers/api/v1/api.go` (impersonation), `routers/install/`, `routers/private/`, `cmd/` (`audit.WithCLIDoer`, origin `cli`, actor type `system`). For admin user edits in system scope, set the target to the user (R11).
- [ ] T028 [US1] Add `BenchmarkRecordCompliance` next to the existing benchmark in `services/audit/audit_test.go` (or `models/audit/audit_event_benchmark_test.go`) for the SC-009 comparison (not a CI gate).

**Checkpoint**: US1 is fully functional. Events are complete, redacted, chained and fail-closed.

---

## Phase 4: User Story 2 - Scoped query and export (Priority: P1)

**Goal**: Site admins query and export everything. Org owners query and export only their org slice at event time. Every read is authorized per request and is itself recorded.

**Independent Test**: Seed events across org A, org B, a personal namespace and the instance (including a transfer A→B and a deleted, then recreated org name). Query and export as site admin, owner of A, member of A and owner of B with every filter and malformed or foreign scope values. Each reader gets exactly their slice. Forbidden scopes return 403, malformed ones 422 (SC-003).

### Tests for User Story 2

- [ ] T029 [P] [US2] Add org-slice and filter condition tests to `models/audit/audit_event_test.go`: org slice at event time, former owner on transfer, a reused org name getting a new ID and no rows, actor matching actor or impersonator, action family prefix, service-account include/exclude/only, and keyset order on `(seq, id)`.
- [ ] T030 [US2] Create `tests/integration/api_audit_test.go` with `TestAPIAuditScopes`: a role × scope matrix over `/api/v1/admin/audit/events` and `/api/v1/orgs/{org}/audit/events` (`scope=instance`, `organization:<other>`, empty, `0`, `-1`, unknown type, `repo=<foreign>`), owner revocation between two pages returning 403, export line count equal to `X-Total-Count`, checkpoint lines always present in the export, and a `system:audit:export` / `organization:audit:export` event with `{filters, count}`.

### Implementation for User Story 2

- [ ] T031 [US2] Set `data-model.md` `audit_event.scope_former_owner_id` on `repository:transfer:finish` in `services/audit/notifier.go`, recorded in the new owner's repository scope with the old owner ID as former owner (US2 #3).
- [ ] T032 [US2] Extend `EventSearchOptions` in `models/audit/audit_event.go` with `Since`, `Before`, `ActorID` (matches actor or impersonator), `ActorType`, action exact or family, `TargetType`/`TargetID`, `OrgSliceID` (R10 condition over `data-model.md` `audit_event.scope_owner_id` and `audit_event.scope_former_owner_id`), `RepoNameInOrg`, `ServiceAccounts` (include/exclude/only over `data-model.md` `audit_event.actor_is_service_account`), `Origin`, `Sort` (`seq_asc`/`seq_desc`, ties by `id`) and keyset `AfterSeq`/`AfterID`. Add `IterateEvents(ctx, opts, pageSize, fn)` using keyset pagination, and an "always include checkpoint events" option (R3).
- [ ] T033 [US2] Create `services/audit/query.go`: `ResolveAdminScope(param)` (R17: `instance`, `organization:<id>`, `user:<id>`, `repository:<id>`, otherwise a 422 error type), `ResolveOrgScope(org, params)` (path-fixed slice, `repo=<name>` narrowing, any `scope`/`org` param → 403 error type), `QueryEvents` (records `system:audit:read` or `organization:audit:read` with `{filters, count}`), and `ExportEvents(ctx, w, opts, recheck func() error)` streaming NDJSON pages of 1,000 with keyset pagination, calling `recheck` before each page and recording the `:export` event. Reuse the NDJSON line shape from `services/audit/export.go`, moved onto the AuditEvent shape of contracts/rest-api.md.
- [ ] T034 [P] [US2] Create `modules/structs/audit.go` with `AuditEvent` (and the nested actor, target and scope refs) and `AuditAction` exactly as in contracts/rest-api.md "Shared types", plus a converter in `services/convert/audit.go`.
- [ ] T035 [US2] Create `routers/api/v1/admin/audit.go` with `ListAuditEvents`, `ExportAuditEvents` and `ListAuditActions` (filters, pagination, `X-Total-Count`, 422 on malformed scope), and swagger comments.
- [ ] T036 [US2] Create `routers/api/v1/org/audit.go` with `ListOrgAuditEvents` and `ExportOrgAuditEvents`. Re-check ownership with `organization_model.IsOrganizationOwner` before each export page, and return 403 for foreign `scope`/`org` params.
- [ ] T037 [US2] Register `/admin/audit/{events,events/export,actions}` (`reqSiteAdmin`, `read:admin`) and `/orgs/{org}/audit/{events,events/export}` (`reqToken`, `reqOrgOwnership`, `read:organization`) in `routers/api/v1/api.go`, only when compliance mode is on (404 otherwise). Add response types in `routers/api/v1/swagger/audit.go`.
- [ ] T038 [US2] Add the time range, actor type, scope and service-account filters to the shared filter parsing in `routers/web/shared/audit/audit.go` and the admin list page `routers/web/admin/audit.go`. Switch the existing admin export to `ExportEvents` (keyset).
- [ ] T039 [US2] Make `routers/web/org/setting/audit.go` list the org slice (org and repositories owned at event time) and add `/org/{org}/settings/audit_logs/export` (owner-only, per-page recheck). Register the route in `routers/web/web.go`, add the Export button to the existing org audit template under `templates/org/settings/` (`audit_logs.tmpl`), and add `audit.*` strings to `options/locale/locale_en-US.json`.

**Checkpoint**: US1 and US2 work independently. Scoped reads are enforced and recorded.

---

## Phase 5: User Story 3 - Tamper-evident, durable log (Priority: P1)

**Goal**: Periodic, externally anchored checkpoints and an admin-run verification that reports the first broken event. No path edits or deletes events.

**Independent Test**: Generate events, then directly modify, delete, insert and reorder rows, and recompute the full chain. Verification (CLI, admin API and page) reports the first broken `seq`, and with an externally held checkpoint it also detects the full recomputation. No UI or API route edits or deletes events (quickstart scenarios 7–8).

### Tests for User Story 3

- [ ] T040 [P] [US3] Create `services/audit/verify_test.go` with table-driven tamper cases: content change, deleted row, inserted row, swapped order, full recomputation with a matching or mismatching external checkpoint, and a purge range with correct and wrong `last_hash` (SC-004).
- [ ] T041 [P] [US3] Add to `tests/integration/audit_compliance_test.go` an absence check that iterates over the registered web and API routes and asserts that no route under the audit paths accepts PUT/PATCH/DELETE on individual events (FR-061), plus one `POST /api/v1/admin/audit/verify` → `GET` result round trip.

### Implementation for User Story 3

- [ ] T042 [US3] Create `services/audit/checkpoint.go`: `RecordCheckpoint(ctx)` reads `data-model.md` `audit_chain_state.last_seq` and `audit_chain_state.last_hash` after draining the chainer and records `system:audit:checkpoint` with `{seq, hash}` (data-model.md §3).
- [ ] T043 [US3] Register cron task `audit_chain_checkpoint` in `services/cron/tasks_extended.go` (default schedule from `setting.Audit.CheckpointInterval`, enabled only in compliance mode).
- [ ] T044 [US3] Create `services/audit/verify.go`: `Verify(ctx, checkpoint *Checkpoint) (Result, error)` walks events by `seq` in keyset pages, recomputes each `data-model.md` `audit_event.hash`, checks each `data-model.md` `audit_event.prev_hash` link, accepts a missing `seq` only inside a `system:audit:purge` range and links across it with that range's `last_hash` (R4), compares the external checkpoint, and returns `ok` or `broken` with `first_broken_seq` and a reason (`content|order|missing|checkpoint`). Record `system:audit:verify`. Keep the latest result in memory for the GET endpoint and page.
- [ ] T045 [P] [US3] Create `cmd/admin_audit.go` with `gitea admin audit verify [--checkpoint <seq>:<hash>]` per contracts/config-cli-ui.md (stdout `OK up to seq N` / `BROKEN at seq N: <reason>`, exit 0 or 1, origin `cli`), and add the subcommand to `cmd/admin.go`.
- [ ] T046 [P] [US3] Add `POST/GET /admin/audit/verify` handlers to `routers/api/v1/admin/audit.go` (202 with `verification_event_id`, then the result) with request and response structs in `modules/structs/audit.go`, and register them in `routers/api/v1/api.go`.
- [ ] T047 [P] [US3] Add the verify page in `routers/web/admin/audit.go` and `templates/admin/audit/verify.tmpl` (optional checkpoint form, latest result). Register `/-/admin/audit/verify` in `routers/web/web.go` and add locale strings in `options/locale/locale_en-US.json`.

**Checkpoint**: The chain is verifiable and anchored externally through exports. Anchoring through streams follows in US4.

---

## Phase 6: User Story 4 - Stream events to a SIEM (Priority: P2)

**Goal**: Instance destinations receive every event, and org destinations receive only their org slice, over HTTPS NDJSON or RFC 5424 over TLS. Delivery is durable, at-least-once and in order, under the egress policy, with generic health for org admins.

**Independent Test**: Configure a site destination and an org destination pointing at `httptest.NewTLSServer` receivers, generate events in several scopes, stop and restart the receivers, and confirm complete, ordered, deduplicable, correctly scoped delivery. Destinations at `http://`, plain syslog, private, loopback or rebinding addresses are refused (quickstart scenarios 9–11, SC-007).

### Tests for User Story 4

- [ ] T048 [P] [US4] Create `services/audit/stream/syslog_test.go` with the encoder injection corpus: `"`, `\`, `]`, control characters, newlines and long values in user-controlled fields never split a frame or forge an SD param. Check octet-count length, PRI 133, and HOSTNAME and MSGID limits (FR-051).
- [ ] T049 [P] [US4] Add `services/audit/stream/destination_test.go` for save validation: scheme versus transport, `http`/`syslog`/`udp`/`tcp` refused, userinfo refused, `CheckHostIPs` refusal for private, loopback, link-local and metadata addresses, a second org destination refused, `ca_bundle_pem` on an org destination refused, and org destinations disabled instance-wide refused.
- [ ] T050 [US4] Create `tests/integration/audit_stream_test.go` with `TestAuditStreaming`: an instance and an org HTTPS destination on TLS test receivers get the right scoped events in ascending `seq` with `id`. Take the receiver down so status shows a failing category and backlog, then bring it up and confirm every event arrives. A redirect to a disallowed host is refused at connect time. The org owner's API response has no `last_error`. Checkpoint events reach the org destination. Use a shortened backoff and probe interval so the test stays fast.

### Implementation for User Story 4

- [ ] T051 [P] [US4] Add `NewAuditStreamPolicy()` to `modules/egress/policies.go`, mirroring `NewSecurityPolicy` with name `audit-stream` and `WithLocalNeedsIPAllow` (R7), with a case in `modules/egress/policies_test.go`.
- [ ] T052 [P] [US4] Create `models/audit/destination.go`: the `Destination` struct and CRUD (`GetDestinationByID`, `GetOrgDestination`, `ListDestinations(ownerID)`, `ListEnabledDestinations`, `Create`/`Update`/`Delete`), `AdvanceCursor(ctx, id, from, to)` as a conditional `UPDATE … WHERE delivered_seq = ?`, and `UpdateHealth`. Columns: `data-model.md` `audit_destination.id`, `audit_destination.owner_id`, `audit_destination.name`, `audit_destination.transport`, `audit_destination.url`, `audit_destination.auth_type`, `audit_destination.auth_header_name`, `audit_destination.auth_secret_encrypted`, `audit_destination.client_cert_pem`, `audit_destination.ca_bundle_pem`, `audit_destination.is_enabled`, `audit_destination.delivered_seq`, `audit_destination.health_status`, `audit_destination.failing_since_unix`, `audit_destination.last_success_unix`, `audit_destination.last_error`, `audit_destination.created_unix`, `audit_destination.updated_unix`. New destinations start at the current chain head.
- [ ] T053 [US4] Create `services/audit/stream/destination.go`: `ValidateAndSave(ctx, doer, ownerID, opts)` enforcing the `data-model.md` §4 Validation rules for `audit_destination.url`, `audit_destination.transport`, `audit_destination.owner_id` (one per org, `data-model.md` `audit_setting.org_destinations_enabled`) and `audit_destination.ca_bundle_pem`; encrypting `data-model.md` `audit_destination.auth_secret_encrypted` with `secret.EncryptSecret(setting.SecretKey, …)`; applying the keep-on-empty and explicit-clear rule; and recording `system:audit:destination:*` or `organization:audit:destination:*` with credentials as `***` (FR-043, FR-083). Destinations can only be created in compliance mode (R14).
- [ ] T054 [P] [US4] Create `services/audit/stream/https.go`: batch NDJSON `POST` per contracts/stream-formats.md (headers `User-Agent`, auth, `X-Gitea-Audit-Batch`), transport from `NewAuditStreamPolicy().NewHTTPTransport()`, TLS ≥ 1.2 with the system roots plus the instance-only CA bundle and an optional client certificate, at most 3 redirects all HTTPS, response body never read, success on 2xx.
- [ ] T055 [P] [US4] Create `services/audit/stream/syslog.go`: an RFC 5424 encoder (PRI 133, HOSTNAME from `setting.Domain`, MSGID = action, an `[gitea@32473 …]` SD element with §6.3.3 escaping and `\uXXXX` for control characters, MSG = NDJSON object) and an octet-counted TLS sender dialing through `NewAuditStreamPolicy().NewDialContext()`.
- [ ] T056 [US4] Create `services/audit/stream/health.go`: error classification into the `data-model.md` `audit_destination.health_status` values, sanitize `data-model.md` `audit_destination.last_error` with `util.SanitizeCredentialURLs` (site admins only, R8), and a probe (HTTPS empty `POST` or TLS handshake) every `HEALTH_PROBE_INTERVAL` for destinations with no recent delivery.
- [ ] T057 [US4] Create `services/audit/stream/worker.go`: one goroutine per enabled destination under `graceful`, started from `audit.Init` and on destination changes. Each reads `seq > delivered_seq` (org slice condition for org destinations, plus checkpoint events) in `STREAM_BATCH_SIZE` batches, sends them, and advances `data-model.md` `audit_destination.delivered_seq` only after success. Back off exponentially with jitter (1 s → 5 min), update health, and wake on chainer signals. When the backlog exceeds `STREAM_BACKLOG_CAP`, record `system:audit:streamgap` `{destination, from_seq, to_seq}`, create an admin notice with `system_model.CreateNotice`, and jump the cursor (R5, FR-045). Workers also run with compliance off if an enabled destination exists (R14).
- [ ] T058 [US4] Add destination structs `AuditDestination`, `CreateAuditDestinationOption` and `EditAuditDestinationOption` to `modules/structs/audit.go` per contracts/rest-api.md (never returning a secret, key or CA bundle; `last_error` only in site-admin responses), with converters in `services/convert/audit.go`.
- [ ] T059 [US4] Add admin destination handlers (`GET/POST /admin/audit/destinations`, `GET/PATCH/DELETE /admin/audit/destinations/{id}`, `GET /admin/audit/org-destinations`) to `routers/api/v1/admin/audit.go` and org handlers (`GET/PUT/DELETE /orgs/{org}/audit/destination`) to `routers/api/v1/org/audit.go`. Register them in `routers/api/v1/api.go` with `write:admin` / `write:organization` scopes, and add swagger in `routers/api/v1/swagger/audit.go` and `routers/api/v1/swagger/options.go`.
- [ ] T060 [US4] Add the admin destination pages in `routers/web/admin/audit.go` with `templates/admin/audit/destinations.tmpl` (health label, backlog, last success, `last_error`) and `templates/admin/audit/destination_edit.tmpl` (credential fields show "Set"/"Not set" and are never filled in). Register `/-/admin/audit/destinations[/new|/{id}]` in `routers/web/web.go`. Use `tw-*` utilities and no new Vue.
- [ ] T061 [US4] Add the org destination page in `routers/web/org/setting/audit.go` with `templates/org/settings/audit_destination.tmpl` (generic status only). Register it under `/org/{org}/settings/audit_logs/destination` in `routers/web/web.go`, and add `audit.destination.*` strings to `options/locale/locale_en-US.json`.
- [ ] T062 [US4] Create `tests/e2e/audit-destination.test.ts`: a site admin adds an HTTPS destination and sees it listed with a status label, using semantic locators and no `sleep`.

**Checkpoint**: Streaming works for instance and org destinations. Checkpoints now leave the database through streams as well.

---

## Phase 7: User Story 5 - Retention and legal hold (Priority: P2)

**Goal**: DB-managed retention with a 90-day floor and a 7-day grace period, legal holds on org, user or time range, and a compliance-aware purge that keeps undelivered and held events and records purge ranges.

**Independent Test**: Seed events of various ages and scopes, place holds, run `delete_old_audit_events`, and confirm exactly the right events remain and `verify` still passes. Retention below 90 is refused. Shortening retention or lifting a hold does not purge anything for 7 days. Undelivered events survive (quickstart scenarios 12–13).

### Tests for User Story 5

- [ ] T063 [P] [US5] Create `services/audit/retention_test.go`: effective retention during and after the grace period, org, user and time holds and combined holds, overlapping holds where lifting one keeps events covered by the other, a lifted hold during grace, events above the minimum instance `delivered_seq` kept, events inside a recorded stream gap purgeable, hold place and lift events kept, `seq = 0` kept, purge ranges with `last_hash` limited to 500 per event, and verification passing after purge.
- [ ] T064 [US5] Add a retention and hold flow to `tests/integration/audit_compliance_test.go`: `PATCH /api/v1/admin/audit/settings` with `retention_days=89` → 422, 365→90 followed by cleanup purges nothing newer than 365 days, a user hold keeps the user's backdated events, `DELETE /admin/audit/holds/{id}` requires a reason, and `system:audit:retention`, `:hold:place` and `:hold:lift` events are present.

### Implementation for User Story 5

- [ ] T065 [P] [US5] Create `models/audit/hold.go`: the `Hold` struct, `PlaceHold`, `LiftHold`, `ListHolds(state)`, `ActiveHoldsForPurge(now)` (lifted within the grace period still active) and `HoldCoverageCond(hold)` (all set criteria AND-ed: org slice, user as actor, impersonator or target, time BETWEEN). Columns: `data-model.md` `audit_hold.id`, `audit_hold.org_id`, `audit_hold.user_id`, `audit_hold.from_unix`, `audit_hold.to_unix`, `audit_hold.reason`, `audit_hold.placed_by_id`, `audit_hold.placed_unix`, `audit_hold.lifted_by_id`, `audit_hold.lifted_unix`, `audit_hold.place_event_id`, `audit_hold.lift_event_id`, with the §6 Validation rules.
- [ ] T066 [US5] Create `services/audit/settings.go` (retention part): `SetRetention(ctx, doer, days)` refuses below 90, and on shortening stores `data-model.md` `audit_setting.previous_retention_days` and `audit_setting.retention_grace_until_unix` (now + 7d). Add `EffectiveRetention(ctx)` (data-model.md §5) and record `system:audit:retention` `{old, new, grace_until}`. Add `PlaceHold`/`LiftHold` service wrappers that validate that the org or user exists, record `system:audit:hold:place|lift`, and store the event IDs in `data-model.md` `audit_hold.place_event_id` / `audit_hold.lift_event_id`.
- [ ] T067 [US5] Create `services/audit/retention.go`: a compliance-aware `Purge(ctx)` applying R15 (a)–(e) in batches, recording one `system:audit:purge` per batch of ≤ 500 contiguous ranges with `{from, to, last_hash}` and `count`, then a checkpoint (FR-062, FR-064). Outside compliance mode keep `audit_model.DeleteOldEvents` with `RETENTION_DAYS`.
- [ ] T068 [US5] Make `delete_old_audit_events` in `services/cron/tasks_extended.go` call `audit.Purge` in compliance mode (registered even when `RETENTION_DAYS <= 0`, since retention then comes from the DB), and keep the current behaviour otherwise.
- [ ] T069 [US5] Add `GET/PATCH /admin/audit/settings` (retention part) and `GET/POST /admin/audit/holds` plus `DELETE /admin/audit/holds/{id}` (reason body) to `routers/api/v1/admin/audit.go`, with `AuditSettings`, `EditAuditSettingsOption`, `AuditHold`, `CreateAuditHoldOption` and `LiftAuditHoldOption` in `modules/structs/audit.go`, routes in `routers/api/v1/api.go` and swagger in `routers/api/v1/swagger/{audit.go,options.go}`.
- [ ] T070 [US5] Add the admin pages in `routers/web/admin/audit.go` with `templates/admin/audit/settings.tmpl` (retention with the pending grace period shown) and `templates/admin/audit/holds.tmpl` (active and lifted lists, place form, lift with reason). Register `/-/admin/audit/{settings,holds}` in `routers/web/web.go` and add locale strings in `options/locale/locale_en-US.json`.

**Checkpoint**: Retention and holds are enforced and cannot be used to erase recent activity.

---

## Phase 8: User Story 6 - Manage audit configuration with change control (Priority: P3)

**Goal**: Site admins manage sensitive fields, service-account flags and the org-destination toggle. Config-file changes are recorded at start. Every change records old and new values.

**Independent Test**: Perform each management action through UI and API as site admin, org owner, org member and regular user. Confirm permissions and that each change produces a correct record. Restart with `COMPLIANCE` toggled off and confirm a `system:audit:config` event reaches the still-configured destination (quickstart scenarios 14–15).

### Tests for User Story 6

- [ ] T071 [P] [US6] Add to `services/audit/redact_test.go` (or a new `services/audit/settings_test.go`): adding `ssn` redacts it, removing a baseline entry or adding a core attribute name is refused, invalid entries are refused, self-flagging a service account is refused, and the config snapshot diff produces the expected `{changes: {key: {old, new}}}`.
- [ ] T072 [US6] Add a permission and change-record pass to `tests/integration/api_audit_test.go`: `PATCH /admin/audit/settings` with `sensitive_fields` and `org_destinations_enabled`, `PUT/DELETE /admin/audit/service-accounts/{username}` (self → 403), an org member who is not an owner gets 403 on `/orgs/{org}/audit/*` and on `/org/{org}/settings/audit_logs`, and each change has its event with old and new values.

### Implementation for User Story 6

- [ ] T073 [US6] In `services/audit/settings.go`, add `SetSensitiveFields(ctx, doer, custom []string)` enforcing the `data-model.md` `audit_setting.sensitive_fields` Validation rules (§5) and recording `system:audit:sensitivefields`, invalidating the redaction cache from T017. Add `SetOrgDestinationsEnabled(ctx, doer, bool)` for `data-model.md` `audit_setting.org_destinations_enabled`, which disables the existing org destinations and stops their workers when turned off and records `system:audit:orgdestinations`. Add `SetServiceAccount(ctx, doer, user, flagged)`, which refuses when `doer.ID == user.ID` (`data-model.md` `audit_service_account.flagged_by_id`), records `system:audit:serviceaccount` with the user as target, and invalidates the lookup cache.
- [ ] T074 [US6] Create `services/audit/configsnapshot.go`: at `audit.Init`, after recording is ready, compare the audit-relevant app.ini values (`RECORD_OUTPUT`, `COMPLIANCE`, `RETENTION_DAYS`, `CHECKPOINT_INTERVAL`, `STREAM_BATCH_SIZE`, `STREAM_BACKLOG_CAP`, `HEALTH_PROBE_INTERVAL`) with `data-model.md` `audit_setting.config_snapshot`. Record `system:audit:config` on a difference and store the new snapshot (FR-016). This runs whenever recording is enabled, so disabling compliance is still recorded and streamed.
- [ ] T075 [US6] Extend `GET/PATCH /admin/audit/settings` in `routers/api/v1/admin/audit.go` with `sensitive_fields{baseline[], custom[]}` (baseline or core names → 422) and `org_destinations_enabled`. Add `GET /admin/audit/service-accounts` and `PUT/DELETE /admin/audit/service-accounts/{username}` (self → 403), with structs in `modules/structs/audit.go`, routes in `routers/api/v1/api.go` and swagger in `routers/api/v1/swagger/{audit.go,options.go}`.
- [ ] T076 [US6] Extend `templates/admin/audit/settings.tmpl` (read-only baseline, editable custom list, org-destination toggle) and add `templates/admin/audit/service_accounts.tmpl` (flag and unflag, self disabled) with handlers in `routers/web/admin/audit.go`. Register `/-/admin/audit/service-accounts` in `routers/web/web.go`, add the tab navigation across all admin audit templates, and add locale strings in `options/locale/locale_en-US.json`.

**Checkpoint**: All user stories are functional and change-controlled.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Generation, linting, validation and documentation across all stories.

- [ ] T077 Run `make generate-swagger` to regenerate `templates/swagger/v1-*.generated.json`, then `make swagger-check`.
- [ ] T078 [P] Run `make fmt` and `make lint-go lint-templates`, and fix causes rather than disabling linters. Check the 2026 copyright headers on new `.go` files and that `fmt.Errorf` prefixes name their function.
- [ ] T079 [P] Run `go test ./models/audit/ ./services/audit/... ./modules/setting/ ./modules/egress/`, `make test-migration`, `make 'test-integration#TestAuditCompliance'`, `make 'test-integration#TestAPIAuditScopes'`, `make 'test-integration#TestAuditStreaming'` and `GITEA_TEST_E2E_FLAGS='tests/e2e/audit-destination.test.ts' make test-e2e`. Integration tests should take under 2 s each and the e2e test under 4 s.
- [ ] T080 Walk through the manual scenarios 1–15 and the performance checks (`BenchmarkRecordCompliance` against `BenchmarkRecord`, a 1 M-event keyset export) in `specs/001-audit-compliance-streaming/quickstart.md`, and record the results.
- [ ] T081 [P] Prepare the companion `WIP:` docs-repository PR text: the `[audit]` cheat-sheet entries from contracts/config-cli-ui.md and an action catalog page generated from `AllActions()`. Keep it concise and user-facing.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup and blocks every story. T005 (migration) and T007 (model columns) come before T010–T012. T008 comes before T012.
- **US1 (Phase 3)**: depends on Foundational. This is the MVP.
- **US2 (Phase 4)**: depends on Foundational. It needs US1's T019 (`scope_owner_id` recorded) for real data, but its tests seed rows directly, so it can be developed alongside US1.
- **US3 (Phase 5)**: depends on Foundational. Purge-range verification (T044) is unit-tested with hand-built purge events, so it does not wait for US5.
- **US4 (Phase 6)**: depends on Foundational. It reuses the org slice condition from US2 (T032) for org destinations, so T057 depends on T032.
- **US5 (Phase 7)**: depends on Foundational. The delivery floor (R15 c) reads `audit_destination.delivered_seq`, so T067 depends on T052 (US4 model). The org hold coverage reuses T032.
- **US6 (Phase 8)**: depends on US1 (redaction and service-account cache) and extends US5's settings service, endpoint and template (T066, T069, T070).
- **Polish (Phase 9)**: after every story you plan to ship.

### User Story Dependencies (completion order)

```text
Setup → Foundational ─┬─ US1 (MVP) ─────────────────────┐
                      ├─ US2 ─┬─ US4 ─┬─ US5 ─ US6 ──────┤→ Polish
                      └─ US3 ─┘       │                  │
                                      └──────────────────┘
```

### Within Each User Story

- Tests are written first and must fail before the implementation.
- Models come before services, services before API and web handlers, and handlers before templates and locale.
- `modules/structs/audit.go`, `routers/api/v1/admin/audit.go`, `routers/api/v1/api.go`, `routers/web/web.go` and `options/locale/locale_en-US.json` are shared across stories, so tasks touching them in different stories are sequential, never [P].

### Parallel Opportunities

- Phase 2: T004, T006, T010, T011 and T013 run in parallel once T003, T005 and T007 are done.
- US1: T014, T015, T017 and T018 in parallel. After T019 and T020, the call-site tasks T023–T027 cover separate directories. T023 is not marked [P] because it touches the most call sites and settles the `RecordTx` usage pattern that T024–T027 follow in parallel.
- US3: T040 and T041 in parallel. T045, T046 and T047 in parallel after T044.
- US4: T048, T049, T051, T052, T054 and T055 in parallel.
- US5: T063 and T065 in parallel.
- After Foundational, US1 and US3 can be worked on by different people at the same time, and so can US2.

---

## Parallel Example: User Story 1

```bash
# Tests first, together:
Task: "Redaction corpus in services/audit/redact_test.go"           # T014
Task: "buildEvent attribute tests in services/audit/audit_test.go"  # T015

# Independent building blocks, together:
Task: "Redaction pass in services/audit/redact.go"                  # T017
Task: "Service account model in models/audit/service_account.go"    # T018

# After T019/T020, call-site migration by area, together:
Task: "Repository call sites → RecordTx"                            # T024
Task: "Organization/package/project call sites → RecordTx"          # T025
Task: "Actions and secrets call sites → RecordTx"                   # T026
Task: "Admin, system and CLI call sites → RecordTx"                 # T027
```

## Parallel Example: User Story 4

```bash
Task: "Syslog encoder corpus in services/audit/stream/syslog_test.go"   # T048
Task: "Save validation tests in services/audit/stream/destination_test.go" # T049
Task: "NewAuditStreamPolicy in modules/egress/policies.go"              # T051
Task: "Destination model in models/audit/destination.go"                # T052
Task: "HTTPS sender in services/audit/stream/https.go"                  # T054
Task: "Syslog sender in services/audit/stream/syslog.go"                # T055
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational).
2. Complete Phase 3 (US1): compliance-mode recording that is complete, redacted, chained and fail-closed.
3. **Stop and validate**: `TestAuditCompliance` and quickstart scenarios 1–3.
4. This is shippable on its own: the existing admin audit page and export already show the richer events.

### Incremental Delivery

1. Foundational + US1 → MVP.
2. + US2 → scoped org and admin API query and export (SOC 2 evidence export, scoped org audit).
3. + US3 → verification and checkpoints (tamper-evidence).
4. + US4 → SIEM streaming (Splunk scenario).
5. + US5 → retention with legal hold (Larch & Finch scenario).
6. + US6 → change-controlled management.

Each increment passes its own Independent Test without breaking the earlier ones.

### Parallel Team Strategy

After Foundational: developer A takes US1, developer B takes US2 then US4, developer C takes US3 then US5. US6 comes last, once US1 and US5 are merged.

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks.
- Commit after each task or logical group, using Conventional Commits with the `Assisted-by` trailer per AGENTS.md.
- Never add an endpoint that edits or deletes individual events (FR-061). Never return or log destination credentials (FR-043).
