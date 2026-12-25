---

description: "Task list for Live Co-edit (real-time collaborative editing & offline sync)"
---

# Tasks: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Input**: Design documents from `/specs/001-live-coedit/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md → "Test strategy" states that every phase ships with its tests, and the repository rules (`AGENTS.md`) require unit tests for every feature. Within each story, write the tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story so each story can be implemented, tested and shipped on its own behind `FEATURE_COEDIT` / `FEATURE_COEDIT_PHASE`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US7)
- Exact file paths are given in each description

## Path Conventions

Monorepo paths from the repository root, per plan.md → "Project Structure":

- API (Django): `apps/api/plane/…`, tests in `apps/api/plane/tests/{contract/app,unit}/`
- Realtime server: `apps/live/src/…`, tests in `apps/live/tests/…`
- Editor package: `packages/editor/src/…`, tests in `__tests__/` beside the code
- Web app: `apps/web/…` (no test runner; testable client logic goes in `packages/editor`)
- Shared: `packages/types/src/`, `packages/constants/src/`, `packages/i18n/src/locales/`

Rules that apply to every task (from `AGENTS.md`): new `.py` / `.ts` / `.tsx` files carry the `COPYRIGHT.txt` header; internal deps use `workspace:*`, external deps use `catalog:`; locale changes go through the `translate` skill and keep all locales in key-sync with `en`.

## Decisions taken while generating these tasks

Nobody was available to answer questions; these choices were made and can be revisited:

