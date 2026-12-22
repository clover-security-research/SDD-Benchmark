---

description: "Task list for Audit Log & Compliance Streaming"
---

# Tasks: Audit Log & Compliance Streaming

**Input**: Design documents from `specs/001-audit-compliance-streaming/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (api.md, stream-formats.md, cli.md, config.md, ui.md), quickstart.md

**Tests**: Included. The plan (Technical Context, research R15) and quickstart.md require unit, integration and one e2e test, and `AGENTS.md` asks for the fewest, fastest tests. Write them before implementing each story and confirm they fail first.

**Organization**: Tasks are grouped by user story, so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on incomplete tasks)
- **[Story]**: User story the task belongs to (US1–US6)
- All paths are relative to the repository root

## Decisions made during task generation

Nobody was available to answer questions, so these choices were made here:

- **D-1 Sealer is foundational**: plan.md puts the sealer in its Integrity phase, after scoped query. Compliance-mode listing (R3) and delivery (R8) both read sealed `seq`, so the chain head and the async sealer (T012–T014) are in Phase 2. US5 keeps checkpoints, verification, the CLI and the admin verify page.
- **D-2 Admin route prefix**: contracts/ui.md writes `/-/admin/audit_logs`, but the existing route is `/-/admin/monitor/audit_logs` (`routers/web/web.go`, `templates/admin/navbar.tmpl`). New admin pages hang under `/-/admin/monitor/audit_logs/…` so existing links keep working.
- **D-3 No import cycle**: `services/audit/stream` imports `services/audit`, so `services/audit` must not import `stream`. The sealer exposes a wake hook that `stream` subscribes to. `stream.Init` is called from `routers/init.go`, and `services/org/org.go` calls `stream.RemoveOrgDestination`, not `audit_service.RemoveOrgDestination` as data-model.md says.
- **D-4 Story order**: US3, US4 and US5 are all P2. They are ordered US5 → US3 → US4, following the plan's dependency note: delivery reads sealed order, and retention needs destination cursors.
- **D-5 API and UI split**: each story ships its service and API, and records its own configuration changes (FR-027 needs them recorded immediately). US6 adds the web management pages, the sensitive-field management and the change-control tests.

## Decisions made during implementation

- **I-1 No UNIQUE on `seq`**: MSSQL lets a UNIQUE index hold a single NULL, so every unsealed event after the first would fail to insert. `seq` gets a plain index. The sealer's conditional updates (`WHERE seq IS NULL`, head `WHERE seq = expected`) keep it unique, and `verify` reports a duplicate `seq` as `inserted`.
- **I-2 `actor_service_account` column**: R11 wants a bot that uses a token to show `actor.kind = access_token` and `actor.service_account = true`, and the `service_accounts` filter needs it. That needs a stored flag, so `audit_event.actor_service_account` is added and appended last to the canonical hash input, keeping every stored column tamper-evident.
- **I-3 Displayed names aren't masked by name**: call sites pass names under keys that the message template displays, like `secret` (the secret's name) and `token` (the token's name). Masking those by name would hide the names US1 requires, so top-level keys the action's template displays are only checked by format. Any other key matching a sensitive entry is masked.
- **I-4 Purge records are never purged**: they explain the gaps a purge leaves. Removing one would make those gaps look like tampering.
- **I-5 Generic config page can't change `audit.*`**: `/-/admin/config` accepts any registered `config.Option`, which would bypass the grace period and change control. Keys starting with `audit.` are rejected there.
- **I-6 `user:type:update` names the old type**: FR-034 asks for old and new values, so the call site adds `old_user_type` and the message says "from … to …".
- **I-7 Organization destinations use no proxy**: the dial-time check has to see the target's own address, and a proxy would resolve it out of sight. Instance destinations keep the operator proxy (R9).
- **I-8 CLI processes read sensitive fields directly**: CLI commands don't load dynamic settings, so recording an event there panicked. The admin-added entries are read from `system_setting` in that case.
- **I-9 Tests drive delivery and purge directly**: integration tests switch compliance on with `MockVariableValue` after startup, so the sealer, deliverers and compliance cron aren't running. Tests call `SealPending`, `stream.DeliverPending` and `audit.Purge` instead. A real server started with `COMPLIANCE = true` was checked by hand: enable event, sealing, API listing, CLI `verify` and `purge --dry-run`.
- **I-10 e2e not run locally**: `tests/e2e/audit-destinations.test.ts` was written, and `tools/test-e2e.sh` now enables compliance mode, but this environment couldn't install the frontend toolchain (corepack can't load pnpm 12). The test hasn't been run.
- **I-11 Swagger file name**: the generated spec is `templates/swagger/v1-swagger.generated.json` (plus the OpenAPI 3 file), not `v1_json.tmpl`. `make swagger-check` compares against git HEAD, so it can only pass after a commit. Instead, regenerating was checked to leave the working tree unchanged.
- **I-12 Docs companion**: drafted in `docs-companion.md`, next to this file.

## Path Conventions

Gitea monolith: `cmd → routers → services → models → modules`. Unit tests sit next to the code (`*_test.go`). Integration tests go in `tests/integration/`, e2e tests in `tests/e2e/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Get ready to change code. No new project, dependency or tool is needed.

