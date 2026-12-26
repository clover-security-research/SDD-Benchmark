---

description: "Task list for Audit Log & Compliance Streaming"
---

# Tasks: Audit Log & Compliance Streaming

**Input**: Design documents from `/specs/001-audit-compliance-streaming/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md defines a test plan ("Test plan" table) and quickstart.md lists the automated checks that must pass, so each phase carries the tests that table assigns to it. They follow the repository rule of the fewest, fastest tests (unit first, integration under two seconds each); they are written alongside the implementation, not test-first.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Existing Gitea monolith; paths are relative to the repository root and follow the "Source Code" tree in plan.md.
- `R<n>` refers to a decision in research.md; `FR-…`/`SC-…` to spec.md; "contracts/…" to the files under `specs/001-audit-compliance-streaming/contracts/`.
- Field citations use `data-model.md` and `Entity.field`, with these entity names: `AuditEvent` (§1), `ChainState` (§2), `ChainGap` (§3), `CleanupRecord` (§4), `StreamDestination` (§5), `LegalHold` (§6), `RetentionPolicy` (§7), `SensitiveFieldList` (§8), `AppState` (§9), `User` (§10). The cited definition is canonical; tasks do not restate it.
- Every new behaviour is gated on `setting.AuditComplianceEnabled()`; with the switch off the existing audit trail must behave as it does today (FR-001).
- Locale strings go only into `options/locale/locale_en-US.json`. New `.go` files carry a 2026 copyright header.

## Decisions made while generating tasks

Nobody was available to answer questions; these were decided here.

1. **Phase order follows plan.md "Build order", adjusted to keep spec priorities.** US2 precedes US1 (both P1): query and export must never serve unredacted events, and US1's old/new-value scenario needs US2's context work. The chain **sealer** is in the Foundational phase instead of US6: streaming (US3/US4) delivers sealed events only and retention (US5) records gaps in the chain, so both P2 stories need it; US6 (P3) then only adds verification. This lets the stories run in priority order P1 → P2 → P3.
2. **One migration (370) in the Foundational phase creates every table and column**, as plan.md specifies; the model structs for stream destinations and legal holds are created in the stories that use them.
3. **Compliance-gated route groups are Foundational**, so each story only adds handlers and no story depends on another story's routing.
4. **The action catalogue page and `gitea admin audit actions` belong to US2** (FR-005 is a completeness requirement).
5. **Not tasks**: SC-011 (security review closure) and SC-012 (pilot partners) are release criteria (plan.md, Open Points 6). The security reviewer's sign-off on the privileged-action inventory (R15) and the three other **Confirm** items (R6 keyed hash, R10 renamed keys, R13 syslog credential) remain open for humans; implementation proceeds on the recorded decisions.
6. **User documentation lives in a separate documentation repository** (`docs/development.md`); T085 prepares the companion change and does not add user docs to this repository.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration switch and the reading the repository requires before code changes

- [X] T001 Read the guides required by `AGENTS.md` for the areas this feature touches: `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md`, `docs/development.md`; note the rules on migrations, conditional updates, API structs/swagger and pagination that plan.md's Constitution Check lists
- [X] T002 Add `[audit] COMPLIANCE_MODE` (default false) and `COMPLIANCE_MIN_RETENTION_DAYS` (default 90), `setting.AuditComplianceEnabled()`, and the startup guard that stops startup when compliance mode is on and `RECORD_OUTPUT` is not `database` (R1, contracts/configuration-and-surfaces.md) in `modules/setting/audit.go`, with unit tests for the new options and the guard in `modules/setting/audit_test.go`
- [X] T003 [P] Document both options and the `[cron.delete_old_audit_events]` compliance note exactly as in contracts/configuration-and-surfaces.md in `custom/conf/app.example.ini`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, event attribution, the mandatory query slice, the hash-chain sealer, the shared event format and the gated route groups that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Extend the `Event` model in `models/audit/audit_event.go` with the new columns and indexes per data-model.md `AuditEvent.uuid`, `AuditEvent.actor_service_account`, `AuditEvent.owner_id`, `AuditEvent.target_type`, `AuditEvent.target_id`, `AuditEvent.target_name`, `AuditEvent.chain_seq`, `AuditEvent.chain_prev_hash`, `AuditEvent.chain_hash`; declare the new and the existing indexes on the struct (R19) and add no update or single-event delete function (data-model.md §1 Rules, FR-008)
- [X] T005 [P] Add the `IsServiceAccount` column per data-model.md `User.is_service_account` in `models/user/user.go`
- [X] T006 [P] Create the chain models in `models/audit/chain.go`: single-row state per data-model.md `ChainState.id`, `ChainState.head_seq`, `ChainState.head_hash`, `ChainState.coverage_start_seq`, `ChainState.updated_unix`, and gap rows per data-model.md `ChainGap.from_seq`, `ChainGap.to_seq`; add the seal-batch function that writes the three `chain_*` columns only `WHERE chain_seq = 0` and commits with the conditional update of the state row described in data-model.md §2 (R6)
- [X] T007 Write migration 370 in `modelmigration/v29/v370.go` and register it in `modelmigration/migrations.go`: `audit_event` columns (data-model.md §1, back-filling `AuditEvent.uuid` for existing rows), `user.is_service_account` (§10), and the tables `audit_chain_state` (§2), `audit_chain_gap` (§3), `audit_stream_destination` (§5) and `audit_legal_hold` (§6), using `SyncWithOptions(IgnoreDrop…)` for the partial changes; add `modelmigration/v29/v370_test.go` covering the back-fill
- [X] T008 Add every action in data-model.md "New actions" with a message template to `models/audit/action.go` (placeholders must not contain a baseline sensitive term from data-model.md `SensitiveFieldList`)
- [X] T009 Add the mandatory `Slice` (`All` / `OwnerID`) to `EventSearchOptions` and make `ToConds` always apply it in `models/audit/audit_event.go` (data-model.md §1 "Query options", R4); update the existing callers `routers/web/admin/audit.go`, `routers/web/org/setting/audit.go`, `routers/web/shared/audit/audit.go` and the repository and personal audit views so each passes an explicit slice without changing what it shows today; unit test in `models/audit/audit_event_test.go` that search conditions always include the slice
- [X] T010 [P] Resolve the owner at record time per R3 (organization → itself, repository → `repo.OwnerID`, user → itself, system → 0) by extending `scopeRef` in `services/audit/refs.go` and `services/audit/scoped.go`, with cases added to `services/audit/scoped_test.go`
- [X] T011 In `services/audit/event.go`, make `writeEvent` set data-model.md `AuditEvent.uuid`, `AuditEvent.owner_id` (never recomputed), `AuditEvent.actor_service_account` (label only, never a reason to skip, FR-006) and data-model.md `AuditEvent.target_type` / `AuditEvent.target_id` / `AuditEvent.target_name` (default: the scope), add an optional target to `RecordParams`, and write metadata with sorted keys per data-model.md `AuditEvent.metadata`; extend `services/audit/audit_test.go`
- [X] T012 Implement the canonical form and hash from contracts/event-format.md "Integrity value" and the sealer from R6 (trigger after insert, periodic sweep, `globallock` key `audit-chain-seal`, 10-minute sealing window, `ChainState.coverage_start_seq` set on first seal) in `services/audit/chain.go`; unit tests for hash stability in `services/audit/chain_test.go` and for sealing order and the conditional update under concurrent sealers in `models/audit/chain_test.go`
- [X] T013 Create `services/audit/compliance.go`: service init that starts the sealer, and startup transition recording that compares the switch with data-model.md `AppState.audit-compliance-mode` and records `system:audit:compliance:enable` / `:disable` with a system actor (R1, FR-002); call it from `routers/init.go`
- [X] T014 Implement the event object of contracts/event-format.md in `services/audit/format.go` (extending `services/audit/export.go` and `Event.MarshalJSON` in `models/audit/audit_event.go`): new fields `id`, `credential_type` (derived from data-model.md `AuditEvent.actor_credential`), `scope` and `origin` with the values of data-model.md `AuditEvent.scope_type` and `AuditEvent.origin`, `service_account`, `owner`, `target`, `integrity`; `metadata` emitted byte-for-byte as stored; one NDJSON line per event; object unchanged with compliance mode off; extend `services/audit/export_test.go` with values containing line breaks, quotes and control characters (FR-049, FR-051, FR-052)
- [X] T015 Add the compliance-gated route groups, answering 404 when compliance mode is off: web `/-/admin/audit/**` (existing admin middleware) in `routers/web/web.go`, and API `/admin/audit-log/**` and `/orgs/{org}/audit-log/**` with exactly the middleware of contracts/rest-api.md "Authorization" (R5) in `routers/api/v1/api.go`; create the handler files `routers/api/v1/admin/audit.go` and `routers/api/v1/org/audit.go` and add an "Audit" group to `templates/admin/navbar.tmpl`

**Checkpoint**: With compliance mode on, events are recorded with id, owner, target and service-account label and are sealed in order; with it off nothing changes. `go test ./models/audit/ ./services/audit/... ./modules/setting/` and `make test-migration` pass.

---

## Phase 3: User Story 2 - Every privileged action is recorded, with no secrets in the record (Priority: P1) 🎯 MVP

**Goal**: Every action in the catalogue produces one correctly attributed event, and no credential reaches storage, whichever field it arrives in.

**Independent Test**: Perform catalogue actions as a human, via a token, as a runner and as a flagged service account, submitting credential values in expected and unexpected fields; one event per action exists with the right actor, and no submitted credential appears in any stored event (quickstart.md Scenario 2).

### Implementation for User Story 2

- [X] T016 [P] [US2] Implement the sensitive-field list in `services/audit/sensitive_fields.go`: built-in baseline constant and site-admin additions per data-model.md `SensitiveFieldList` (stored in `AppState.audit-sensitive-fields`), key normalization and contains-matching (R10 step 2), and a save function that records `system:audit:sensitivefields:update` with added and removed entries (FR-014)
- [X] T017 [US2] Implement redaction and truncation as one pure function in `services/audit/redact.go`: by name at any depth (FR-011), by value shape on every string — PEM private-key blocks, `Bearer|Basic|token` values, URL userinfo, JWT shapes, 40-hex strings that are a live access token checked through `token_last_eight` (FR-012, R10 step 3) — then truncation with the limits and markers of R11 and contracts/event-format.md
- [X] T018 [P] [US2] Table-driven unit tests in `services/audit/redact_test.go` covering plan.md's redaction row: listed, nested, case/separator variants, contains-match, URL userinfo, PEM, bearer values, JWT, live token vs commit id, truncation after redaction
- [X] T019 [US2] Apply redact → render message → truncate in `writeEvent` before insert, in compliance mode only, covering context, target and message per data-model.md `AuditEvent.metadata`, `AuditEvent.message` and `AuditEvent.target_name` (FR-010) in `services/audit/event.go` and `services/audit/message.go`
- [X] T020 [US2] Rename metadata keys and message placeholders that hold *names* but collide with the sensitive list (for example `token` → `name`, `token_scope` → `scopes`, `secret`, `key`; R10 "Key naming consequence") in `models/audit/action.go` and at every `audit.Record` / `RecordAs` / `RecordScoped` call site under `routers/` and `services/`; add a test in `services/audit/redact_test.go` asserting no registered message placeholder matches the sensitive list
- [X] T021 [US2] Never-capture review (FR-013, FR-004): go through every `audit.Record` / `RecordAs` / `RecordScoped` call site under `routers/web/`, `routers/api/v1/`, `routers/private/` and `services/` and make each pass only named fields, with secret-holding fields (secret values, passwords, token values, two-factor seeds, webhook secrets) passed as `set` / `changed` / `cleared` markers and no request body, header, cookie or query string passed
- [X] T022 [US2] Inventory the registry against the six subsystems of FR-005 (R15) and add the missing authentication actions — successful sign-in, failed sign-in with attempted identity and no actor account, sign-out — to `models/audit/action.go`, recording them in `routers/web/auth/auth.go` and the other sign-in paths under `routers/web/auth/`
- [X] T023 [US2] Add the missing package actions (publish and the other privileged package operations found by the inventory) to `models/audit/action.go` and record them in `services/packages/`
- [X] T024 [US2] Add old and new values as `old_<name>` / `new_<name>` context to every action that changes a setting (FR-004, contracts/event-format.md `metadata`), and a specific target where one exists (team, webhook, key), at the call sites under `routers/web/admin/`, `routers/web/org/`, `routers/web/repo/setting/`, `routers/web/user/setting/`, `routers/api/v1/` and `services/`; add any remaining privileged actions the inventory finds missing for repositories, organizations, Actions and administration to `models/audit/action.go`
- [X] T025 [P] [US2] Add a registry test in `models/audit/action_test.go` that fails for an action without a message template or outside a documented family (R15)
- [X] T026 [US2] Service-account flag in the web admin area (R16, FR-007): checkbox in `templates/admin/user/edit.tmpl`, field in `AdminEditUserForm` in `services/forms/admin.go`, handling in `routers/web/admin/users.go`, and the update in `services/user/update.go` that sets data-model.md `User.is_service_account` and records `user:serviceaccount:update`; strings in `options/locale/locale_en-US.json`
- [X] T027 [US2] Service-account flag in the API: optional `service_account` in `EditUserOption` in `modules/structs/admin_user.go`, handling in `routers/api/v1/admin/user.go`, and `service_account` on the `User` response for site-admin callers only in `modules/structs/user.go` and `services/convert/user.go` (contracts/rest-api.md "Service-account flag")
- [X] T028 [US2] Sensitive-field list API, site admin only (FR-015): `GET` and `PATCH /admin/audit-log/sensitive-fields` per contracts/rest-api.md with structs in `modules/structs/audit.go`, swagger registration in `routers/api/v1/swagger/options.go` and a new `routers/api/v1/swagger/audit.go`, handlers in `routers/api/v1/admin/audit.go`, routes in `routers/api/v1/api.go`
- [X] T029 [US2] Sensitive-field list page `GET`/`POST /-/admin/audit/sensitive_fields` showing built-in entries as not removable: handlers in `routers/web/admin/audit.go`, form in `services/forms/admin.go`, template `templates/admin/audit/sensitive_fields.tmpl`, routes in `routers/web/web.go`, strings in `options/locale/locale_en-US.json`
- [X] T030 [US2] Surface recording failures (FR-009, R17) in `services/audit/event.go`: keep `log.Error`, add an admin notice through `system_model.CreateNotice` limited to one per 10 minutes per process, and a failure counter shown on the admin audit listing in `routers/web/admin/audit.go` and `templates/admin/audit/list.tmpl`
- [X] T031 [US2] Publish the catalogue (FR-005): page `GET /-/admin/audit/actions` in `routers/web/admin/audit.go` with `templates/admin/audit/actions.tmpl` and its route in `routers/web/web.go`, and the command `gitea admin audit actions [--json]` in a new `cmd/admin_audit.go` registered in `cmd/admin.go` (contracts/configuration-and-surfaces.md "Command line")
- [X] T032 [US2] Integration tests in a new `tests/integration/audit_compliance_test.go` (`TestAuditCompliance`): the service-account flag can be set only by a site admin, is recorded, and its actions are still recorded and labelled; a secret submitted through a recorded action and a URL with embedded credentials never appear in the stored event; the sensitive-field endpoints refuse org owners and cannot remove a built-in entry

**Checkpoint**: Recorded events are complete, attributed and redacted before storage (quickstart.md Scenario 2).

---

## Phase 4: User Story 1 - Investigate who did what, within my authorized scope (Priority: P1) 🎯 MVP

**Goal**: Site admins query and export all events; organization owners query and export exactly their organization's slice; everyone else is refused.

**Independent Test**: With actions performed in two organizations and at instance level, a site admin finds all of them with filters, each organization owner finds only their own organization's events through every list and export path and scope value, and a non-admin finds none (quickstart.md Scenario 1).

### Implementation for User Story 1

- [X] T033 [US1] Extend `EventSearchOptions` and `ToConds` in `models/audit/audit_event.go` with the optional filters of data-model.md §1 "Query options" (action prefix, target type + name or id, `Since` / `Before`, service-account mode, `AfterID`), keeping the `timestamp, id` tiebreaker (R19) and avoiding TEXT columns in struct conditions; cover the combined filters in `models/audit/audit_event_test.go`
- [X] T034 [P] [US1] Implement `services/audit/access.go`: build the `Slice` only from verified permissions and the area accessed (admin area → `All`, organization area → that organization), apply client scope values with `AND`, and refuse an organization reader's scope that is not the organization itself or a repository scope (R4, FR-017); unit tests for the narrowing and refusal rules in `services/audit/access_test.go`
- [X] T035 [US1] Keyset export in `services/audit/export.go` (R19): stream the full matching set oldest first by `id` cursor as NDJSON, record `system:audit:export` / `organization:audit:export` with scope and filters when an export starts (FR-021), and allow one running export per user
- [X] T036 [US1] Add time-range, target, scope (site admin only) and service-account filters and the slice-aware view to `routers/web/shared/audit/audit.go`; add the filter controls, the target, credential-type and service-account columns, old/new values, and the default-`exclude` service-account chip with its one-click include to `templates/shared/audit/list.tmpl`, with strings in `options/locale/locale_en-US.json` (FR-007, FR-018, contracts/configuration-and-surfaces.md)
- [X] T037 [US1] Switch the admin export in `routers/web/admin/audit.go` to the recorded keyset export of T035 with the listing's filters
- [X] T038 [US1] In compliance mode make the organization listing use the `owner_id` slice from `services/audit/access.go`, and add `GET /org/{org}/settings/audit_logs/export` for the organization's slice, in `routers/web/org/setting/audit.go`, `templates/org/settings/audit_logs.tmpl` and `routers/web/web.go`; with compliance mode off keep the current organization condition (R4 "Existing behaviour kept")
- [X] T039 [P] [US1] Add the `AuditEvent` API struct matching contracts/event-format.md to `modules/structs/audit.go` and the model → API conversion in a new `services/convert/audit.go`
- [X] T040 [US1] Implement `GET /admin/audit-log` and `GET /admin/audit-log/export` in `routers/api/v1/admin/audit.go` with the query parameters, `X-Total-Count`, `limit` capped at `[api] MAX_RESPONSE_ITEMS`, NDJSON for `Accept: application/x-ndjson`, and 429 for a second concurrent export (contracts/rest-api.md "Events"); routes in `routers/api/v1/api.go`
- [X] T041 [US1] Implement `GET /orgs/{org}/audit-log` and `GET /orgs/{org}/audit-log/export` in `routers/api/v1/org/audit.go` on the organization slice, answering 403 for any `scope_type` other than `organization` (own id) or `repository`; routes in `routers/api/v1/api.go`
- [X] T042 [US1] Add swagger annotations and responses for the event endpoints in `routers/api/v1/swagger/audit.go`, then run `make generate-swagger` to update `templates/swagger/v1_json.tmpl`
- [X] T043 [US1] Integration tests in `tests/integration/audit_compliance_test.go`: access matrix for web and API list and export (site admin, org owner, other organization's owner, member, anonymous, public-only token, token without the scope category), including the `scope_type=system` and other-organization requests of acceptance scenario 3 returning no event data; combined filters; and extend `TestAdminAuditLogExport` in `tests/integration/admin_audit_test.go` to assert the NDJSON export and its export event

**Checkpoint**: US2 + US1 together are the MVP: a complete, redacted, correctly scoped, queryable and exportable record.

---

## Phase 5: User Story 3 - Stream audit events to the company SIEM (Priority: P2)

**Goal**: A site destination receives every sealed event in order, as NDJSON over HTTPS or RFC 5424 over TLS, with retries, visible health and no leaked credential or remote content.

**Independent Test**: Configure a test receiver as the site destination, act, and see each event arrive; stop the receiver, act, restart it, and see the missed events arrive in order (quickstart.md Scenario 3).

### Implementation for User Story 3

- [X] T044 [P] [US3] Create the destination model in `models/audit/stream_destination.go` per data-model.md `StreamDestination.owner_id`, `StreamDestination.type`, `StreamDestination.address`, `StreamDestination.credential_encrypted`, `StreamDestination.is_enabled`, `StreamDestination.cursor_seq`, `StreamDestination.retire_at_seq`, `StreamDestination.status`, `StreamDestination.failure_category`, `StreamDestination.consecutive_failures`, `StreamDestination.last_success_unix`, `StreamDestination.last_attempt_unix`, `StreamDestination.next_attempt_unix`, `StreamDestination.lost_count`; add the conditional cursor advance, health updates, the query "sealed events after `cursor_seq` in the slice" (through the mandatory `Slice`) and the backlog count of data-model.md §5 Rules; no column or function stores anything received from the remote host
- [X] T045 [P] [US3] Add the RFC 5424 encoder with RFC 5425 octet-counted framing from contracts/event-format.md "Syslog" to `services/audit/format.go`, carrying the same event object as `MSG`; unit tests in `services/audit/format_test.go` with line breaks, quotes and control characters proving one message per event (FR-050, FR-051)
- [X] T046 [P] [US3] Implement outbound transports in `services/audit/stream/transport.go` on `egress.NewSecurityPolicy("audit stream")` (R13): HTTPS client from `policy.NewHTTPTransport()` that never follows redirects, TLS syslog dialer from `policy.NewDialContext()` that never uses an HTTP proxy, TLS 1.2 minimum with verification always on, bounded discard of response bodies, and the mapping of errors to the fixed values of data-model.md `StreamDestination.failure_category` (FR-038–FR-040, FR-044)
- [X] T047 [US3] Implement destination management in `services/audit/stream/destination.go`: save-time validation of data-model.md `StreamDestination.type` and `StreamDestination.address` plus `policy.CheckHostIPs` before any connection; credential handling per data-model.md `StreamDestination.credential_encrypted` (set or cleared, never read back, HTTPS only); at most one active row per data-model.md `StreamDestination.owner_id`; new destinations start with `StreamDestination.cursor_seq` at the chain head (FR-047); change and delete record the `…:audit:stream:*` event with the address and never the credential, then retire the old row through `StreamDestination.retire_at_seq` (R12, FR-046)
- [X] T048 [US3] Implement the delivery loop in `services/audit/stream/deliver.go` (R12): wake on sealing and a 5-second tick, per-destination `globallock` `audit-stream-<id>`, batches of at most 500 events or `1024 * 1024` bytes with the request of contracts/event-format.md "HTTPS delivery request", cursor advanced only after acceptance, exponential backoff from 10 seconds to 5 minutes driven by data-model.md `StreamDestination.consecutive_failures`, bounded-rate catch-up, and draining then deleting retiring rows after at most three attempts (FR-042, FR-043, FR-048)
- [X] T049 [US3] Implement health in `services/audit/stream/health.go`: 5-minute probe (DNS, policy check, TCP connect, TLS handshake only) for destinations without a recent success, the data-model.md `StreamDestination.status` transitions, and an admin notice plus on-page notice when a site destination has been unhealthy for more than an hour or has lost events (FR-044, FR-045)
- [X] T050 [US3] Start the delivery loop and health probe from the service init in `services/audit/compliance.go` (called from `routers/init.go`)
- [X] T051 [P] [US3] Add `AuditStreamDestination`, `CreateAuditStreamDestinationOption` and `EditAuditStreamDestinationOption` (with `has_credential`, never the credential) to `modules/structs/audit.go` and the conversion, including `backlog`, to `services/convert/audit.go`
- [X] T052 [US3] Implement `GET` / `POST` / `PATCH` / `DELETE /admin/audit-log/stream` with the status codes of contracts/rest-api.md "Stream destination" in `routers/api/v1/admin/audit.go`, routes in `routers/api/v1/api.go`, swagger in `routers/api/v1/swagger/audit.go` and `routers/api/v1/swagger/options.go`
- [X] T053 [US3] Site destination page `GET`/`POST /-/admin/audit/stream` and `POST …/stream/delete` showing status, last success, backlog, failure category and lost count with a write-only credential field: handlers in `routers/web/admin/audit.go`, form in `services/forms/admin.go`, template `templates/admin/audit/stream.tmpl`, routes in `routers/web/web.go`, strings in `options/locale/locale_en-US.json`
- [X] T054 [US3] Unit tests in `services/audit/stream/deliver_test.go` and `services/audit/stream/transport_test.go` against local TLS test receivers: delivery order, batch limits, backoff and unchanged cursor on failure, catch-up, retiring destination receiving its own change event, a 3xx answer failing as `redirected` without a second request, failure-category mapping, and the credential absent from status, events and logs
- [X] T055 [US3] Integration test in `tests/integration/audit_compliance_test.go`: the site stream endpoints and page are refused to everyone but site admins, reject `http://` and `syslog://` addresses and addresses with user information, never return the credential, and record `system:audit:stream:add` / `:update` / `:remove` without it

**Checkpoint**: Site streaming works end to end over both formats (quickstart.md Scenario 3).

---

## Phase 6: User Story 4 - An organization streams its own events, safely (Priority: P2)

**Goal**: An organization owner configures a destination that receives only that organization's events and is bound by the same outbound safeguards as the site destination.

**Independent Test**: As an organization owner, configure a destination on an allowed host and receive only that organization's events; destinations pointing at loopback, private, link-local/metadata addresses, or names that resolve or redirect to them, are refused with no connection made (quickstart.md Scenario 4).

**Depends on**: US3 (model, transports, delivery, health). It must not ship without those safeguards (plan.md build order 6).

### Implementation for User Story 4

- [X] T056 [US4] Deliver organization slices in `services/audit/stream/deliver.go`: an organization destination (data-model.md `StreamDestination.owner_id` ≠ 0) receives only events whose data-model.md `AuditEvent.owner_id` is that organization, its `StreamDestination.cursor_seq` moves past events outside its slice, and site and organization destinations are independent and additive (FR-036, FR-037)
- [X] T057 [US4] Implement `GET` / `POST` / `PATCH` / `DELETE /orgs/{org}/audit-log/stream` in `routers/api/v1/org/audit.go` using the same service and validation as the site destination, recording `organization:audit:stream:*` so the changes are visible to site admins (FR-046); routes in `routers/api/v1/api.go`, swagger in `routers/api/v1/swagger/audit.go`
- [X] T058 [US4] Organization destination page `GET`/`POST /org/{org}/settings/audit_stream` and `POST …/audit_stream/delete` in the owner-only group: handlers in `routers/web/org/setting/audit.go`, form in `services/forms/org.go`, template `templates/org/settings/audit_stream.tmpl`, entry in `templates/org/settings/navbar.tmpl`, routes in `routers/web/web.go` (not routed when compliance mode is off), strings in `options/locale/locale_en-US.json`; show only the failure category and the "not allowed" message, and a notice when the destination has been unhealthy for more than an hour or has lost events
- [X] T059 [US4] Remove the destination with its organization in `services/org/org.go` (`DeleteOrganization`): record `organization:audit:stream:remove` and, when events were undelivered, `organization:audit:stream:lost` with the count (R12, edge case "Organization deleted")
- [X] T060 [US4] Unit tests in `services/audit/stream/destination_test.go` and `services/audit/stream/transport_test.go` for SC-008 under the default policy: loopback, private and link-local/metadata addresses denied at save with no connection attempted; a name that re-resolves to a disallowed address (stub resolver) denied at dial and marked `blocked_by_policy`; and slice delivery where the organization destination receives only its own events while the site destination receives all
- [X] T061 [US4] Integration test in `tests/integration/audit_compliance_test.go`: the organization stream endpoints and page are refused to members, other organizations' owners, anonymous users and tokens without the organization scope category; a disallowed address answers 422 "destination not allowed"

**Checkpoint**: Organization streaming is isolated to its slice and cannot reach disallowed addresses.

---

## Phase 7: User Story 5 - Retain events for a defined period and preserve them under legal hold (Priority: P2)

**Goal**: Site admins set retention with a file-only minimum and a waiting period on reductions, place and lift legal holds, and a criteria-free cleanup removes only expired un-held events and records itself.

**Independent Test**: Set a retention period, age test events past it, place a hold covering some, run cleanup, and verify only un-held expired events are removed, the removal is recorded, and retention below the minimum is refused (quickstart.md Scenario 5).

### Implementation for User Story 5

- [X] T062 [P] [US5] Create the hold model in `models/audit/legal_hold.go` per data-model.md `LegalHold.org_id`, `LegalHold.org_name`, `LegalHold.user_id`, `LegalHold.user_name`, `LegalHold.from_unix`, `LegalHold.to_unix`, `LegalHold.reason`, `LegalHold.created_by_id`, `LegalHold.created_by_name`, `LegalHold.created_unix`, `LegalHold.lifted_by_id`, `LegalHold.lifted_by_name`, `LegalHold.lift_reason`, `LegalHold.lifted_unix`, with list/get/insert/lift functions (no edit, no delete) and the builder that turns active holds into one `NOT (h1 OR h2 …)` condition using the matching rules of R9
- [X] T063 [US5] Implement the criteria-free removal in `models/audit/cleanup.go` (R7): oldest first, in batches, only rows older than a cutoff that match no active hold; in the same transaction record removed sequences per data-model.md `ChainGap.from_seq` / `ChainGap.to_seq` in `models/audit/chain.go`, merging adjacent rows, and compute the gap digest defined in data-model.md §3 Rules; the function accepts no actor, action or organization criteria (FR-029)
- [X] T064 [P] [US5] Implement the policy in `services/audit/retention.go` per data-model.md `RetentionPolicy.days`, `RetentionPolicy.pending.days`, `RetentionPolicy.pending.requested_by`, `RetentionPolicy.pending.requested_at`, `RetentionPolicy.pending.effective_at` (stored under `AppState.audit-retention-policy`): get, lengthen, schedule a reduction, cancel, promote, effective period; record `system:audit:retention:update` / `:pending` / `:cancel` (FR-023, FR-024, FR-028, R8)
- [X] T065 [US5] Implement the cleanup run in `services/audit/retention.go`: promote a due pending reduction, compute the cutoff from the effective period, add to data-model.md `StreamDestination.lost_count` and record `system:audit:stream:lost` / `organization:audit:stream:lost` for events beyond a destination's `StreamDestination.cursor_seq` before removing them (R12, FR-045), call the removal of T063, and when at least one event was removed record `system:audit:cleanup` with the context of data-model.md `CleanupRecord.removed_count`, `CleanupRecord.removed_from`, `CleanupRecord.removed_until`, `CleanupRecord.cutoff`, `CleanupRecord.retention_days`, `CleanupRecord.max_removed_seq`, `CleanupRecord.gaps_digest`, `CleanupRecord.gaps_count`, `CleanupRecord.held_count`
- [X] T066 [P] [US5] Implement place and lift in `services/audit/hold.go` enforcing data-model.md §6 Rules (at least one criterion, `LegalHold.from_unix` ≤ `LegalHold.to_unix`, `LegalHold.reason` and `LegalHold.lift_reason` required) and recording `system:audit:hold:add` / `:lift` with scope and reason (FR-025–FR-028)
- [X] T067 [US5] In compliance mode make the `delete_old_audit_events` task in `services/cron/tasks_extended.go` always register, ignore `OLDER_THAN` and call the cleanup run of T065; keep `audit_model.DeleteOldEvents` and `RETENTION_DAYS` for compliance mode off (R7, R8)
- [X] T068 [P] [US5] Add `AuditRetentionPolicy`, `EditAuditRetentionOption`, `AuditLegalHold`, `CreateAuditLegalHoldOption` and `LiftAuditLegalHoldOption` to `modules/structs/audit.go` and their conversions to `services/convert/audit.go`
- [X] T069 [US5] Implement the retention endpoints (`GET`, `PATCH /admin/audit-log/retention`, `DELETE /admin/audit-log/retention/pending`) and the hold endpoints (`GET`, `POST /admin/audit-log/holds`, `GET /admin/audit-log/holds/{id}`, `POST /admin/audit-log/holds/{id}/lift`) with the status codes of contracts/rest-api.md in `routers/api/v1/admin/audit.go`; routes in `routers/api/v1/api.go`, swagger in `routers/api/v1/swagger/audit.go` and `routers/api/v1/swagger/options.go`; no organization route (FR-030)
- [X] T070 [US5] Retention page `GET`/`POST /-/admin/audit/retention` and `POST …/retention/cancel` showing the period, the minimum and any pending reduction to all site admins: handlers in `routers/web/admin/audit.go`, form in `services/forms/admin.go`, template `templates/admin/audit/retention.tmpl`, routes in `routers/web/web.go`, strings in `options/locale/locale_en-US.json`
- [X] T071 [US5] Holds page `GET`/`POST /-/admin/audit/holds` and `POST …/holds/{id}/lift` listing active and lifted holds: handlers in `routers/web/admin/audit.go`, forms in `services/forms/admin.go`, template `templates/admin/audit/holds.tmpl`, routes in `routers/web/web.go`, strings in `options/locale/locale_en-US.json`
- [X] T072 [US5] Unit tests: `models/audit/cleanup_test.go` (only expired un-held rows removed, overlapping holds, gap merge and digest) and `services/audit/retention_test.go` (below-minimum rejected, lengthen clears pending, shorten only sets pending, promotion after `effective_at`, raised file minimum wins, hold matching by organization / user as actor, impersonator or target / time range, lost-count accounting, no cleanup event when nothing was removed)
- [X] T073 [US5] Integration tests in `tests/integration/audit_compliance_test.go`: `PATCH` retention below the minimum → 422; shorter period → pending, then cancel; hold without criteria or reason → 422; place and lift recorded and the lifted hold still listed; every retention and hold route refused to organization owners

**Checkpoint**: Retention and holds work and cannot be used to erase recent activity quickly or quietly (quickstart.md Scenario 5).

---

## Phase 8: User Story 6 - Prove the log has not been altered (Priority: P3)

**Goal**: A site admin verifies the chain on demand and gets either "intact" with the covered range or the first position where the record is broken; recorded cleanups are not reported as tampering.

**Independent Test**: Record events, verify and get a clean result; then edit one event, delete another and insert a third directly in the store, and verify each manipulation is reported with its position (quickstart.md Scenario 6).

### Implementation for User Story 6

- [X] T074 [US6] Implement the verifier in `services/audit/verify.go` (R18): walk sealed events in `chain_seq` order in batches, recompute each hash with the canonical form of T012, check data-model.md `AuditEvent.chain_prev_hash`, accept a sequence gap only when it equals a data-model.md `ChainGap.from_seq` / `ChainGap.to_seq` row and the gap table matches data-model.md `CleanupRecord.gaps_digest` of the newest sealed cleanup event (R7), report unsealed compliance-era events older than the sealing window, and return covered range, data-model.md `ChainState.coverage_start_seq`, compliance off/on coverage gaps from the transition events, cleanup count and the first break with its kind (contracts/rest-api.md "Verification")
- [X] T075 [US6] Unit tests in `services/audit/verify_test.go`: intact; altered; missing; inserted/reordered; unsealed; recorded cleanup accepted; gap-table tampering detected; compliance-off period reported as a coverage gap (SC-004)
- [X] T076 [US6] Add the background run to `services/audit/verify.go`: one run at a time, state and last result stored per data-model.md `AppState.audit-last-verification`, and `system:audit:verify` recorded with result, range and first break when a run finishes (FR-035)
- [X] T077 [P] [US6] Add `gitea admin audit verify [--json]` to `cmd/admin_audit.go`: runs to completion, records the run, exits 0 when intact and 1 when broken (contracts/configuration-and-surfaces.md "Command line")
- [X] T078 [US6] Implement `POST /admin/audit-log/verify` (202, 409 while running) and `GET /admin/audit-log/verify` with the `AuditVerification` struct in `modules/structs/audit.go`, conversion in `services/convert/audit.go`, handlers in `routers/api/v1/admin/audit.go`, routes in `routers/api/v1/api.go`, swagger in `routers/api/v1/swagger/audit.go`
- [X] T079 [US6] Verification page `GET`/`POST /-/admin/audit/verify` showing the last result and starting a run: handlers in `routers/web/admin/audit.go`, template `templates/admin/audit/verify.tmpl`, routes in `routers/web/web.go`, strings in `options/locale/locale_en-US.json`
- [X] T080 [US6] Integration test in `tests/integration/audit_compliance_test.go`: the verify endpoints are site-admin only, a started run finishes `intact` and leaves a `system:audit:verify` event, and exported events carry `integrity.seq` / `integrity.hash` equal to the stored values (FR-034)

**Checkpoint**: All user stories are functional; the log is verifiable (quickstart.md Scenario 6).

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories, documentation and final validation

- [X] T081 Integration test for the switch being off (quickstart.md Scenario 7, FR-001) in `tests/integration/audit_compliance_test.go`: every new web page and API endpoint answers 404 and the existing audit views and export behave as before
- [X] T082 [P] Confirm FR-008 by review of `models/audit/`, `routers/web/web.go`, `routers/api/v1/api.go` and `cmd/admin_audit.go`: no function, route or command edits or individually deletes an event; the only writers are insert, the sealer and the cleanup
- [X] T083 [P] Extend `models/audit/audit_event_benchmark_test.go` with slice + time range + actor + action + target queries and the keyset export to check the indexes of R19 against SC-009
- [X] T084 Run `make generate-swagger` and `make swagger-check`; commit the regenerated `templates/swagger/v1_json.tmpl`
- [X] T085 [P] Prepare the companion change for the documentation repository named in `docs/development.md`: configuration cheat sheet entries for the two options, the event format and field names of contracts/event-format.md, the action catalogue from `gitea admin audit actions`, written user-facing and concisely
- [X] T086 Run `make fmt`, `make lint-go` and `make lint-templates` and fix what they report in the changed files
- [X] T087 Run `go test ./models/audit/ ./services/audit/... ./modules/setting/`, `make test-integration#TestAuditCompliance`, `make test-integration#TestAdminAuditLogExport` and `make test-migration`; keep each integration test under two seconds
- [X] T088 Walk through quickstart.md Scenarios 1–7 on a development instance built from `custom/conf/app.ini` as described there and fix any deviation

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **US2 (Phase 3)**: Depends on Foundational
- **US1 (Phase 4)**: Depends on Foundational; releasable only together with US2 (unredacted events must not be served)
- **US3 (Phase 5)**: Depends on Foundational (sealer, event format)
- **US4 (Phase 6)**: Depends on US3
- **US5 (Phase 7)**: Depends on Foundational; its lost-to-retention accounting (part of T065) depends on US3's destination model
- **US6 (Phase 8)**: Depends on Foundational; acceptance scenario 4 (recorded cleanup) depends on US5
- **Polish (Phase 9)**: Depends on all stories

### User Story Dependencies

```text
Setup → Foundational ─┬─ US2 (P1) ──┐
                      ├─ US1 (P1) ──┴─ MVP
                      ├─ US3 (P2) ── US4 (P2)
                      ├─ US5 (P2)   (lost accounting needs US3)
                      └─ US6 (P3)   (cleanup scenario needs US5)
```

### Within Each User Story

- Models before services, services before endpoints and pages, tests last within the story
- Tasks touching `routers/web/web.go`, `routers/api/v1/api.go`, `routers/web/admin/audit.go`, `routers/api/v1/admin/audit.go`, `modules/structs/audit.go`, `services/convert/audit.go`, `models/audit/action.go`, `options/locale/locale_en-US.json` or `tests/integration/audit_compliance_test.go` share files across stories: run them sequentially even when the stories are worked in parallel

### Parallel Opportunities

- Phase 1: T003 alongside T002
- Phase 2: T005, T006 alongside T004; T010 alongside T008/T009
- US2: T016 and T018 alongside T017; T025 alongside the call-site work
- US1: T034 and T039 alongside T033
- US3: T044, T045, T046 together; T051 alongside T047–T049
- US5: T062, T064, T066, T068 together
- US6: T077 alongside T076
- After Foundational, US2, US1, US3 and US5 can be staffed in parallel, subject to the shared files above

---

## Parallel Example: User Story 3

```bash
# Model, wire format and transports touch different files:
Task: "T044 Create the destination model in models/audit/stream_destination.go"
Task: "T045 Add the RFC 5424 encoder to services/audit/format.go"
Task: "T046 Implement outbound transports in services/audit/stream/transport.go"
```

## Parallel Example: User Story 5

```bash
Task: "T062 Create the hold model in models/audit/legal_hold.go"
Task: "T064 Implement the policy in services/audit/retention.go"
Task: "T066 Implement place and lift in services/audit/hold.go"
Task: "T068 Add retention and hold structs to modules/structs/audit.go"
```

---

## Implementation Strategy

### MVP First (both P1 stories)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: US2, then Phase 4: US1
4. **STOP and VALIDATE**: quickstart.md Scenarios 1 and 2, plus T081's switch-off check
5. The MVP is US2 + US1 together; US1 alone would expose unredacted events

### Incremental Delivery

1. Setup + Foundational → events attributed and sealed
2. US2 + US1 → complete, redacted, scoped query and export (MVP)
3. US3 → site streaming; US4 → organization streaming (never without US3's safeguards)
4. US5 → retention and holds
5. US6 → verification
6. Polish → switch-off regression, swagger, documentation change, quickstart

The feature stays off by default throughout; SC-011 (security review) gates leaving that state.

### Parallel Team Strategy

After Foundational: one developer on US2 → US1, one on US3 → US4, one on US5 → US6, coordinating on the shared files listed above.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Follow `AGENTS.md`: run `make fmt` after Go edits and lint what changed; almost no comments; function-name prefixes in wrapped errors; sizes as multiplications
- Add no code for edge cases beyond those listed in spec.md "Edge Cases"
- Commit after each task or logical group, using Conventional Commits