- **Tests are generated** (see "Tests" above), named after the files listed in plan.md → "Test strategy".
- **All durable schema changes land in one migration in the Foundational phase**, because data-model.md requires a single migration in the `db` app. The stories that use each model still own its behaviour.
- **The internal store route is implemented once, in US1, with its full contract** (including the optional `version` object), so US3 (`pre_resync`) and US5 (interval/idle/restore) do not depend on each other.
- **Workspace co-edit config and the audit list endpoint are Foundational** (contracts mark them phase 1, but every story's client code and audit writes need them).
- **No public "download this page" route, no published-page visitor view and no mobile client** are built (plan.md → "Known gaps", research.md §15). Only the "nothing leaks" side is implemented and tested (unauthenticated sockets: T037, T057; public resolver principal: T076, T079; no unrestricted export mode: T106, T118, T121).
- **The export image rule (research.md §3 and §12) is the first US6 work item (T105, T113–T115) and applies with the flag off**; it can be cherry-picked ahead of everything else.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration, shared constants/types and dependency changes that every later phase reads

- [X] T001 Add the API settings listed as "Read by: api" in data-model.md → "Configuration" (`FEATURE_COEDIT`, `FEATURE_COEDIT_WORKSPACES`, `FEATURE_COEDIT_PHASE`, `COEDIT_EXPORT_TEMPLATES`, `PAGE_VERSION_RETENTION_DAYS` clamped to its minimum, `COEDIT_AUDIT_RETENTION_DAYS`, the four `COEDIT_EXPORT_*` limits, `COEDIT_EMBED_MAX_DEPTH`, `COEDIT_EMBED_MAX_SOURCES`, `LIVE_SERVER_SECRET_KEY`) to `apps/api/plane/settings/common.py`, env-backed with the documented defaults
- [X] T002 [P] Add the settings listed as "Read by: live" in data-model.md → "Configuration" to the zod env schema in `apps/live/src/env.ts`, enforcing the documented caps/floors (`COEDIT_ACCESS_RECHECK_SECONDS` ≤ 45, `COEDIT_MAX_PARTICIPANTS` ≥ 25, `COEDIT_VERSION_INTERVAL_SECONDS` ≤ 600)
- [X] T003 [P] Document the new variables (with defaults, and the requirement that `LIVE_SERVER_SECRET_KEY` be a real, identical value in both services) in `apps/api/.env.example` and `apps/live/.env.example`
- [X] T004 [P] Create `packages/constants/src/coedit.ts` (close codes 4008–4013, session `reason` codes, `limit` codes, stateless message type names, phase numbers 1–7 per research.md §3) from contracts/live-websocket.md and export it from `packages/constants/src/index.ts`
- [X] T005 [P] Create `packages/types/src/coedit.ts` (co-edit config, live-access additions, presence payload, embed ref/result, version additions, export template, audit event, catch-up response — shapes from contracts/api-rest.md, contracts/live-websocket.md and contracts/live-http.md) and export it from `packages/types/src/index.ts`
- [X] T006 [P] Add `@tiptap/extension-collaboration-caret` (matching the catalog's TipTap 3.31.x) to the catalog in `pnpm-workspace.yaml` and as a `catalog:` dependency in `packages/editor/package.json`; run `pnpm install`
- [X] T007 Confirm the four Hocuspocus 3.4.4 assumptions in research.md §16 with a probe test in `apps/live/tests/integration/hocuspocus-coedit-assumptions.test.ts` (pre-apply message hook can reject; `connection.readOnly` can change on an open connection; awareness can be rewritten before relay; server-side direct connection works); for any that fails, note the listed fallback in research.md §16 so later tasks use it

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Plan phase 0 — flag, access function, service channel, audit, events, shared live/web plumbing (FR-056 – FR-059). No user-visible effect.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation

- [X] T008 [P] Unit tests for `coedit_enabled` and `workspace_has_entitlement` (flag off, slug allow-list, cumulative phases, entitlement setting) in `apps/api/plane/tests/unit/utils/test_coedit_flags.py`
- [X] T009 [P] Contract tests for the access function and `live-access` in `apps/api/plane/tests/contract/app/test_coedit_access_app.py`: matrix of role × ownership × page access × page state × `guest_view_all_features`; response unchanged with the flag off; identical 404 for no-access and nonexistent page; `user` never contains an email (contracts/api-rest.md §1)
- [X] T010 [P] Contract tests for the internal channel in `apps/api/plane/tests/contract/app/test_coedit_internal_app.py`: missing/bad/expired signature, replayed nonce, unset or placeholder key, session-cookie-only request all get a detail-free 401; audit ingest rejects unknown event types and metadata keys and more than 100 events (contracts/internal-service.md)
- [X] T011 [P] Unit tests for audit recording (per-type metadata allow-list, no content keys accepted, address reduced to scheme + host) and for event publishing after commit in `apps/api/plane/tests/unit/utils/test_coedit_audit_events.py`
- [X] T012 [P] Contract tests for `GET …/coedit/config/` (`{"enabled": false}` when off) and `GET …/coedit/audit-events/` (admin only, filters, pagination, 404 when off) in `apps/api/plane/tests/contract/app/test_coedit_config_audit_app.py`
- [X] T013 [P] Unit tests for HMAC sign/verify (canonical string, clock window, constant-time compare, placeholder key refused) in `apps/live/tests/lib/internal-auth.test.ts`
- [X] T014 [P] Unit tests for token buckets and Redis sliding windows in `apps/live/tests/lib/rate-limit.test.ts`

### Implementation of the foundation

- [X] T015 [P] Implement `coedit_enabled(workspace, phase)` (the only reader of the flag settings, research.md §3) and `workspace_has_entitlement(workspace, "export_templates")` (research.md §12) in `apps/api/plane/utils/coedit/flags.py` (create the `apps/api/plane/utils/coedit/` package)
- [X] T016 [P] Implement `resolve_page_access(user, workspace_slug, page_id)` → `none | view | edit` + project id + page state (derived states per data-model.md → "Page") and `can_view_work_item(user, issue)` (extracted from the work-item detail view's existing predicate) in `apps/api/plane/utils/coedit/access.py` per research.md §4
- [X] T017 [P] Implement HMAC request signing/verification (headers, canonical string, 60 s window, Redis nonce guard `coedit:nonce:{nonce}`, placeholder keys refused) and a DRF authentication/permission class for internal routes in `apps/api/plane/utils/coedit/signing.py` per contracts/internal-service.md → "Request authentication"
- [X] T018 Add the durable schema to `apps/api/plane/db/models/page.py` exactly as defined in data-model.md: extend `PageVersion` with `PageVersion.kind`, `PageVersion.contributor_ids`, `PageVersion.state_hash`, `PageVersion.restored_from` and the `(page, -last_saved_at)` index; add `PageExportTemplate` with `PageExportTemplate.workspace`, `PageExportTemplate.name` (with its per-workspace uniqueness among non-deleted rows), `PageExportTemplate.definition`, `PageExportTemplate.schema_version`; add append-only `CoeditAuditEvent` with `CoeditAuditEvent.workspace`, `CoeditAuditEvent.page`, `CoeditAuditEvent.actor`, `CoeditAuditEvent.event_type`, `CoeditAuditEvent.metadata`, `CoeditAuditEvent.source`, `CoeditAuditEvent.created_at` and its two indexes; export the new models from `apps/api/plane/db/models/__init__.py`
- [X] T019 Generate the single migration with `uv run python manage.py makemigrations db -n coedit` (creates `apps/api/plane/db/migrations/0126_coedit.py` and rewrites `apps/api/migrations_lockfile.txt`; commit both, never hand-edit the lockfile) (depends on T018)
- [X] T020 Implement `record_event(...)` in `apps/api/plane/utils/coedit/audit.py`, enforcing the `event_type` → allowed `metadata` keys table for `CoeditAuditEvent.event_type` and `CoeditAuditEvent.metadata` in data-model.md and setting `CoeditAuditEvent.source` (depends on T018)
- [X] T021 [P] Implement after-commit publishing of `access_changed`, `page_state_changed`, `sign_in_ended` and `entity_changed` to Redis channel `coedit:events` in `apps/api/plane/utils/coedit/events.py` (shapes in contracts/internal-service.md → "api → live events")
- [X] T022 Create `apps/api/plane/db/signals.py` emitting the events in the contracts/internal-service.md "Emitted when" table (project/workspace membership, page access/owner/lock/delete, project–page link, `guest_view_all_features`, account deactivation) and wire it in `ready()` of `apps/api/plane/db/apps.py` (depends on T021)
- [X] T023 Add the explicit event calls where code bypasses model signals: `page_state_changed` after the raw-SQL archive/unarchive (`unarchive_archive_page_and_descendants`) and lock/unlock in `apps/api/plane/app/views/page/base.py`, and `sign_in_ended` in `apps/api/plane/authentication/views/app/signout.py` (depends on T021)
- [X] T024 Refactor `PageLiveAccessEndpoint` in `apps/api/plane/app/views/page/live.py` to call `resolve_page_access`, keep existing fields unchanged, add `coedit`, `access`, `page_state`, `user` per contracts/api-rest.md §1, read the primary database and record the decision-time histogram for SC-011 (depends on T015, T016)
- [X] T025 Create `apps/api/plane/app/views/internal/coedit.py` with the HMAC-only `POST audit-events/` ingest (≤ 100 events, validated through `record_event`), create `apps/api/plane/app/urls/internal.py` mounting it under `/api/internal/coedit/`, and include it from `apps/api/plane/urls.py` (depends on T017, T020)
- [X] T026 Create `apps/api/plane/app/views/page/coedit.py` with `GET /api/workspaces/{slug}/coedit/config/` (contracts/api-rest.md §2) and the admin-only, cursor-paginated `GET /api/workspaces/{slug}/coedit/audit-events/` (§8), plus a shared mixin that returns 404 when `coedit_enabled(workspace, phase)` is false; add an audit serializer to `apps/api/plane/app/serializers/page.py`; register both routes in `apps/api/plane/app/urls/page.py` (depends on T015, T020)
- [X] T027 [P] Implement Redis-backed sliding-window and concurrency limit helpers (export per user/workspace, resolver per user, restore per user; `coedit:`-namespaced keys per data-model.md → "Ephemeral state") in `apps/api/plane/utils/coedit/limits.py`
- [X] T028 [P] Exclude `/api/internal/*` and `/live/internal/*` from the public listener in `apps/proxy/Caddyfile.ce` and `apps/proxy/Caddyfile.aio.ce` (FR-059)
- [X] T029 [P] Implement HMAC sign (outbound) and verify (inbound Express middleware, Redis nonce guard) in `apps/live/src/lib/internal-auth.ts`, and log a clear start-up error from `apps/live/src/start.ts` when `LIVE_SERVER_SECRET_KEY` is unset or a shipped placeholder
- [X] T030 [P] Implement per-connection token buckets (burst ×3) and Redis sliding windows in `apps/live/src/lib/rate-limit.ts`
- [X] T031 [P] Extend `apps/live/src/types/index.ts` with the co-edit connection context (the "Live session" shape in data-model.md → "Ephemeral state"), close codes and server/client stateless message types from contracts/live-websocket.md, re-using `packages/constants/src/coedit.ts`
- [X] T032 Implement the internal-channel client (`getPageState`, `putPageState`, `getVersion`, batched `reportAuditEvents` with per-minute collapsing of identical refusals) in `apps/live/src/services/coedit-api.service.ts` (depends on T029)
- [X] T033 Extend `apps/live/src/lib/auth.ts` to keep `access`, `page_state`, the server-side `user` (id, display name, avatar only), `coedit {enabled, phase}`, session cookie and `verifiedAt` in the connection context from the extended `live-access` response; behaviour with `coedit.enabled` false stays exactly as today (depends on T031)
- [X] T034 [P] Add co-edit config fetching to the web app: `apps/web/services/page/coedit.service.ts` (exported from `apps/web/services/page/index.ts`) and a workspace-scoped config store in `apps/web/store/pages/coedit-config.store.ts` registered in the root store
- [X] T035 Extend `apps/web/hooks/use-editor-flagging.ts` to derive enabled editor capabilities from the co-edit config and phase (nothing enabled when `enabled` is false) (depends on T034)

**Checkpoint**: Foundation ready — with the flag off nothing changes; with it on, `live-access` returns the extended fields and the internal channel accepts only signed requests

---

## Phase 3: User Story 1 - Edit a page together in real time (Priority: P1) 🎯 MVP

**Goal**: Multi-writer editing where access follows the user: server-enforced view-only, re-verification within 60 s, input/size/participant limits, durable and attributed storage (FR-001 – FR-013)

**Independent Test**: quickstart.md → Scenario 1 — two editors and one viewer converge on identical content, the viewer cannot alter it, a non-member gets nothing, access/state changes reach open sessions within 60 s, and flag off behaves as today

### Tests for User Story 1

> **Write these tests FIRST, ensure they FAIL before implementation**

- [X] T036 [P] [US1] Contract tests for internal `GET`/`PUT pages/{page_id}/state/` in `apps/api/plane/tests/contract/app/test_coedit_internal_state_app.py`: load shape, 404 when gone, store sets `updated_by` to the most recent contributor, unknown contributor ids dropped, 409 on deleted page, 413 over size, optional `version` written under row lock and skipped on equal hash
- [X] T037 [P] [US1] Re-verification tests in `apps/live/tests/extensions/access-guard.test.ts`: downgrade, revoke, sign-out, deactivation, lock/archive/delete each applied within the bound; upgrade works; API outage ⇒ read-only at 45 s then closed at 55 s; unauthenticated socket refused with no content
- [X] T038 [P] [US1] Wire-level read-only test in `apps/live/tests/integration/read-only.test.ts`: a raw client on a view session sends update frames; the document and other clients are unchanged; a second document name on the same socket without access is refused (FR-009, FR-013)
- [X] T039 [P] [US1] Limit tests in `apps/live/tests/extensions/message-guard.test.ts`: oversized, malformed and flooding frames dropped; offender closed with 4008 after 3 violations in 60 s; others undisturbed; growth refused at the size limit with a `limit` notice while deletions are accepted
- [X] T040 [P] [US1] Participant-limit tests in `apps/live/tests/extensions/participants.test.ts`: join over the limit closed with 4009; heartbeat expiry frees slots; count shared across instances
- [X] T041 [P] [US1] Durability test in `apps/live/tests/integration/durability.test.ts`: instance killed before store; another instance loads with all accepted updates; log trimmed after a successful store
- [X] T042 [P] [US1] Store/attribution tests in `apps/live/tests/extensions/database.test.ts`: with co-edit on, load/store use the internal channel and send the contributor set from authenticated connections (authorship inside content ignored); with it off, the requests made are identical to today's (snapshot)
- [X] T043 [P] [US1] Client close-code handling tests (4008–4013 mapped to stop / retry / reconnect-with-backoff / sign-in per contracts/live-websocket.md → "Close codes"; `access_changed` toggles editability) in `packages/editor/src/hooks/__tests__/use-yjs-setup.coedit-session.test.ts`

### Implementation for User Story 1

- [X] T044 [US1] Implement internal `GET pages/{page_id}/state/` and `PUT pages/{page_id}/state/` in `apps/api/plane/app/views/internal/coedit.py` and route them in `apps/api/plane/app/urls/internal.py` per contracts/internal-service.md: transaction with a row lock on the page, 4 MiB/413 check, `description_*` and `updated_by` written, and the optional `version` object creating a `PageVersion` row using `PageVersion.kind`, `PageVersion.contributor_ids`, `PageVersion.state_hash` and `PageVersion.restored_from` as defined in data-model.md (skip when the hash equals the latest version's)
- [X] T045 [US1] Extend `apps/live/src/extensions/database.ts`: when the connection context has co-edit enabled, load and store through `coedit-api.service.ts` instead of a participant's cookie, track the contributor set per document from authenticated connection ids, send it with each store and reset it afterwards; keep the existing path untouched when disabled (depends on T044)
- [X] T046 [P] [US1] Implement the Redis update log (`coedit:wal:{pageId}` per data-model.md → "Update log": append before relay, trim after store, cap, 24 h expiry, replay on load) in `apps/live/src/extensions/durability.ts`
- [X] T047 [P] [US1] Implement `apps/live/src/extensions/access-guard.ts` per research.md §5: sweep every `COEDIT_ACCESS_RECHECK_SECONDS` re-calling `live-access` with each connection's own cookie; apply `edit→view`, `view→edit`, `→none`/signed-out/deactivated/page-deleted transitions (data-model.md → "Session access transitions") with `access_changed` messages and close codes 4010–4013; fail closed at 45 s / 55 s; report `session_ended` and `join_refused` audit events
- [X] T048 [US1] Extend `apps/live/src/extensions/redis.ts` to subscribe to `coedit:events` and hand `access_changed`, `page_state_changed` and `sign_in_ended` to the access guard for immediate re-verification of matching connections (depends on T047)
- [X] T049 [P] [US1] Implement `apps/live/src/extensions/message-guard.ts` per research.md §6: drop document updates and stateless page events from read-only connections before they are applied; decode/validate updates; per-connection buckets from `lib/rate-limit.ts`; strike counting and 4008 close; page-size rule (`COEDIT_MAX_DOC_BYTES`: refuse growth, allow deletions, `limit` notice to sender only); per-document-name authorization on a socket
- [X] T050 [P] [US1] Implement the per-page participant limit (Redis sorted set `coedit:participants:{pageId}` with heartbeats, per data-model.md → "Participant count"; refuse with 4009 and a message) in `apps/live/src/extensions/participants.ts`
- [X] T051 [US1] Set the WebSocket `maxPayload` to `COEDIT_MAX_MESSAGE_BYTES` in `apps/live/src/server.ts`
- [X] T052 [US1] Register durability, access-guard, message-guard and participants in `apps/live/src/extensions/index.ts` and `apps/live/src/hocuspocus.ts` so they are active only for documents whose context has co-edit enabled (depends on T045 – T050)
- [X] T053 [P] [US1] Add the new server → client message types (`access_changed`, `limit`) to `packages/editor/src/constants/document-collaborative-events.ts`
- [X] T054 [US1] Extend `packages/editor/src/hooks/use-yjs-setup.ts` to handle `access_changed` (switch editable state live), `limit` notices and close codes 4008–4013 per contracts/live-websocket.md, surfacing them through the hook's state/callbacks (depends on T053)
- [X] T055 [P] [US1] Add English strings for access-change notices, limit messages and session-ended reasons to `packages/i18n/src/locales/en/page.json` and propagate to every locale with the `translate` skill
- [X] T056 [US1] Show access-change, limit, participant-limit and session-ended notices and switch the editor to view-only live in `apps/web/components/pages/editor/page-root.tsx` and `apps/web/components/pages/editor/editor-body.tsx`, with co-edit session state held in `apps/web/store/pages/page-editor-info.ts`; render today's editor unchanged when the config is disabled (depends on T054, T055)

**Checkpoint**: User Story 1 is fully functional and testable on its own (`FEATURE_COEDIT_PHASE=1`)

---

## Phase 4: User Story 2 - See who else is here (Priority: P2)

**Goal**: Presence with server-written identity, cursors/selections/section, 5-minute recent activity for late joiners, no email, nothing for unauthenticated sockets (FR-014 – FR-019)

**Independent Test**: quickstart.md → Scenario 2 — three member sessions each see the other two (name, avatar, cursor, section); a closed tab disappears within 30 s; no email in any frame

### Tests for User Story 2

- [X] T057 [P] [US2] Presence tests in `apps/live/tests/extensions/presence.test.ts`: forged `user` replaced by the authenticated account; extra keys stripped; no email in any frame; other client ids cannot be set; recent activity ≤ 5 min and never persisted; stale state removed by 25 s; removed immediately on access removal; unauthenticated socket receives nothing
- [X] T058 [P] [US2] Caret extension tests (label and colour come from the server-supplied `user`, never from local options) in `packages/editor/src/extensions/collaboration-caret/__tests__/collaboration-caret.test.ts`

### Implementation for User Story 2

- [X] T059 [US2] Implement `apps/live/src/extensions/presence.ts` per research.md §8 and contracts/live-websocket.md → "Presence payload": rewrite each awareness update (only the connection's bound client ids; keep bounded `cursor` and `section`; overwrite `user` with `{id, name, avatar_url}`), maintain Redis hash `coedit:recent:{pageId}` (data-model.md → "Recent activity"), send `presence_recent` once after join, sweep stale states at 25 s, expose a "remove presence now" call
- [X] T060 [US2] Call the presence removal from `apps/live/src/extensions/access-guard.ts` when a session's access is removed, and register the presence extension (phase ≥ 2 only) in `apps/live/src/extensions/index.ts` and `apps/live/src/hocuspocus.ts` (depends on T059)
- [X] T061 [P] [US2] Create the cursor/selection extension wrapping the TipTap collaboration caret with server-supplied identity in `packages/editor/src/extensions/collaboration-caret/index.ts` (plus its caret/label rendering in `packages/editor/src/extensions/collaboration-caret/caret.ts`)
- [X] T062 [US2] Extend `packages/editor/src/hooks/use-collaborative-editor.ts` to enable the caret extension when flagged, publish only `cursor` and current `section` as local awareness, and expose the participant list and `presence_recent` payload (add `presence_recent` to `packages/editor/src/constants/document-collaborative-events.ts`) (depends on T061)
- [X] T063 [P] [US2] Add presence state (current participants, recently active) to `apps/web/store/pages/page-editor-info.ts`
- [X] T064 [P] [US2] Add English strings for the participants strip and "recently here" to `packages/i18n/src/locales/en/page.json` and propagate to every locale with the `translate` skill
- [X] T065 [US2] Build the participants strip (avatars, names, section, "recently here") in `apps/web/components/pages/editor/header/participants.tsx` using `@makeplane/propel` primitives, mount it in the page editor header, and enable `collaboration-cursor` by flag + phase in `apps/web/hooks/use-editor-flagging.ts` (depends on T062, T063, T064)

**Checkpoint**: User Stories 1 and 2 both work independently

---

## Phase 5: User Story 3 - Edit offline and resync without losing work (Priority: P3)

**Goal**: Per-account offline store, visible unsynced state, exactly-once merge on reconnect, quarantine with a reason when resync is refused, sign-out warning (FR-020 – FR-025)

**Independent Test**: quickstart.md → Scenario 3 — offline and online edits both present after reconnect; refused resync leaves the page untouched and the offline content recoverable; a second account on the device sees none of it

### Tests for User Story 3

- [X] T066 [P] [US3] Offline store tests in `packages/editor/src/hooks/__tests__/use-yjs-setup.offline.test.ts`: store keyed by account and page; second account sees nothing; survives reload; quarantine on reconnect verified as not `edit` or page not editable; duplicate submission applied once; edits of any age accepted
- [X] T067 [P] [US3] Unit tests for the unsynced index, quarantine store and storage-pressure check in `packages/editor/src/helpers/offline/__tests__/offline.test.ts`
- [X] T068 [P] [US3] Resync tests in `apps/live/tests/integration/resync.test.ts`: reconnect handshake from an editor merges and captures one `pre_resync` version (deduplicated, at most one per page per minute); handshake from a view/none session or on a locked/archived/deleted page applies nothing and reports `resync_rejected`

### Implementation for User Story 3

- [X] T069 [P] [US3] Implement the device-local stores defined in data-model.md → "Device-local state" (unsynced index `plane-coedit-meta:{userId}`, quarantine `plane-coedit-quarantine:{userId}:{pageId}:{timestamp}` with reason, never synced) and a storage-pressure check in `packages/editor/src/helpers/offline/unsynced-index.ts`, `packages/editor/src/helpers/offline/quarantine.ts` and `packages/editor/src/helpers/offline/storage-pressure.ts` (the editor package has no `lib/` directory; `helpers/offline/` is used in place of the plan's `lib/offline/`)
- [X] T070 [US3] Extend `packages/editor/src/hooks/use-yjs-setup.ts` per research.md §9: open `y-indexeddb` under `plane-coedit:{userId}:{pageId}` only for the signed-in account; track clean/dirty in the unsynced index; on reconnect, if the verified result is not `edit` on an editable page (or close code 4011/4012), move local content to quarantine, reload server content and expose the reason; keep the page-id-only key when co-edit is off (depends on T069)
- [X] T071 [US3] In `apps/live/src/extensions/database.ts` and `apps/live/src/extensions/message-guard.ts`: before applying changes that arrive in a reconnect handshake from an `edit` session, store with `version.kind = "pre_resync"` (`PageVersion.kind` in data-model.md; at most one per page per minute); when the session is not `edit` or the page is not editable, drop them and report `resync_rejected` with its reason through `coedit-api.service.ts`
- [X] T072 [P] [US3] Add offline state (unsynced pages, quarantined items and reasons, storage warning) to `apps/web/store/pages/page-editor-info.ts`
- [X] T073 [P] [US3] Add English strings for unsynced indicator, quarantine reasons (access removed, view-only, locked, archived, no longer available), storage warning and sign-out warning to `packages/i18n/src/locales/en/page.json` and propagate to every locale with the `translate` skill
- [X] T074 [US3] Add the unsynced indicator, storage-pressure warning and the quarantine banner with reason and copy/download of the unsynced content in `apps/web/components/pages/editor/offline-banners.tsx`, mounted from `apps/web/components/pages/editor/page-root.tsx` (depends on T070, T072, T073)
- [X] T075 [US3] Warn before sign-out when the account has unsynced pages (list them, then discard that account's local stores on confirm) in `apps/web/store/user/index.ts` (`signOut`) and the sign-out entry point `apps/web/components/workspace/sidebar/user-menu-root.tsx` (depends on T069)

**Checkpoint**: User Stories 1–3 work independently

---

## Phase 6: User Story 4 - Embed live content from another page or work item (Priority: P4)

**Goal**: Reference-only embed nodes resolved per recipient by a single resolver at every level, with depth/cycle/count limits and leak-free change notification (FR-026 – FR-033)

**Independent Test**: quickstart.md → Scenario 4 — embed B in A; B's change shows in A within 5 s; a reader without access to B sees only the placeholder and receives nothing about B; cycles and depth > 3 render as links

### Tests for User Story 4

- [X] T076 [P] [US4] Resolver contract tests in `apps/api/plane/tests/contract/app/test_coedit_embeds_app.py`: per-recipient check at every level (a hidden level hides everything below); `unavailable` byte-identical for no access / missing / deleted / archived / other workspace; depth 3, cycle and 100-source limits return `link` (title only if viewable); `not_modified` on matching etag; public principal sees only published sources; 100 refs and 60 req/min limits; 404 when the phase is off
- [X] T077 [P] [US4] Embed-watch tests in `apps/live/tests/extensions/embed-watch.test.ts`: forged, expired or other-user tokens ignored; no `embed_changed` without a valid token; notification within the bound when a page source changes in live or an `entity_changed` event arrives; ≤ 100 tokens per message
- [X] T078 [P] [US4] Editor tests in `packages/editor/src/extensions/page-embed/__tests__/page-embed.test.ts` and `packages/editor/src/helpers/__tests__/embed-resolver.test.ts`: node serializes attributes only (no source content in the document); resolved / unavailable / link states; etag reuse; watch renewal before expiry; switch to placeholder when re-resolve returns `unavailable`

### Implementation for User Story 4

- [X] T079 [US4] Implement `resolve_embeds(principal, workspace, refs)` in `apps/api/plane/utils/coedit/embeds.py` per research.md §10 and contracts/api-rest.md §3: user and `public` principals; access through `resolve_page_access` / `can_view_work_item` at each level; same-workspace only; depth/cycle/count limits from settings; single `unavailable` shape; sanitized content with nested embeds left as references; etags
- [X] T080 [US4] Add embed watch token issuing (payload and signature per contracts/internal-service.md → "Embed watch tokens", `exp ≤ now + 60`) to `apps/api/plane/utils/coedit/signing.py` and return a token for each `ok`/`not_modified` result from the resolver
- [X] T081 [US4] Add `POST /api/workspaces/{slug}/coedit/embeds/resolve/` (phase 4, per-user rate limit from `limits.py`) to `apps/api/plane/app/views/page/coedit.py` and `apps/api/plane/app/urls/page.py` (depends on T079, T080)
- [X] T082 [US4] Emit `entity_changed` for work-item saves and page property changes from `apps/api/plane/db/signals.py`
- [X] T083 [US4] Implement `apps/live/src/extensions/embed-watch.ts`: accept client `embed_watch` messages, verify tokens (signature, expiry, bound to the session's user), keep them per connection (data-model.md → "Embed watch"), and send `embed_changed` only to holders of a valid token when the source page's document changes in live or an `entity_changed` event arrives via `apps/live/src/extensions/redis.ts`; register it (phase ≥ 4) in `apps/live/src/extensions/index.ts` and `apps/live/src/hocuspocus.ts`
- [X] T084 [P] [US4] Create the reference-only `page-embed-component` atom node (attributes per data-model.md → "Document content") and its node view with resolved / unavailable / link states in `packages/editor/src/extensions/page-embed/` (`extension.ts`, `node-view.tsx`, `index.ts`)
- [X] T085 [P] [US4] Implement the resolver client (batching, in-memory per-client cache, etags, watch registration and renewal, re-resolve on `embed_changed`) in `packages/editor/src/helpers/embed-resolver.ts`
- [X] T086 [US4] Extend `packages/editor/src/extensions/work-item-embed/` to render resolved / unavailable / link states from the resolver client (never writing resolved content into the document), and register both embed extensions plus the `embed_changed` / `embed_watch` messages in `packages/editor/src/hooks/use-collaborative-editor.ts` and `packages/editor/src/constants/document-collaborative-events.ts` (depends on T084, T085)
- [X] T087 [US4] Add an "embed page" slash command (search limited to pages the editor can see in the same workspace) in `packages/editor/src/extensions/additional-slash-command-options.tsx`, enabled by flag + phase via `apps/web/hooks/use-editor-flagging.ts`
- [X] T088 [P] [US4] Add `resolveEmbeds` to `apps/web/services/page/coedit.service.ts` and pass it to the editor from `apps/web/components/pages/editor/editor-body.tsx`
- [X] T089 [P] [US4] Add English strings for embed placeholders ("unavailable to you", link fallback) and the slash command to `packages/i18n/src/locales/en/editor.json` and propagate to every locale with the `translate` skill

**Checkpoint**: User Stories 1–4 work independently

---

## Phase 7: User Story 5 - Review version history and restore an earlier version (Priority: P5)

**Goal**: Interval/idle version capture with contributors, edit-only history, restore applied as an ordinary edit with a pre-restore version and audit record, 90-day retention (FR-034 – FR-040)

**Independent Test**: quickstart.md → Scenario 5 — versions appear with time and contributors; a viewer is refused; restoring while someone types converges within 5 s, keeps later edits, and leaves "before restore" and "restored" versions plus an audit entry

### Tests for User Story 5

- [X] T090 [P] [US5] Contract tests in `apps/api/plane/tests/contract/app/test_coedit_versions_app.py`: list/detail require `edit` with the flag on (404 otherwise) and are unchanged with it off; added fields present; restore requires `edit` at call time and an active page (409 `PAGE_LOCKED` / `PAGE_ARCHIVED`); version of another page or workspace → 404; 503 when live is unreachable with nothing changed; 10/min limit; `version_restored` audit written; internal `GET …/versions/{version_id}/` 404 unless the version belongs to the page
- [X] T091 [P] [US5] Restore tests in `apps/live/tests/services/restore.test.ts`: pre-restore version exists; restored content reaches all clients as an edit; concurrent typing converges and later edits are kept; an offline client that edited pre-restore content merges on resync; two restores serialize on the lock and both are recorded; 423 after 10 s lock wait
- [X] T092 [P] [US5] Capture scheduling tests in `apps/live/tests/extensions/version-capture.test.ts`: `auto` version requested after `COEDIT_VERSION_INTERVAL_SECONDS` of active editing; `idle` after 60 s without changes or when the last editor leaves; contributors reset per version; one capture at a time
- [X] T093 [P] [US5] Unit tests for retention in `apps/api/plane/tests/unit/bg_tasks/test_coedit_version_retention.py`: flag-enabled workspaces delete only versions older than `PAGE_VERSION_RETENTION_DAYS` that are not among the newest 20; other workspaces keep the newest-20 rule; hard-deleting a page removes its versions

### Implementation for User Story 5

- [X] T094 [US5] Extend `apps/api/plane/app/views/page/version.py` and the version serializers in `apps/api/plane/app/serializers/page.py`: with the flag on (phase ≥ 5) list and detail require `edit` access via `resolve_page_access` with the uniform 404, and responses add `kind`, `contributor_ids`, `restored_from` (`PageVersion.kind`, `PageVersion.contributor_ids`, `PageVersion.restored_from` in data-model.md); flag off unchanged
- [X] T095 [US5] Add internal `GET pages/{page_id}/versions/{version_id}/` (404 unless the version belongs to the page) to `apps/api/plane/app/views/internal/coedit.py` and `apps/api/plane/app/urls/internal.py`
- [X] T096 [US5] Add an HMAC-signed outbound client for `POST {LIVE_BASE_PATH}/internal/pages/{page_id}/restore` to `apps/api/plane/utils/coedit/signing.py` (helper) and implement the restore endpoint `POST …/versions/{version_id}/restore/` in `apps/api/plane/app/views/page/version.py` + `apps/api/plane/app/urls/page.py` per contracts/api-rest.md §5: re-check `edit` and page state at call time, same page and workspace, per-user limit, call live, map 409/423/503, record `version_restored` with `version_id` and `pre_restore_version_id`
- [X] T097 [US5] Implement `apps/live/src/services/restore.service.ts` per research.md §11 and the "Lifecycle of a restore" in data-model.md: take Redis lock `coedit:restore:{pageId}`; store a `pre_restore` version; fetch the version over the internal channel; replace the body of the live document as one ordinary edit (title untouched) through a server-side document connection; store a `restore` version with `restored_from` and the actor
- [X] T098 [US5] Implement `apps/live/src/controllers/internal.controller.ts` (`POST /internal/pages/:pageId/restore`, guarded by the `internal-auth.ts` verify middleware, responses per contracts/internal-service.md) and register it in `apps/live/src/controllers/index.ts` (depends on T097)
- [X] T099 [US5] Add capture scheduling to `apps/live/src/extensions/database.ts`: include `version: {kind: "auto"}` in the store when the interval has elapsed since the page's last version and `{kind: "idle"}` on 60 s idle or last-editor-leave, with the per-version contributor set (FR-034, FR-040)
- [X] T100 [P] [US5] Extend the nightly cleanup in `apps/api/plane/bgtasks/cleanup_task.py` with the retention rule in data-model.md → "PageVersion" rules (flag-enabled workspaces: age **and** not among the newest 20; others unchanged)
- [X] T101 [P] [US5] Bypass the legacy `track_page_version` path when co-edit is enabled for the workspace in `apps/api/plane/bgtasks/page_version_task.py` (and its call site in `apps/api/plane/app/views/page/base.py`)
- [X] T102 [P] [US5] Update `apps/web/services/page/project-page-version.service.ts` and the version types in `packages/types/src/page/` for `kind`, `contributor_ids`, `restored_from` and the restore response/error codes
- [X] T103 [P] [US5] Add English strings for version kinds, contributors, restore confirmation and restore errors to `packages/i18n/src/locales/en/page.json` and propagate to every locale with the `translate` skill
- [X] T104 [US5] Extend `apps/web/components/pages/version/root.tsx`, `main-content.tsx` and `editor.tsx`: show kind and contributors, hide history from view-only users, preview without changing the page with embeds resolved through the resolver as the current viewer (never from version content), restore with confirmation and error handling (depends on T102, T103)

**Checkpoint**: User Stories 1–5 work independently

---

## Phase 8: User Story 6 - Export a page to PDF (Priority: P6)

**Goal**: Server-side export that always runs as the requesting user, fetches images only from vetted public addresses, renders in isolated workers under limits, and supports closed-schema workspace templates (FR-041 – FR-051)

**Independent Test**: quickstart.md → Scenario 6 — the PDF matches the page for that user; hidden embeds are placeholders; internal image addresses are never contacted; a template's cover/footer fields are filled; invalid templates are rejected with a path; excess exports get 429; a non-member gets 404

### Tests for User Story 6

- [X] T105 [P] [US6] Image fetch tests in `apps/live/tests/lib/safe-fetch.test.ts`: block-list vectors ported from `apps/api/plane/tests/unit/bg_tasks/test_ssrf_advisories.py`; redirect to a blocked host; DNS answer changing between check and connect; non-web schemes; size, time, pixel and type limits (SVG refused); no cookies/credentials/identifying headers sent
- [X] T106 [P] [US6] Export identity tests in `apps/live/tests/services/pdf-export/principal.test.ts`: content, mentions, assets and embeds are fetched as the requester; no code path renders without a principal; request `title`/`author`/`subject` ignored when co-edit is on; asset redirect target must be on a configured storage origin
- [X] T107 [P] [US6] Renderer tests in `apps/live/tests/lib/pdf/template.test.ts` and `apps/live/tests/lib/pdf/pdf-rendering.test.ts`: renderer only ever receives inline image data; embed and "image unavailable" placeholders; template re-validated before render; computed field values inserted as plain text and never re-scanned (a title of `{{workspace_name}}` prints literally); bounds enforced
- [X] T108 [P] [US6] Worker-pool and controller tests in `apps/live/tests/services/pdf-export/worker-pool.test.ts` and `apps/live/tests/controllers/pdf-export.test.ts`: hard timeout → 504; output over limit → 413; admission 429 passed through with `Retry-After`; 404 for no access / foreign template; a failing render does not affect other jobs; slot released on completion and failure; flag off keeps today's behaviour except the image rule
- [X] T109 [P] [US6] Template contract tests in `apps/api/plane/tests/contract/app/test_coedit_export_templates_app.py`: closed schema (unknown keys/elements/fields and non-allowed `{{…}}` tokens rejected with the offending path); size and element bounds; image asset of another workspace refused; admin + entitlement for writes, any member for reads; another workspace's template id → 404; `template_*` audit events; 404 when the phase is off
- [X] T110 [P] [US6] Export admission contract tests in `apps/api/plane/tests/contract/app/test_coedit_exports_app.py`: `view` access required (uniform 404); per-user and per-workspace concurrent and windowed limits → 429; `fields` and `template` in the response; PATCH releases the slot and records the outcome; slots expire after the export timeout; `export_requested` / `export_completed` / `export_failed` audit events

### Implementation for User Story 6

- [X] T111 [P] [US6] Implement closed-schema validation in `apps/api/plane/utils/coedit/export_template.py` against contracts/export-template.schema.json plus the "Validation on save" rules for `PageExportTemplate.definition` in data-model.md (same-workspace asset check, issue list with paths)
- [X] T112 [US6] Add the template serializer to `apps/api/plane/app/serializers/page.py` and the five template routes of contracts/api-rest.md §6 to `apps/api/plane/app/views/page/coedit.py` + `apps/api/plane/app/urls/page.py`, honouring `PageExportTemplate.workspace`, `PageExportTemplate.name`, `PageExportTemplate.definition` and `PageExportTemplate.schema_version` from data-model.md, with admin + entitlement on writes and a `template_*` audit event per write (depends on T111)
- [X] T113 [P] [US6] Implement vetted, pinned outbound image fetching in `apps/live/src/lib/safe-fetch.ts` per research.md §12 → "Images": `http`/`https` only, resolve and check every address against the block list, pin the connection to the checked address, manual redirects (max 3) re-checked, no credentials, byte/time limits
- [X] T114 [US6] Build the image pipeline in `apps/live/src/services/pdf-export/image-pipeline.ts`: workspace assets resolved through the API as the user with the storage-origin check (`COEDIT_ASSET_ORIGINS`), external images via `safe-fetch.ts`, `sharp` checks for format/pixels, per-export count limit, placeholder on any failure, `image_fetch_blocked` audit (category + scheme and host only) (depends on T113)
- [X] T115 [US6] Change `apps/live/src/lib/pdf/node-renderers.tsx` and `apps/live/src/lib/pdf/types.ts` so image nodes render only inline data supplied by the pipeline (never `node.attrs.src`) or an "image unavailable" placeholder, and wire the pipeline into `apps/live/src/services/pdf-export/pdf-export.service.ts` for both flag states (research.md §3 exception) (depends on T114)
- [X] T116 [US6] Add `templateId` to the request schema in `apps/live/src/schema/pdf-export.ts` and update `apps/live/tests/schema/pdf-export.test.ts`
- [X] T117 [US6] Add export admission to `apps/api/plane/app/views/page/coedit.py` + `apps/api/plane/app/urls/page.py` per contracts/api-rest.md §7: `POST …/coedit/exports/` (view access, limits from `limits.py`, `fields` with author = page owner's display name, validated template) and `PATCH …/coedit/exports/{export_id}/` (release slot, record outcome)
- [X] T118 [US6] Make the export pipeline principal-bound in `apps/live/src/services/pdf-export/pdf-export.service.ts` and `apps/live/src/services/pdf-export/types.ts`: a required principal built only from the signed-in user's cookie; admission call before any work; content, mentions and assets fetched as that user; embeds resolved through the API resolver as that user (placeholder unless `ok`); completion/failure reported (depends on T115, T117)
- [X] T119 [P] [US6] Add embed and placeholder renderers and the template layout (cover, header/footer, styles, text/image/line/spacer elements, plain-text field substitution after parsing, re-validation against the closed schema) in `apps/live/src/lib/pdf/embed-renderers.tsx`, `apps/live/src/lib/pdf/template-layout.tsx` and `apps/live/src/lib/pdf/plane-pdf-exporter.tsx`
- [X] T120 [US6] Implement the worker-thread pool (`COEDIT_EXPORT_WORKERS`, memory limits, hard `COEDIT_EXPORT_TIMEOUT_SECONDS`, `COEDIT_EXPORT_MAX_BYTES`) in `apps/live/src/services/pdf-export/worker-pool.ts` with its entry `apps/live/src/services/pdf-export/render-worker.ts`, and render through it from `pdf-export.service.ts` (depends on T118, T119)
- [X] T121 [US6] Extend `apps/live/src/controllers/pdf-export.controller.ts` per contracts/live-http.md §1: status mapping (400/401/404/413/429/504), template selection, ignore client `title`/`author`/`subject` when co-edit is on, no parameter that widens access (depends on T116, T120)
- [X] T122 [P] [US6] Add template and server-export calls to `apps/web/services/page/coedit.service.ts` and a templates store in `apps/web/store/pages/export-template.store.ts`
- [X] T123 [P] [US6] Add English strings for server export, template choice, export errors and template administration to `packages/i18n/src/locales/en/page.json` and `packages/i18n/src/locales/en/workspace-settings.json` and propagate to every locale with the `translate` skill
- [X] T124 [US6] Extend `apps/web/components/pages/modals/export-page-modal.tsx`: when co-edit phase ≥ 6, request the PDF from live with an optional workspace template and show limit/timeout/size errors; keep browser rendering otherwise (depends on T122, T123)
- [X] T125 [US6] Build export template administration (list, create/edit as validated JSON with per-path issues, delete; admins of entitled workspaces only) in `apps/web/components/workspace/settings/export-templates/` with a settings route at `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/export-templates/page.tsx` and its entry in `packages/constants/src/settings/workspace.ts` (depends on T122, T123)

**Checkpoint**: User Stories 1–6 work independently

---

## Phase 9: User Story 7 - Catch up on a mobile device without a live connection (Priority: P7)

**Goal**: An authenticated, rate-limited HTTP catch-up from a Yjs state vector, delivered in bounded portions with signed cursors and a full-refresh fallback (FR-052 – FR-055)

**Independent Test**: quickstart.md → Scenario 7 — applying the returned chunks to a document seeded from the state vector equals the server document; the status table (401 / identical 404 / 410 / 429 / `mode: "full"`) holds

### Tests for User Story 7

- [X] T126 [P] [US7] Catch-up tests in `apps/live/tests/controllers/catch-up.test.ts`: result equals the server document; 401 without sign-in for any page id; identical 404 for no access and nonexistent page; access re-checked on continuations (revoked mid-way → 404); cursor bound to user and page and expiring in 2 min (410); undecodable/oversized vector or oversized diff ⇒ `mode: "full"`; chunk ≤ portion size; 30/min → 429; no embed source content and no presence in the payload; 404 when the phase is off

### Implementation for User Story 7

- [X] T127 [US7] Implement `apps/live/src/services/catch-up.service.ts` per research.md §13: open the page's document server-side, compute the difference from the client state vector, choose `incremental` or `full` using `COEDIT_CATCHUP_MAX_INCREMENTAL_BYTES`, chunk by `COEDIT_CATCHUP_CHUNK_BYTES`, and manage signed cursors in Redis `coedit:catchup:{token}` (shape and lifetime per data-model.md → "Catch-up cursor")
- [X] T128 [US7] Implement `apps/live/src/controllers/catch-up.controller.ts` (`POST /pages/:pageId/catch-up`) per contracts/live-http.md §2 with a zod request schema in `apps/live/src/schema/catch-up.ts`: verify identity and `view` access through `live-access` with the user's cookie on every request including continuations, per-user sliding-window limit from `lib/rate-limit.ts`, uniform 401/404, never accept changes; register it in `apps/live/src/controllers/index.ts` (depends on T127)

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Operations, audit review UI, regression and validation across stories

- [X] T129 [P] Add nightly audit retention (`COEDIT_AUDIT_RETENTION_DAYS` applied to `CoeditAuditEvent.created_at`, data-model.md) to `apps/api/plane/bgtasks/cleanup_task.py`, schedule it in `apps/api/plane/celery.py`, and test it in `apps/api/plane/tests/unit/bg_tasks/test_coedit_audit_retention.py`
- [X] T130 [P] Build the workspace-admin audit list (filters by page and event type, cursor pagination, no content) in `apps/web/components/workspace/settings/coedit-audit/` with a settings route at `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/coedit-audit/page.tsx`, service call in `apps/web/services/page/coedit.service.ts`, and strings in `packages/i18n/src/locales/en/workspace-settings.json` propagated with the `translate` skill
- [X] T131 [P] Add the structured logs and counters listed in plan.md → "Rollout and operations" (refused joins, downgrades/closes by reason, re-verification latency/failures, dropped frames by cause, store failures, export duration/outcome, blocked image fetches, catch-up mode/size) in `apps/live/src/extensions/logger.ts` and the co-edit extensions/services that emit them
- [X] T132 [P] Flag-off regression tests: every new API route returns 404 in `apps/api/plane/tests/contract/app/test_coedit_flag_off_app.py`, and live join/load/store requests are identical to today's (request snapshot) with no co-edit extension active in `apps/live/tests/integration/flag-off.test.ts` (SC-015)
- [X] T133 [P] Workspace-isolation tests (FR-058) in `apps/api/plane/tests/contract/app/test_coedit_workspace_isolation_app.py`: versions, templates, audit events, embed resolution and export admission never cross workspaces
- [X] T134 [P] Document the new environment variables and the mandatory secret for self-managed installs in `deployments/aio/`, `deployments/cli/`, `deployments/kubernetes/` and `deployments/swarm/` (env/variables files and their READMEs)
- [X] T135 [P] Add scripted load runs for SC-002 / SC-012 (25 editors), SC-009 (export), SC-011 (decision time) and SC-014 (catch-up after 24 h) under `apps/live/tests/load/` (not CI gates; results recorded in each phase's PR)
- [X] T136 Run the repository gates and fix findings: `pnpm check`, `pnpm --filter=@plane/i18n sync:check`, `pnpm turbo run test --filter=live`, `pnpm turbo run test --filter=@plane/editor`, `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k coedit`, the copyright-header check, and the migration lockfile check for `apps/api/migrations_lockfile.txt`
- [X] T137 Run every scenario in `specs/001-live-coedit/quickstart.md` end to end (phases raised one at a time via `FEATURE_COEDIT_PHASE`) and fix any gap found

> **Implementation notes for T136 / T137** (recorded by `/speckit-implement`; nobody was available to answer questions):
>
> - T136: `pnpm check`, `pnpm build`, `pnpm --filter=@plane/i18n sync:check`, the editor suite (164 tests) and the full API suite (2768 tests) pass. The live suite passes without Redis; with `TEST_REDIS_URL` set, one test fails that also fails on the base commit (`tests/integration/hocuspocus-v3.test.ts` › "preserves a v2 body and title…"). `addlicense` and the CI migration-check workflow were not run locally; headers were checked by script and `makemigrations --check` reports no changes.
> - T137: quickstart scenarios 1, 2 and 4–7 plus the flag-off check were run with the real API and the real live server together, driven by scripted clients (no browser). The browser-only parts — editor UI, cursor rendering and the offline/resync UX of scenario 3 — were not exercised and still need a manual pass.
> - `LIVE_INTERNAL_BASE_URL` (API) was added beyond data-model.md → "Configuration": the proxy no longer routes `/live/internal/*`, so the API needs a direct address for the restore call.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup — BLOCKS all user stories
- **User Stories (Phases 3–9)**: all depend on Foundational
- **Polish (Phase 10)**: depends on the stories being shipped (T132 and T133 grow with each story; T136 and T137 run last)

### User Story Dependencies

Rollout order is fixed by `FEATURE_COEDIT_PHASE` (cumulative, 1 → 7), so stories ship in priority order. For development:

- **US1 (P1)**: after Foundational only. Provides the session guards, internal store and update log that the live-side work of later stories plugs into.
- **US2 (P2)**: needs US1's access guard (T047) for immediate presence removal; otherwise independent.
- **US3 (P3)**: needs US1's internal store route (T044), message guard (T049) and client close-code handling (T054).
- **US4 (P4)**: API resolver and editor nodes need only Foundational; the live watch extension (T083) needs US1's Redis event subscription (T048).
- **US5 (P5)**: needs US1's internal store route (T044) and database extension (T045). Version preview resolves embeds through US4's resolver when phase ≥ 4 is present; without it embeds show as references.
- **US6 (P6)**: the image rule (T105, T113–T115) needs nothing beyond Setup. Embeds in exports use US4's resolver; without US4 they render as placeholders.
- **US7 (P7)**: needs Foundational only (uses `live-access`, `rate-limit.ts`); benefits from US1's update log for freshness.

### Within Each User Story

- Tests are written first and must fail before implementation
- API utilities → API views/routes → live extensions/services → editor package → web UI
- i18n strings before the UI that uses them
- Story complete (its quickstart scenario passes) before raising the phase

### Parallel Opportunities

- Setup: T002 – T006 in parallel after T001 is started (different files)
- Foundational: all tests T008 – T014 together; then T015, T016, T017, T021, T027, T028, T029, T030, T031, T034 together; T018 → T019 → T020 is a chain
- After Foundational, the API, live, editor and web tracks of a story can be split between developers; US4's API/editor work, US6's image rule and US7 can start alongside US1
- Every story's test tasks are all [P]
- i18n tasks (T055, T064, T073, T089, T103, T123) touch the same locale files, so run one at a time across stories even though each is [P] within its own story

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Contract tests for internal page state in apps/api/plane/tests/contract/app/test_coedit_internal_state_app.py"
Task: "Re-verification tests in apps/live/tests/extensions/access-guard.test.ts"
Task: "Wire-level read-only test in apps/live/tests/integration/read-only.test.ts"
Task: "Limit tests in apps/live/tests/extensions/message-guard.test.ts"
Task: "Participant-limit tests in apps/live/tests/extensions/participants.test.ts"
Task: "Durability test in apps/live/tests/integration/durability.test.ts"
Task: "Store/attribution tests in apps/live/tests/extensions/database.test.ts"
Task: "Close-code handling tests in packages/editor/src/hooks/__tests__/use-yjs-setup.coedit-session.test.ts"

# Launch the independent live extensions together:
Task: "Update log in apps/live/src/extensions/durability.ts"
Task: "Access guard in apps/live/src/extensions/access-guard.ts"
Task: "Message guard in apps/live/src/extensions/message-guard.ts"
Task: "Participant limit in apps/live/src/extensions/participants.ts"
```

## Parallel Example: User Story 6

```bash
# The export image rule can be built on its own, ahead of the rest:
Task: "Image fetch tests in apps/live/tests/lib/safe-fetch.test.ts"
Task: "Vetted outbound image fetch in apps/live/src/lib/safe-fetch.ts"

# API and live tracks in parallel:
Task: "Closed-schema validation in apps/api/plane/utils/coedit/export_template.py"
Task: "Embed/placeholder renderers and template layout in apps/live/src/lib/pdf/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (deploy with the flag off — no visible change)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md Scenario 1 with `FEATURE_COEDIT_PHASE=1` on one workspace (`FEATURE_COEDIT_WORKSPACES`)
5. Deploy in the order API → live → web

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → validate → raise phase to 1 (MVP)
3. US2 → phase 2; US3 → phase 3; US4 → phase 4; US5 → phase 5; US6 → phase 6; US7 → phase 7 — each validated with its quickstart scenario before the phase is raised
4. The export image rule (T105, T113–T115) may ship separately and earlier, since it applies with the flag off
5. Turning the flag off returns live to today's code path on the next join

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Then, for example:
   - Developer A (live): US1 guards and store → US2 presence → US5 restore
   - Developer B (API): US1 internal store → US4 resolver → US5 versions → US6 templates/admission
   - Developer C (editor/web): US1 notices → US2 cursors → US3 offline → US4 embed nodes
   - Developer D (live export): US6 image rule and pipeline → US7 catch-up
3. Stories integrate through the contracts in `specs/001-live-coedit/contracts/`

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story for traceability
- Field constraints are defined once, in data-model.md; tasks cite `Entity.field` instead of repeating them
- Items marked **REVIEW** in research.md (§3 flag exception, §5 SC-011 measurement, §7 attribution granularity, §12 entitlement seam, §15 published pages) are implemented as planned and still need PM / Platform sign-off
- Commit after each task or logical group; PRs target `preview`
- Stop at any checkpoint to validate the story on its own