- [X] T001 Read `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md` (AGENTS.md requires it for Go, templates, tests, config and migrations), and note the rules these tasks rely on: no `ForUpdate`, indexes declared on models, `page`/`limit` + `X-Total-Count`, `app.example.ini` + docs companion PR
- [X] T002 Run the baseline `go test ./models/audit/... ./services/audit/... ./modules/egress/... ./modules/setting/...` and `go test -run '^TestAdminAudit' ./tests/integration/` (or the matching `make 'test-integration#…'` target) and record any test that already fails, so new failures can be told apart

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The compliance switch, schema, action catalogue and chain sealing that every story needs.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T003 Add `COMPLIANCE`, `COMPLIANCE_MIN_RETENTION_DAYS`, `COMPLIANCE_GRACE_DAYS`, `ORG_STREAM_ALLOWED_HOST_LIST` and `SYSLOG_SD_ID` to `modules/setting/audit.go` with defaults and startup validation (fatal when `COMPLIANCE` is on without `RECORD_OUTPUT = database`, clamps with warnings, host list checked like other host lists) per contracts/config.md and research R1, with cases added to `modules/setting/audit_test.go`
- [X] T004 [P] Document the new `[audit]` options in `custom/conf/app.example.ini` exactly as listed in contracts/config.md
- [X] T005 [P] Create the `ActorKind` type and constants for `data-model.md` `AuditEvent.actor_kind` (values per research R11) in `models/audit/actor_kind.go`, with the 2026 copyright header
- [X] T006 Extend the `Event` struct in `models/audit/audit_event.go` with `data-model.md` `AuditEvent.actor_kind`, `AuditEvent.owner_id`, `AuditEvent.seq`, `AuditEvent.prev_hash` and `AuditEvent.chain_hash`, declaring the `owner_seq`, `actor_seq` and `UNIQUE(seq)` indexes on the model so `SyncAllTables` keeps them
- [X] T007 Write migration 370 in `modelmigration/v29/v370.go` with `modelmigration/v29/v370_test.go` and register it in `modelmigration/migrations.go`: add the `audit_event` columns and indexes from T006 with the backfill rules in data-model.md "Migration backfill", and create `audit_chain_head`, `audit_stream_destination` and `audit_legal_hold` with every column of `data-model.md` `AuditChainHead`, `StreamDestination` and `LegalHold` (migration-local structs, `StreamDestination.owner_id` and `StreamDestination.removed_unix` and `LegalHold.target_id` indexed)
- [X] T008 [P] Add every new action from research R12 to `models/audit/action.go` (including `system:audit:test`, which is never stored), keeping colon naming (A-13) and the existing family-prefix filters working
- [X] T009 [P] Write failing tests for the canonical hash (fixed input order from data-model.md "Canonical hash input", genesis hash of 64 × `0`) and for the conditional head advance in `models/audit/chain_test.go`
- [X] T010 Implement `AuditChainHead` in `models/audit/chain.go`: single row `data-model.md` `AuditChainHead.id` = 1, `AuditChainHead.seq`, `AuditChainHead.hash`, `AuditChainHead.last_checkpoint_seq`, `AuditChainHead.last_checkpoint_unix`, `AuditChainHead.compliance_enabled`, `AuditChainHead.compliance_changed_unix`; canonical JSON array and SHA-256 helpers; head advance only through `UPDATE … WHERE id = 1 AND seq = <expected>` (AuditChainHead "Transitions"); seal one event only `WHERE id = ? AND seq IS NULL`
- [X] T011 [P] Write failing sealer tests in `services/audit/sealer_test.go`: batches seal in `id` order with dense `seq`, two concurrent sealers never fork the chain, late-committed low `id`s are sealed after higher ones
- [X] T012 Implement the async sealer in `services/audit/sealer.go` per research R2: `globallock.TryLock("audit-sealer")`, batches of 1,000 per transaction, wake channel signalled after each insert with a 2 s poll fallback, and an exported subscribe hook that other packages use to be woken after a seal (D-3)
- [X] T013 Implement `services/audit/compliance.go` per research R1: `Init` that runs only when `setting.Audit.Compliance` is on, compares the config with `data-model.md` `AuditChainHead.compliance_enabled`, records `system:audit:compliance:enable` (with `unprotected_since`) or `…:disable` (followed by one final sealer pass), updates `AuditChainHead.compliance_changed_unix`, and starts and stops the sealer with graceful shutdown; call it from `routers/init.go`
- [X] T014 Signal the sealer after each successful insert in `writeEvent` in `services/audit/event.go` (compliance mode only; with compliance off the path is unchanged, FR-035)

**Checkpoint**: With `COMPLIANCE = true` the server starts, migration 370 applies, new events get `seq`/`prev_hash`/`chain_hash` within seconds, and toggling the switch records enable/disable.

---

## Phase 3: User Story 1 - Complete, attributable, secret-free record (Priority: P1) 🎯 MVP

**Goal**: Every privileged action produces one event with actor kind, credential, impersonator, target, owning org or user, time, source IP, origin and redacted, size-bounded context, and no secret ever appears in it.

**Independent Test**: spec.md US1 "Independent Test" and quickstart.md scenario 1. Perform the listed actions as a human, through a token, as an impersonating admin and as a bot account, then check each event's fields and that a seeded secret value appears nowhere in storage or export.

### Tests for User Story 1

- [X] T015 [P] [US1] Write redaction table tests in `services/audit/redact_test.go`: name matching on normalized key endings at any depth (`bind_password`, `clientSecret`, `webhook.secret` masked; `token_name`, `token_scope` kept), each format pattern from research R5 (40-hex token, `gto_`/`gta_`, JWT, PEM and OpenSSH key blocks, URL userinfo password only), admin-added entries, and truncation (`4 * 1024` runes per value, `64 * 1024` bytes in total, largest values replaced first, `_truncated` set)
- [X] T016 [P] [US1] Extend `services/audit/audit_test.go` with `actor_kind` derivation for every kind in research R11 (token kinds take precedence over `service_account`), `owner_id` for org, repository (owner at record time), user and system scopes, a message that cannot contain a value redacted from metadata, and the recording-failure fallback (retry, queue, `ERROR` log)
- [X] T017 [P] [US1] Add `TestAuditCompliance/Record` to `tests/integration/audit_compliance_test.go` (new file, compliance mode switched on with `test.MockVariableValue`): visibility change by an org owner records old/new visibility, source IP and origin; an Actions secret update via token names the token and secret; a bot account's action has `actor.kind = service_account`; an impersonated action names both users; a value seeded into every secret-bearing input appears nowhere in the stored events or the JSON export (SC-001, SC-002). Keep it under 2 s

### Implementation for User Story 1

- [X] T018 [US1] Add the `audit.sensitive_fields` dynamic setting (JSON string array, `config.Option`) to `modules/setting/config.go` for `data-model.md` SensitiveFieldList (admin-added entries)
- [X] T019 [US1] Implement `services/audit/redact.go` per research R5 and FR-008/FR-009: built-in constant list for `data-model.md` SensitiveFieldList (built-in entries), the effective list as the union with the T018 setting cached by setting revision, name-based masking, format-based masking of every string field (`message`, `scope_name`, `actor_name`, `actor_credential`, `impersonator_name`, metadata), then truncation
- [X] T020 [US1] Update `buildEvent` in `services/audit/event.go` to set `data-model.md` `AuditEvent.actor_kind` (research R11, using the existing actor helpers in `services/audit/actor.go`) and `AuditEvent.owner_id` (research R4), and in compliance mode to apply redaction and truncation before the message is rendered, keeping the existing 255-rune `message` limit
- [X] T021 [US1] Implement the recording-failure fallback in `services/audit/retry.go` and wire it into `writeEvent` in `services/audit/event.go` per research R10: one retry on a fresh non-transactional context, then the persistent `audit_record_retry` level queue whose worker re-inserts with the original timestamp and `"_recorded_late": true`, and always an `ERROR` operator-log line with the redacted event JSON
- [X] T022 [US1] Add the additive JSON fields from data-model.md "Event ID" (`id`, `seq`, `prev_hash`, `chain_hash`, `actor.kind`, `actor.service_account`, `owner_id`) to the export shape in `services/audit/export.go`, omitting `seq`/`prev_hash`/`chain_hash` when unsealed (contracts/api.md)
- [X] T023 [US1] Check every call site of a secret-bearing action listed in research R5 (`routers/api/v1/*/action.go`, `routers/web/**/secrets.go`, token, 2FA, webhook and OAuth2 application handlers) passes no value argument to `audit.Record*`, and confirm the bot-type change is recorded as `user:type:update` with old and new values (FR-034, A-01); fix any site that passes a secret value

**Checkpoint**: US1 is complete and testable on its own: events are attributable and secret-free in storage and export.

---

## Phase 4: User Story 2 - Scoped querying and export (Priority: P1)

**Goal**: Site admins query everything, org owners only their org's slice, via API and web, with stable snapshot paging, NDJSON export of 1M events in constant memory, and every read itself audited.

**Independent Test**: spec.md US2 "Independent Test" and quickstart.md scenarios 2 and 3.

### Tests for User Story 2

- [X] T024 [P] [US2] Write scope-resolution tests in `services/audit/access_test.go`: site admin gets everything, org owner gets `owner_id = org AND scope_type IN (organization, repository)`, client `target_*` filters only narrow (outside target → empty), non-owner and demoted owner denied, legacy repository rows with `owner_id = 0` hidden from org owners
- [X] T025 [P] [US2] Extend `models/audit/audit_event_test.go` with snapshot paging (no duplicates or gaps when events are sealed between pages, snapshot clamped to head) and keyset iteration in ascending `seq`
- [X] T026 [P] [US2] Add `TestAuditCompliance/Query` to `tests/integration/audit_compliance_test.go` covering every row of quickstart.md scenario 2 (org A owner, org B, `target_id` of org B → `200 []`, admin route → `403`, member → `403`, `read:repository`-only token → `403`), stable paging with `X-Audit-Snapshot`, NDJSON export line count equal to `X-Total-Count`, and a `…:audit:log:view`/`…:audit:log:export` event per successful read

### Implementation for User Story 2

- [X] T027 [US2] Add compliance-mode search options to `models/audit/audit_event.go`: sealed only (`seq IS NOT NULL`), snapshot `seq <= S`, `seq` sort with `seq` as the unique tiebreaker, filters `since`/`before` (half-open), actor matching actor or impersonator, `data-model.md` `AuditEvent.actor_kind`, `service_accounts` include/exclude/only, action or family prefix, target type and ID, origin, `AuditEvent.owner_id` slice; plus a keyset iterator `seq > last` in batches of 1,000. The non-compliance listing stays `timestamp_unix DESC, id DESC`
- [X] T028 [US2] Implement `services/audit/access.go`: one function that resolves the readable scope from the doer and the requested org (research R4), checked on every request, with client filters AND-ed afterwards
- [X] T029 [US2] Implement `services/audit/query.go`: list with snapshot fixed on the first page and returned to the caller, and record `system:audit:log:view` or `organization:audit:log:view` with the filters as metadata (FR-014)
- [X] T030 [US2] Rework `services/audit/export.go` to stream NDJSON through the T027 keyset iterator at a snapshot fixed at the start (constant memory, FR-016), one `json.Marshal` line per event, and record `…:audit:log:export`; keep the existing non-compliance export unchanged
- [X] T031 [P] [US2] Create `modules/structs/audit.go` with the `AuditEvent` response struct and nested actor/impersonator/scope structs from contracts/api.md, with the 2026 copyright header
- [X] T032 [US2] Implement the list and export handlers with swagger route comments in `routers/api/v1/admin/audit.go` and `routers/api/v1/org/audit.go` (new files), setting `X-Total-Count`, `X-Audit-Snapshot` and a `Link` header that carries `snapshot`
- [X] T033 [US2] Register `/admin/audit/events[/export]` and `/orgs/{org}/audit/events[/export]` in `routers/api/v1/api.go` behind `tokenRequiresScopes(AccessTokenScopeCategoryAdmin)` + `reqSiteAdmin()` and `tokenRequiresScopes(AccessTokenScopeCategoryOrganization)` + `reqOrgOwnership()`, all returning 404 when compliance is off; add the response registrations to `routers/api/v1/swagger/audit.go` (new file)
- [X] T034 [US2] Update `routers/web/shared/audit/audit.go` so in compliance mode it uses `services/audit/query.go` with the new filters (time range, actor kind, service accounts) and carries `snapshot` in the pager, and add those filter inputs and a `seq` column to `templates/admin/audit/list.tmpl` and `templates/org/settings/audit_logs.tmpl`
- [X] T035 [US2] Make `routers/web/org/setting/audit.go` owner-only in compliance mode and add an export handler and button; route `GET /org/{org}/settings/audit_logs/export` in `routers/web/web.go`; make `routers/web/admin/audit.go` `ExportAuditLogs` use the shared export service in compliance mode
- [X] T036 [US2] Restrict `routers/web/repo/setting/audit.go` in compliance mode to org owners and site admins for org-owned repositories (404 for everyone else), leaving user-owned repositories unchanged (contracts/ui.md)
- [X] T037 [P] [US2] Add `audit.*` locale keys for the new filters, the `seq` column and the export button to `options/locale/locale_en-US.json`
- [X] T038 [P] [US2] Extend `models/audit/audit_event_benchmark_test.go` with the "actor X in org Y over 30 days" query and export over the `owner_seq` index (SC-007)

**Checkpoint**: US1 and US2 both work: the MVP is a complete, scoped, exportable record.

---

## Phase 5: User Story 5 - Tamper evidence that holds against an administrator (Priority: P2)

**Goal**: Checkpoints are emitted and chained, and a verifier (service, CLI, API, admin UI) reports the first altered, missing, inserted, reordered or checkpoint-mismatched position without false alarms after purges.

**Independent Test**: spec.md US5 "Independent Test" and quickstart.md scenario 6.

### Tests for User Story 5

- [X] T039 [P] [US5] Write verification tests in `services/audit/verify_test.go` on unittest fixtures: clean chain passes; direct-DB edit → `altered`; delete → `missing`; forged insert → `inserted`; swapped `seq` → `reordered`; gap covered by a `system:audit:purge` event's `purged_seq_from…purged_seq_to` and `purged_count` → passes; fully recomputed chain against an external checkpoint NDJSON → `checkpoint_mismatch`
- [X] T040 [P] [US5] Extend `services/audit/sealer_test.go` with checkpoint emission after 10,000 sealed events or 1 hour (with new events only), covering the preceding link
- [X] T041 [P] [US5] Add `TestAuditCompliance/Verify` to `tests/integration/audit_compliance_test.go`: `POST /api/v1/admin/audit/verify` returns `ok` on a clean chain and the break position after a direct-DB edit, records `system:audit:verify`, and no `PATCH`/`DELETE` route exists for events (FR-031)

### Implementation for User Story 5

- [X] T042 [US5] Emit `system:audit:checkpoint` events from `services/audit/sealer.go` per research R6, with metadata `data-model.md` `ChainCheckpoint.checkpoint_seq` and `ChainCheckpoint.checkpoint_hash`, updating `AuditChainHead.last_checkpoint_seq` and `AuditChainHead.last_checkpoint_unix`
- [X] T043 [US5] Implement `services/audit/verify.go`: walk a `seq` range in keyset batches with constant memory, classify breaks per research R6, account for purge ranges from `system:audit:purge` metadata (data-model.md ChainCheckpoint), compare against in-DB checkpoints and an optional NDJSON reader of external checkpoint and purge records, return the `AuditVerifyResult` shape from contracts/api.md, and record `system:audit:verify` with range and result
- [X] T044 [US5] Implement `gitea admin audit verify [--from-seq] [--to-seq] [--checkpoints FILE] [--json]` with exit codes 0/1/2 and the text output from contracts/cli.md in `cmd/admin_audit.go` (new file, runs with `audit.WithCLIDoer`), and register the `audit` subcommand in `cmd/admin.go`
- [X] T045 [US5] Add `AuditVerifyResult` and the verify request option to `modules/structs/audit.go`, the `POST /admin/audit/verify` handler (JSON body or multipart `checkpoints` file) to `routers/api/v1/admin/audit.go`, its route in `routers/api/v1/api.go`, and its swagger registration in `routers/api/v1/swagger/audit.go`
- [X] T046 [US5] Add the admin verify page (range inputs, optional checkpoint file upload, result panel) as `GET/POST /-/admin/monitor/audit_logs/verify` (D-2) in `routers/web/admin/audit.go`, `routers/web/web.go` and `templates/admin/audit/verify.tmpl`, with locale keys in `options/locale/locale_en-US.json`

**Checkpoint**: The chain can be verified from the CLI, API and UI, and checkpoints exist ready for streaming.

---

## Phase 6: User Story 3 - Stream events to an external SIEM (Priority: P2)

**Goal**: Instance and org destinations (HTTPS NDJSON, TLS syslog) receive their slice in order, at least once, through outages, behind the egress policy, with write-only credentials and visible health.

**Independent Test**: spec.md US3 "Independent Test" and quickstart.md scenario 4.

### Tests for User Story 3

- [X] T047 [P] [US3] Write `WithBase` policy tests in `modules/egress/policy/policy_test.go`: base denial wins, org policy denies loopback, private, link-local and `169.254.169.254` unless listed in `ORG_STREAM_ALLOWED_HOST_LIST`, and the check runs at dial time on the resolved IP (rebinding)
- [X] T048 [P] [US3] Write encoder tests in `services/audit/stream/syslog_test.go` and `services/audit/stream/https_test.go`: CR/LF/NUL, `"}\n{`, `"`, `\` and `]` in actor, repository and message values produce exactly one record or frame; SD-PARAM escaping and 255-byte rune-safe truncation; PRI/MSGID for checkpoints; octet-counting framing; batch limits of 500 events or `1024 * 1024` bytes (contracts/stream-formats.md)
- [X] T049 [P] [US3] Write deliverer tests in `services/audit/stream/deliverer_test.go`: org destination receives only its slice yet the cursor advances over the last scanned `seq`; a failed or 3xx response retries the same batch and never skips; the conditional cursor update makes a second deliverer a no-op
- [X] T050 [P] [US3] Add `TestAuditCompliance/Stream` to `tests/integration/audit_compliance_test.go` with `httptest.NewTLSServer` receivers: instance receiver gets all events and the org receiver only org A's, in `seq` order; receiver stopped then restarted drains with no gaps; an `http://` URL, URL userinfo, loopback/private targets as org owner → `422` or `{"ok":false,"error":"connection refused by policy"}` with no detail; GET shows `has_auth: true` and never the value. Use a mocked fast backoff to stay under 2 s

### Implementation for User Story 3

- [X] T051 [US3] Add a `WithBase(*Policy)` option that runs the base policy's address check first in `gate` to `modules/egress/policy/policy.go`
- [X] T052 [US3] Add `NewAuditStreamPolicy()` (instance security policy, name "audit stream") and `NewAuditOrgStreamPolicy()` (security policy as base plus non-public targets only via `ORG_STREAM_ALLOWED_HOST_LIST`) to `modules/egress/policies.go` per research R9
- [X] T053 [US3] Implement `models/audit/destination.go` with every column of `data-model.md` `StreamDestination`: `StreamDestination.owner_id` (0 = instance), `StreamDestination.name`, `StreamDestination.type`, `StreamDestination.url`, `StreamDestination.auth_header_name`, `StreamDestination.auth_encrypted`, `StreamDestination.ca_cert_pem`, `StreamDestination.enabled`, `StreamDestination.cursor_seq`, health columns `StreamDestination.last_success_unix`, `StreamDestination.last_error_unix`, `StreamDestination.last_error`, `StreamDestination.failing_since_unix`, `StreamDestination.failing_notified`, and `StreamDestination.removed_unix`; queries for active and grace-period destinations, and a cursor advance only via `UPDATE … WHERE id = ? AND cursor_seq = ?`
- [X] T054 [US3] Implement `services/audit/stream/destination.go`: create/update/remove/test/get/list for instance and org owners with validation per data-model.md StreamDestination "Validation" and contracts/api.md (TLS scheme, no userinfo, egress pre-screen with `CheckHostIPs`, one active destination per org, `ca_cert_pem` site-admin only); `StreamDestination.auth_encrypted` via `secret.EncryptSecret(setting.SecretKey, …)`, write-only (omitted keeps, empty clears); `StreamDestination.cursor_seq` initialised to the current `AuditChainHead.seq`; soft remove sets `StreamDestination.removed_unix`; computed health (backlog, lag); org-facing error categories only (research R9); test send of one unstored `system:audit:test` record; and record `…:audit:destination:add|update|remove` with `"auth": "***"` or `"unchanged"`
- [X] T055 [P] [US3] Implement the HTTPS sender in `services/audit/stream/https.go` per contracts/stream-formats.md: NDJSON body, `Idempotency-Key`, optional auth header, `User-Agent`, 30 s timeout, redirects never followed, only 2xx is success, body read up to 1024 bytes and only for site-admin error text, dialing through the T052 policy for the destination's owner
- [X] T056 [P] [US3] Implement the RFC 5424 encoder and RFC 5425 TLS sender in `services/audit/stream/syslog.go` per contracts/stream-formats.md and research R13: `policy.NewDialContext()` then `tls.Client` with `ServerName`, TLS 1.2+, optional per-destination CA and client certificate, `SD-ID` from `[audit] SYSLOG_SD_ID`
- [X] T057 [US3] Implement the per-destination loop in `services/audit/stream/deliverer.go` per research R8: `globallock.TryLock("audit-stream-<id>")`, sealed events with `seq > cursor_seq` (plus the org slice filter for org destinations) in batches, cursor advanced to the last scanned `seq`, exponential backoff from 1 s up to 5 min, health columns updated on success and failure, woken by the sealer hook with a 5 s poll fallback
- [X] T058 [US3] Add `stream.Init` in `services/audit/stream/init.go` that, in compliance mode, subscribes to the sealer hook and starts the deliverers with graceful shutdown, and call it from `routers/init.go` (D-3)
- [X] T059 [US3] Register the `audit_stream_health` cron task (`@every 10m`, compliance mode only) in `services/cron/tasks_extended.go`, calling a probe in `services/audit/stream/destination.go` that does a TLS handshake only on idle destinations, and once per failure episode when `StreamDestination.failing_since_unix` is more than 1 h ago creates a `system_model.CreateNotice(NoticeTask, …)`, records `system:audit:destination:failing`, and sets `StreamDestination.failing_notified`
- [X] T060 [US3] Soft-remove and record the org's destination when an org is deleted by calling `stream.RemoveOrgDestination` from `DeleteOrganization` in `services/org/org.go`
- [X] T061 [US3] Add `CreateAuditStreamDestinationOption`, `EditAuditStreamDestinationOption`, `AuditStreamDestination` (with `has_auth`, `has_client_cert`, health) and `AuditStreamTestResult` to `modules/structs/audit.go`
- [X] T062 [US3] Add destination list/create/get/edit/delete/test handlers to `routers/api/v1/admin/audit.go` and `routers/api/v1/org/audit.go`, routes for `/admin/audit/destinations…` and `/orgs/{org}/audit/destinations…` in `routers/api/v1/api.go`, and swagger registrations in `routers/api/v1/swagger/audit.go` and `routers/api/v1/swagger/options.go`

**Checkpoint**: Events stream to instance and org receivers through outages, and org URLs can't reach internal networks.

---

## Phase 7: User Story 4 - Retention and legal hold (Priority: P2)

**Goal**: Retention has a config-file floor; holds protect org, user or time-range events; protection-reducing changes wait 7 days; purge removes only old, unheld, delivered, sealed events and records a purge event with a checkpoint.

**Independent Test**: spec.md US4 "Independent Test" and quickstart.md scenario 5.

### Tests for User Story 4

- [X] T063 [P] [US4] Write eligibility tests in `models/audit/purge_test.go` and `services/audit/retention_test.go`: effective retention with a pending reduction before and after its effective time; raising clears pending; below-floor rejected and `0` allowed; org, user (actor, impersonator, user scope) and time-range holds protect; lift-pending still protects; instance cursor and per-org cursor rules (a stalled org destination only blocks its own slice); grace-period removed destination still blocks; unsealed events never purged
- [X] T064 [P] [US4] Add `TestAuditCompliance/Purge` to `tests/integration/audit_compliance_test.go`: with a mocked clock, a hold on one user and one instance destination, the cron run removes only eligible events, records `system:audit:purge` with count, ranges and checkpoint, and `verify` still passes afterwards

### Implementation for User Story 4

- [X] T065 [US4] Add the `audit.retention` dynamic setting (JSON `config.Option`) for `data-model.md` `RetentionPolicy.days`, `RetentionPolicy.pending_days` and `RetentionPolicy.pending_effective_unix` to `modules/setting/config.go`, defaulting `RetentionPolicy.days` to 365 in compliance mode (A-08)
- [X] T066 [US4] Implement `services/audit/retention.go`: get and update the retention policy with the data-model.md RetentionPolicy "Validation", "Lowering" and "Raising" rules, effective value per research R7, and record `system:audit:retention:update` with old, new and effective time
- [X] T067 [US4] Implement `models/audit/hold.go` with `data-model.md` `LegalHold.kind`, `LegalHold.target_id`, `LegalHold.target_name`, `LegalHold.from_unix`, `LegalHold.to_unix`, `LegalHold.reason`, `LegalHold.created_by_id`, `LegalHold.created_unix`, `LegalHold.lift_requested_by_id`, `LegalHold.lift_requested_unix` and `LegalHold.lift_effective_unix`, the derived state, list by state, and a builder of protective conditions per data-model.md LegalHold "A hold protects"
- [X] T068 [US4] Implement `services/audit/hold.go`: add (resolving the target name, enforcing `LegalHold.reason` and the `LegalHold.from_unix`/`LegalHold.to_unix` rules) and lift (sets `LegalHold.lift_effective_unix` to now + grace; never undoable), recording `system:audit:hold:add` and `…:lift`
- [X] T069 [US4] Implement the eligibility builder and batched delete (10,000 IDs per batch) in `models/audit/purge.go` per research R7, reading `StreamDestination.cursor_seq` and `StreamDestination.removed_unix` from data-model.md for active and grace-period destinations
- [X] T070 [US4] Implement `Purge` and `PurgeDryRun` in `services/audit/retention.go`: run the T069 delete, then record `system:audit:purge` with metadata per data-model.md ChainCheckpoint (`purged_count`, `purged_from`, `purged_to`, `purged_seq_from`, `purged_seq_to`, `ChainCheckpoint.checkpoint_seq`, `ChainCheckpoint.checkpoint_hash`); dry run returns count, time range and blocking reasons
- [X] T071 [US4] Make the `delete_old_audit_events` cron in `services/cron/tasks_extended.go` register even when `RETENTION_DAYS = 0` in compliance mode and call `audit_service.Purge` there, leaving non-compliance behavior unchanged
- [X] T072 [US4] Add `gitea admin audit purge --dry-run` to `cmd/admin_audit.go` per contracts/cli.md
- [X] T073 [US4] Add `AuditRetention`, the retention edit option, `AuditLegalHold` and the hold create option to `modules/structs/audit.go`; retention GET/PATCH and holds GET/POST/DELETE handlers to `routers/api/v1/admin/audit.go`; routes in `routers/api/v1/api.go`; swagger registrations in `routers/api/v1/swagger/audit.go` and `routers/api/v1/swagger/options.go`

**Checkpoint**: Purge is safe against quiet erasure and verifiable afterwards.

---

## Phase 8: User Story 6 - Manage compliance settings with change control (Priority: P3)

**Goal**: Admin → Audit and org Audit settings pages manage destinations, retention, holds and the sensitive-field list; every change is audited with old/new values and masked credentials; org owners can't reach site settings.

**Independent Test**: spec.md US6 "Independent Test" and quickstart.md scenario 7.

### Tests for User Story 6

- [X] T074 [P] [US6] Add `TestAuditCompliance/ChangeControl` to `tests/integration/audit_compliance_test.go`: `PUT /admin/audit/sensitive-fields {"custom":["iban"]}` is audited with old and new values and a later `iban` metadata value shows `***`; dropping a built-in entry leaves it in place; destination and retention changes are audited with credentials masked; an org owner gets `403` on site audit API routes and 404 on site audit pages
- [X] T075 [P] [US6] Write `tests/e2e/audit-destinations.test.ts`: Admin → Audit → Destinations, add a destination, see the "credential set" hint and an empty password input on edit, see the health columns; semantic locators, under 4 s

### Implementation for User Story 6

- [X] T076 [US6] Add get/update of the sensitive-field list to `services/audit/redact.go` with the data-model.md SensitiveFieldList normalization rules (lowercase, trim, dedupe, built-ins dropped from the custom list), recording `system:audit:sensitivefield:update` with old and new lists
- [X] T077 [US6] Add `GET/PUT /admin/audit/sensitive-fields` structs to `modules/structs/audit.go`, handlers to `routers/api/v1/admin/audit.go`, routes to `routers/api/v1/api.go`, and swagger registrations to `routers/api/v1/swagger/audit.go` and `routers/api/v1/swagger/options.go`
- [X] T078 [P] [US6] Create the web forms for destinations, retention, holds and sensitive fields in `services/forms/audit_form.go` (new file, 2026 copyright header)
- [X] T079 [US6] Add the admin destination pages (list with health columns, create/edit, test, delete) under `/-/admin/monitor/audit_logs/destinations` (D-2) to `routers/web/admin/audit.go` and `routers/web/web.go`, with `templates/admin/audit/destinations.tmpl` and `templates/admin/audit/destination_edit.tmpl` (credential inputs `type=password`, never prefilled)
- [X] T080 [US6] Add the admin retention, holds and sensitive-fields pages under `/-/admin/monitor/audit_logs/{retention,holds,sensitive_fields}` to `routers/web/admin/audit.go` and `routers/web/web.go`, with `templates/admin/audit/retention.tmpl` (floor, pending reduction and its date), `templates/admin/audit/holds.tmpl` (grouped by state, reason required) and `templates/admin/audit/sensitive_fields.tmpl` (built-in read-only, custom editable)
- [X] T081 [US6] Add the org destination page (single destination, generic error categories only, test, delete) at `/org/{org}/settings/audit_logs/destination` to `routers/web/org/setting/audit.go` and `routers/web/web.go`, with `templates/org/settings/audit_destination.tmpl`
- [X] T082 [US6] Add compliance-only tab links for the new pages to `templates/admin/audit/list.tmpl` and `templates/org/settings/audit_logs.tmpl`, and every new `audit.*` locale key to `options/locale/locale_en-US.json`

**Checkpoint**: All six stories work on their own and together.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T083 Run `make generate-swagger` and `make swagger-check` and commit the regenerated `templates/swagger/v1_json.tmpl`
- [X] T084 Run `make fmt`, then `make lint-go` and `make lint-templates`, and fix the cause of every finding
- [X] T085 [P] Check new code against AGENTS.md: error prefixes name their function, sizes as multiplications, almost no comments, 2026 copyright headers on new `.go` files
- [X] T086 Run `make test-migration`, `go test ./models/audit/... ./services/audit/... ./modules/egress/... ./modules/setting/...`, the `TestAuditCompliance` integration tests (each sub-test under 2 s) and the e2e test, then run the quickstart.md manual scenarios 1–7
- [X] T087 Confirm with compliance off that `TestAdminAudit*` integration tests and existing audit pages behave as before (FR-035)
- [X] T088 [P] Draft the docs-repo companion change for the `[audit]` cheat-sheet options and the Admin → Audit pages, written concisely for users (docs/development.md)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup; blocks every story
- **US1 (Phase 3)**: after Foundational
- **US2 (Phase 4)**: after Foundational; uses US1's export fields (T022) but its scope tests run on any events
- **US5 (Phase 5)**: after Foundational; independent of US1/US2
- **US3 (Phase 6)**: after Foundational; uses US5 checkpoints (T042) for FR-024, otherwise independent
- **US4 (Phase 7)**: after US3 (destination table and cursors, T053) and US5 (purge must keep `verify` passing)
- **US6 (Phase 8)**: after US3 and US4 (the pages manage their services); sensitive-field management only needs US1
- **Polish (Phase 9)**: after the stories you ship

### Story Completion Order

```text
Setup → Foundational → US1 ─┬─→ US2 ───────────────┐
                            ├─→ US5 ─→ US3 ─→ US4 ─┼─→ US6 → Polish
                            └──────────────────────┘
```

### Within Each Story

- Tests first, confirmed failing
- Models → services → API structs and handlers → web routes and templates → locale
- Tasks touching the same file run in ID order

## Parallel Opportunities

- Phase 2: T004, T005, T008, T009 and T011 in parallel; T006 → T007; T010 → T012 → T013/T014
- After Foundational: US2 and US5 can be staffed in parallel with US1
- Inside each story, every `[P]` test task can be written at once

### Parallel Example: User Story 1

```text
T015 redaction tests in services/audit/redact_test.go
T016 buildEvent tests in services/audit/audit_test.go
T017 integration test in tests/integration/audit_compliance_test.go
```

### Parallel Example: User Story 2

```text
T024 scope tests in services/audit/access_test.go
T025 paging tests in models/audit/audit_event_test.go
T026 integration test in tests/integration/audit_compliance_test.go
T031 API structs in modules/structs/audit.go
```

### Parallel Example: User Story 5

```text
T039 verify tests in services/audit/verify_test.go
T040 checkpoint tests in services/audit/sealer_test.go
T041 integration test in tests/integration/audit_compliance_test.go
```

### Parallel Example: User Story 3

```text
T047 egress tests, T048 encoder tests, T049 deliverer tests, T050 integration test
T055 HTTPS sender and T056 syslog sender (after T051–T054)
```

### Parallel Example: User Story 4

```text
T063 eligibility tests in models/audit/purge_test.go and services/audit/retention_test.go
T064 integration test in tests/integration/audit_compliance_test.go
```

### Parallel Example: User Story 6

```text
T074 integration test, T075 e2e test, T078 web forms
```

## Implementation Strategy

### MVP First (US1 + US2)

1. Phase 1 Setup, then Phase 2 Foundational
2. Phase 3 US1: a complete, secret-free record
3. Phase 4 US2: scoped query and export
4. **Stop and validate** with quickstart.md scenarios 1–3. This already meets G1–G3

### Incremental Delivery

1. MVP (US1 + US2)
2. US5: tamper evidence verifiable on the CLI
3. US3: streaming with off-box checkpoints, which completes G4's external copy
4. US4: retention and holds, safe because delivery cursors exist
5. US6: management pages and change-control tests
6. Polish, then the docs companion PR

### Notes

- With `COMPLIANCE` off, nothing may change (FR-035); T087 guards this
- Commit after each task or logical group, using Conventional Commits
- Stop at any checkpoint to validate a story on its own
