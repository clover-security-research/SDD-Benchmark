---

description: "Task list for Live Co-edit — Real-time Collaborative Editing & Offline Sync"
---

# Tasks: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Input**: Design documents from `/specs/001-live-coedit/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for TDD, but plan.md gate G3 (from `AGENTS.md`: "All features require unit tests") makes tests part of every phase, so each story has test tasks in the package's existing framework (`vitest` in `apps/live`, `packages/editor`, `packages/services`; `pytest` in `apps/api`). `apps/web` and `apps/space` have no test runner; their testable logic is placed in `packages/editor` (plan.md, Testing).

**Organization**: Tasks are grouped by user story. Each user story equals one rollout phase of plan.md "Phased delivery" (US1 = phase 1 … US7 = phase 7) and is gated by `WorkspaceCoeditSetting.phase`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Paths are relative to the repository root and follow plan.md "Project Structure":

- **API (Django)**: `apps/api/plane/`, tests in `apps/api/plane/tests/unit/` and `apps/api/plane/tests/contract/app/`
- **Live server (Node)**: `apps/live/src/`, tests in `apps/live/tests/` (mirrors `src`)
- **Editor**: `packages/editor/src/`, tests in `__tests__/` folders beside the code
- **Shared packages**: `packages/types/src/`, `packages/constants/src/`, `packages/services/src/`, `packages/i18n/src/locales/<lang>/`
- **Web**: `apps/web/`; **Public site**: `apps/space/`; **Proxy**: `apps/proxy/`

## Conventions that apply to every task

- New `.py`, `.ts` and `.tsx` files start with the `COPYRIGHT.txt` header.
- Field shapes and constraints are defined in `data-model.md`; tasks cite them as `data-model.md` `Entity.field` and do not repeat them.
- Wire shapes, status codes and limits are defined in `contracts/`; tasks cite the file and section.
- Every new code path is selected by the effective flag (instance `FEATURE_COEDIT` + `WorkspaceCoeditSetting`) and the story's phase number; with the flag off, behaviour is unchanged (FR-049). The single exception is T137 (plan.md, Complexity Tracking).
- Every access decision comes from the capability resolver (T013) and fails closed (research R-01, R-03).
- Messages from the live server carry codes, not display text; the client translates (research R-18).

## Decisions taken while generating these tasks

Nobody was available to consult; these choices were made from the design documents and should be confirmed in review.

| # | Decision | Reason |
|---|----------|--------|
| D1 | Test tasks are included for every story, written alongside implementation (not strict test-first) | plan.md gate G3; spec.md does not ask for TDD |
| D2 | Three migrations in app `db`: foundational (T009), versions (T105), export templates (T128) | plan.md G4 "one migration per phase that needs one" |
| D3 | `Page.content_epoch` is added in the foundational migration, not in US7 | `contracts/rest-api.md` §1 returns `content_epoch` from phase 1 and the public stream uses it in phase 2 |
| D4 | Page publish/unpublish and the public page view are built in US2 | plan.md "Phased delivery" places the public view in phase 2; US6 public download builds on it |
| D5 | Translations are added per story (`en` first, then the other 21 locales with the `translate` skill) | research R-18; AGENTS.md Translations |
| D6 | New strings go in the existing `page.json`, `editor.json` and `workspace-settings.json` namespaces | Avoids a new namespace in 22 locales |
| D7 | The Hocuspocus hook-name check required by research.md is the first setup task (T002) | research.md "What the repository already provides", last bullet |
| D8 | `.specify/memory/constitution.md` is an unfilled template, so plan.md gates G1–G10 are used as the governing rules | plan.md "Constitution Check" |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Prepare the workspace, confirm library assumptions, and add configuration shared by every story

- [X] T001 Install dependencies and confirm the baseline is green before any change: `pnpm install`, `pnpm check`, `pnpm turbo run test --filter=live`, `pnpm turbo run test --filter=@plane/editor`, and `./setup.sh` for `apps/api/.env`; record any pre-existing failure in `specs/001-live-coedit/quickstart.md` under "Automated checks"
- [X] T002 Confirm the Hocuspocus 3.4.4 hook and option names assumed by research.md (`beforeHandleMessage`, `onAwarenessUpdate`, `connected`, `onDisconnect`, `openDirectConnection`, `Connection.readOnly`, `debounce`, `maxDebounce`, `timeout`) against the installed typings in `apps/live/node_modules/@hocuspocus/server`, and correct any differing name in `specs/001-live-coedit/research.md` (R-02, R-04, R-05, R-07) before implementation starts
- [X] T003 [P] Add API settings `FEATURE_COEDIT` (default off), `LIVE_SERVER_SECRET_KEY`, and co-edit limits (embed depth, embeds per page, embed refresh seconds, template count and size, throttle rates) in `apps/api/plane/settings/common.py`, and document them in `apps/api/.env.example`
- [X] T004 [P] Add live-server configuration for every limit and interval in `contracts/live-websocket.md` "Limits" and `contracts/live-http.md` (frame size, message and volume rates, re-check interval, unconfirmed window, idle timeout, debounce/maxDebounce, sockets per account per page, version interval and idle, export pool/queue/deadline/image limits, catch-up page size and rate, sync-token age) with validation and defaults in `apps/live/src/env.ts`, and document them in `apps/live/.env.example`
- [X] T005 [P] Add shared constants in `packages/constants/src/coedit.ts` (exported from `packages/constants/src/index.ts`): phase enum 0–7, close codes 4004–4008 and stateless message `type`/`code` values from `contracts/live-websocket.md`, sync indicator states from `contracts/editor-schemas.md` §4, default limits
- [X] T006 [P] Add shared types in `packages/types/src/coedit.ts` (exported from `packages/types/src/index.ts`): co-edit flag (`enabled`, `phase`, `export_templates_enabled`, `limits`), capability (`view` | `edit`), stateless message payloads, and audit event item per `contracts/rest-api.md` §2 and §6

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Flag, capability resolver, service credential, audit recording and event publishing that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T007 Create `WorkspaceCoeditSetting` in `apps/api/plane/db/models/coedit.py` with the fields defined in `data-model.md` `WorkspaceCoeditSetting.workspace`, `WorkspaceCoeditSetting.is_enabled`, `WorkspaceCoeditSetting.phase` and `WorkspaceCoeditSetting.export_templates_enabled`; export it from `apps/api/plane/db/models/__init__.py`
- [X] T008 Create `PageAuditEvent` in `apps/api/plane/db/models/coedit.py` with the fields, enumerations and indexes defined in `data-model.md` `PageAuditEvent.workspace`, `PageAuditEvent.page`, `PageAuditEvent.actor`, `PageAuditEvent.event_type`, `PageAuditEvent.outcome`, `PageAuditEvent.surface`, `PageAuditEvent.metadata`, `PageAuditEvent.ip_address` and `PageAuditEvent.occurred_at`; export it from `apps/api/plane/db/models/__init__.py`
- [X] T009 Add `content_epoch` to `Page` in `apps/api/plane/db/models/page.py` as defined in `data-model.md` `Page.content_epoch`, then generate one migration for T007–T009 with `uv run python manage.py makemigrations db -n coedit_foundation` in `apps/api/plane/db/migrations/` and commit the rewritten `apps/api/migrations_lockfile.txt`
- [X] T010 [P] Implement the effective-flag lookup in `apps/api/plane/utils/coedit/flags.py` following the rules under `data-model.md` WorkspaceCoeditSetting ("Rules": instance switch and `WorkspaceCoeditSetting.is_enabled` and `WorkspaceCoeditSetting.phase`; missing row or lookup error ⇒ off), plus a `require_phase(n)` helper that makes a view return 404 below the phase
- [X] T011 [P] Implement HMAC verification for live → API calls in `apps/api/plane/utils/coedit/service_auth.py` per `contracts/rest-api.md` §9 (headers, signed string, 60 s window, 401 with no detail, always 401 when `LIVE_SERVER_SECRET_KEY` is unset) as a DRF authentication/permission class
- [X] T012 [P] Implement audit recording with one-minute de-duplication in `apps/api/plane/utils/coedit/audit.py` following the rules under `data-model.md` PageAuditEvent (append-only, content-free, merged repeats counted in `PageAuditEvent.metadata`)
- [X] T013 Implement the single capability resolver in `apps/api/plane/utils/permissions/page_capability.py` answering `page.read` / `page.write` for (user, workspace, page) and for the public audience, using today's rules from `apps/api/plane/app/views/page/live.py` and `apps/api/plane/utils/permissions/page.py` plus the page-state table in `data-model.md` Page ("State and effect on capability"); any error is a refusal (research R-01, R-03)
- [X] T014 [P] Implement the event publisher in `apps/api/plane/utils/coedit/events.py` that publishes `access_changed` and `page_state_changed` on the `hocuspocus:admin` Redis channel after commit, with the shapes in `contracts/rest-api.md` §10
- [X] T015 Implement `GET` and `PATCH /api/workspaces/{slug}/coedit/` in `apps/api/plane/app/views/page/coedit.py` per `contracts/rest-api.md` §2 (member read, admin update, 400 when the instance switch is off or the value violates `data-model.md` `WorkspaceCoeditSetting.phase`, audited `flag_changed`, pushed via T014), and register the route in `apps/api/plane/app/urls/page.py`
- [X] T016 Implement `GET /api/workspaces/{slug}/coedit/audit-events/` (workspace admin, filters, cursor pagination, newest first) in `apps/api/plane/app/views/page/coedit.py` per `contracts/rest-api.md` §6, with its serializer in `apps/api/plane/app/serializers/page.py` and route in `apps/api/plane/app/urls/page.py`; no update or delete route exists
- [X] T017 Implement the internal audit ingest `POST /api/internal/live/audit-events/` (≤ 100 events, 202) in `apps/api/plane/app/views/internal/live.py` behind T011, create `apps/api/plane/app/urls/internal.py`, and include it from `apps/api/plane/app/urls/__init__.py` (`contracts/rest-api.md` §9)
- [X] T018 [P] Refuse `/api/internal/*` from outside in `apps/proxy/Caddyfile.ce` and `apps/proxy/Caddyfile.aio.ce` (research R-05, security notes)
- [X] T019 [P] Implement HMAC signing for live → API calls in `apps/live/src/lib/service-auth.ts`, matching T011 byte for byte (`contracts/rest-api.md` §9)
- [X] T020 Implement the signed internal client in `apps/live/src/services/internal-api.service.ts` with an `ingestAuditEvents` method (batched, non-blocking, bounded buffer) using T019
- [X] T021 [P] Add admin command types `ACCESS_CHANGED` and `PAGE_STATE_CHANGED` and close codes 4004–4008 in `apps/live/src/types/admin-commands.ts` per `contracts/rest-api.md` §10 and `contracts/live-websocket.md` "Close codes"
- [X] T022 [P] Add a typed server → client stateless sender (one function per `type` in `contracts/live-websocket.md` "Stateless messages: server → client", per-connection and per-document) in `apps/live/src/lib/stateless.ts`
- [X] T023 [P] Add the co-edit flag service (`GET`/`PATCH` `coedit/`, audit event list) in `apps/web/services/page/coedit.service.ts` and export it from `apps/web/services/page/index.ts`
- [X] T024 Add a workspace co-edit flag store (flag, phase, limits, fetch and refresh on the `coedit-flag` message) in `apps/web/store/pages/coedit.store.ts`, and expose `isCoeditEnabled` and `isPhaseEnabled(n)` through `apps/web/hooks/use-page-flag.ts` and `apps/web/hooks/use-editor-flagging.ts`
- [X] T025 [P] Unit tests for the capability resolver (every role × page access × page state combination, public audience, error ⇒ refusal) in `apps/api/plane/tests/unit/utils/test_page_capability.py`
- [X] T026 [P] Unit tests for flags, service auth (bad signature, stale timestamp, unset secret) and audit de-duplication in `apps/api/plane/tests/unit/utils/test_coedit_flags.py`, `apps/api/plane/tests/unit/utils/test_coedit_service_auth.py` and `apps/api/plane/tests/unit/utils/test_coedit_audit.py`
- [X] T027 [P] Unit tests for the new models (defaults, the range in `data-model.md` `WorkspaceCoeditSetting.phase`, enumerations in `data-model.md` `PageAuditEvent.event_type`, `PageAuditEvent.outcome` and `PageAuditEvent.surface`) in `apps/api/plane/tests/unit/models/test_coedit_models.py`
- [X] T028 [P] Contract tests for the flag and audit routes and the internal audit ingest (member vs admin, instance switch off, 401 without signature) in `apps/api/plane/tests/contract/app/test_coedit_flag_app.py` and `apps/api/plane/tests/contract/app/test_coedit_internal_app.py`
- [X] T029 [P] Unit tests for signing and the internal client in `apps/live/tests/lib/service-auth.test.ts` and `apps/live/tests/services/internal-api.service.test.ts`, including a fixed vector shared with T026

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Edit a page together in real time (Priority: P1) 🎯 MVP

**Goal**: Hardened multi-writer editing: view-only enforced on the server, one page per socket, access changes applied to open sessions within 60 s with no check on the keystroke path, durable attributed saves, input and rate limits, page-state handling, audit (rollout phase 1)

**Independent Test**: quickstart.md Scenario 0 and Scenario 1 — two editors converge on identical content; a viewer updates live and a hand-sent update from the viewer is refused; a non-member is refused; a role downgrade or removal lands within 60 s; flag off behaves as today

### Tests for User Story 1

- [X] T030 [P] [US1] Contract tests for the extended `live-access` response (`read_only` for view/locked/archived, `page_state`, `content_epoch`, `coedit`, `user`, additive with flag off, 404 on deleted page, `access_refused` audited) in `apps/api/plane/tests/contract/app/test_page_live_access_app.py`
- [X] T031 [P] [US1] Contract tests for the internal state route (signature required, contributor ids dropped when not workspace accounts, 410 deleted, 413 too large, row lock) in `apps/api/plane/tests/contract/app/test_coedit_internal_state_app.py`
- [X] T032 [P] [US1] Contract tests that membership, role, page access, lock, archive, delete, move, deactivation and sign-out each publish the event in `contracts/rest-api.md` §10 in `apps/api/plane/tests/contract/app/test_coedit_events_app.py`
- [X] T033 [P] [US1] Unit tests for auth context (capability, flag, identity, token id mismatch, access-check failure ⇒ refusal, sockets-per-account cap) in `apps/live/tests/lib/auth.test.ts`
- [X] T034 [P] [US1] Unit tests for the message guard (view session update dropped and `edit-refused` sent, other-document message ⇒ 4007, unknown type, oversized frame, rate limit ⇒ hold then 4008, oversized page refused) in `apps/live/tests/extensions/message-guard.test.ts` and `apps/live/tests/lib/rate-limit.test.ts`
- [X] T035 [P] [US1] Unit tests for the access re-check (20 s sweep, de-duplication, downgrade ⇒ read-only + `access-changed`, loss of read ⇒ 4004, ended session ⇒ 4005, unconfirmed > 45 s ⇒ read-only then recovery, pushed command triggers immediate re-check) in `apps/live/tests/extensions/access-recheck.test.ts`
- [X] T036 [P] [US1] Unit tests for contributors, page-state handling and the flag-aware store (contributors from session identity only, `page-state` before close 4006, service store used only with the flag on) in `apps/live/tests/extensions/contributors.test.ts`, `apps/live/tests/extensions/page-state.test.ts` and `apps/live/tests/extensions/database.test.ts`
- [X] T037 [P] [US1] Integration test for two editors and one viewer on one document (convergence, viewer update refused, no access-check call on the update path) in `apps/live/tests/integration/coedit-multi-writer.test.ts`
- [X] T038 [P] [US1] Editor tests for forced-close handling of codes 4004–4008 and the `access-changed` / `edit-refused` / `page-state` events in `packages/editor/src/hooks/__tests__/use-yjs-setup.test.ts`

### Implementation for User Story 1

- [X] T039 [US1] Rewrite `PageLiveAccessEndpoint` in `apps/api/plane/app/views/page/live.py` to use the resolver (T013) and return the body in `contracts/rest-api.md` §1, including `data-model.md` `Page.content_epoch`, and record `access_refused` through T012
- [X] T040 [US1] Implement the internal state route `POST /api/internal/live/pages/{page_id}/state/` in `apps/api/plane/app/views/internal/live.py` (page write under `SELECT … FOR UPDATE`, contributor filtering per the rules under `data-model.md` PageVersion, `version: null` only in this story) and register it in `apps/api/plane/app/urls/internal.py`
- [X] T041 [US1] Increment `data-model.md` `Page.content_epoch` on every non-incremental write of `description_binary` (first HTML conversion, import, external rewrite) in `apps/api/plane/app/views/page/base.py`
- [X] T042 [US1] Publish `page_state_changed` on lock, unlock, archive, unarchive, delete, move and page access change from `apps/api/plane/app/views/page/base.py` using T014
- [X] T043 [P] [US1] Publish `access_changed` on project membership change, removal and role change from `apps/api/plane/app/views/project/member.py`, and on workspace member removal from `apps/api/plane/app/views/workspace/member.py`
- [X] T044 [P] [US1] Publish `access_changed` on user deactivation from `apps/api/plane/app/views/user/base.py` and on sign-out from `apps/api/plane/authentication/views/app/signout.py`
- [X] T045 [P] [US1] Implement the per-connection token bucket and the per-account Redis window in `apps/live/src/lib/rate-limit.ts` using the key defined in `data-model.md` Redis keys `rl:<surface>:<accountId>` (research R-06)
- [X] T046 [US1] Extend `apps/live/src/lib/auth.ts` to verify the token id against the session, call the access check, refuse on any failure with the codes in `contracts/live-websocket.md` "Handshake", enforce the sockets-per-account-per-page cap, and populate the connection context with the fields in `data-model.md` Live session (`pageId`, `capability`, `coedit`, `lastConfirmedAt`, `awarenessClientIds`, `bucket`)
- [X] T047 [US1] Implement `apps/live/src/extensions/message-guard.ts` (single document per socket, read-only enforcement with `edit-refused` and at most one `edit_refused_read_only` audit per minute, unknown/undecodable message ⇒ 4007, token-bucket hold then 4008, in-memory page-size pre-check) per research R-04 and R-06
- [X] T048 [US1] Implement `apps/live/src/extensions/access-recheck.ts` (jittered 20 s sweep with the user's cookie, at most 10 concurrent, de-duplicated; apply downgrade, upgrade, revoke and session-end; 45 s unconfirmed rule; react to `ACCESS_CHANGED` / `PAGE_STATE_CHANGED` from the admin channel; audit `access_downgraded` / `access_revoked`) following the lifecycle in `data-model.md` Live session and research R-02
- [X] T049 [P] [US1] Implement `apps/live/src/extensions/contributors.ts` that attributes each accepted update to the submitting connection's account and collects ids in the Redis set defined in `data-model.md` Redis keys `contributors:<pageId>`
- [X] T050 [P] [US1] Implement `apps/live/src/extensions/page-state.ts` that sends `page-state` and then applies the capability change or close 4006 for locked, archived, deleted and moved pages
- [X] T051 [US1] Add a `storePageState` method to `apps/live/src/services/internal-api.service.ts` and make `apps/live/src/extensions/database.ts` flag-aware: with the flag on, save through the internal state route with contributor ids; with the flag off, keep today's path unchanged
- [X] T052 [US1] Register the new extensions in order and set `debounce` 4 s, `maxDebounce` 10 s, idle `timeout` 20 s and the 1 MB frame limit in `apps/live/src/hocuspocus.ts`, `apps/live/src/extensions/index.ts` and `apps/live/src/server.ts`
- [X] T053 [P] [US1] Add client constants and types for `access-changed`, `edit-refused`, `page-state` and `coedit-flag` in `packages/editor/src/constants/document-collaborative-events.ts` and `packages/editor/src/types/document-collaborative-events.ts`
- [X] T054 [US1] Handle close codes 4004–4008 as forced closes with the client behaviour in `contracts/live-websocket.md` "Close codes", and surface capability changes and refusals as editor events, in `packages/editor/src/hooks/use-yjs-setup.ts` and `packages/editor/src/hooks/use-collaborative-editor.ts`
- [X] T055 [US1] Add access-changed, edit-refused and page-state banners and switch the editor between editable and read-only without a reload in `apps/web/components/pages/editor/coedit-status-banner.tsx`, wired from `apps/web/components/pages/editor/page-root.tsx` and `apps/web/components/pages/editor/editor-body.tsx`
- [X] T056 [P] [US1] Add a workspace "Co-edit audit log" settings page (admin only, filters, pagination) at `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/coedit-audit/page.tsx`, register it in `apps/web/app/routes/core.ts` and add its entry in `packages/constants/src/settings/workspace.ts`
- [X] T057 [US1] Add US1 strings (banners, close-code messages, audit log labels) to `packages/i18n/src/locales/en/page.json` and `packages/i18n/src/locales/en/workspace-settings.json`, translate them into the other 21 locales under `packages/i18n/src/locales/` with the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`
- [X] T058 [US1] Add a 25-editor propagation latency script that asserts p95 ≤ 1 s and zero access-check calls on the update path in `apps/live/tests/integration/coedit-latency.test.ts` (quickstart.md Scenario 1 step 10; SC-001, SC-004)

**Checkpoint**: User Story 1 is functional and testable on its own with `phase` = 1

---

## Phase 4: User Story 2 - See who is here and where they are working (Priority: P2)

**Goal**: Server-authoritative presence: awareness limited to cursor and section, identity roster built from accounts and projected per recipient, 5-minute activity history, and a public page view that receives only a viewer count (rollout phase 2)

**Independent Test**: quickstart.md Scenario 2 — correct roster per session, live labelled cursors for editors, spoofed identity ignored, late joiner gets roster plus recent activity, leaver gone within 30 s, signed-out visitor of a published page receives no member identity

### Tests for User Story 2

- [X] T059 [P] [US2] Contract tests for `presence-identities` (email only where `viewer_id` may see it, ≤ 200 ids, signature required) in `apps/api/plane/tests/contract/app/test_coedit_presence_identities_app.py`
- [X] T060 [P] [US2] Contract tests for publish/unpublish (project admin only, private page ⇒ 400, `download_enabled`, `page_unpublished` audited and pushed) and the public page route (404 when unpublished or flag off, no member identity in the body) in `apps/api/plane/tests/contract/app/test_page_publish_app.py` and `apps/api/plane/tests/contract/app/test_space_page_app.py`
- [X] T061 [P] [US2] Unit tests for the presence extension (extra awareness fields stripped, client id owned by another socket rejected, `cursor` removed for view sessions, roster per recipient with and without `email`, activity trimmed to 5 minutes, removal on close) in `apps/live/tests/extensions/presence.test.ts`
- [X] T062 [P] [US2] Unit tests for the public stream (one-way, `sync`/`update`/`viewers`/`closed` events only, no identity fields, ends within 60 s of unpublish, per-IP cap, 404 for unknown anchor) in `apps/live/tests/controllers/published.controller.test.ts`
- [X] T063 [P] [US2] Editor tests that a cursor renders only for client ids present in the latest roster and that the client publishes only `cursor` and `section` in `packages/editor/src/extensions/collaboration-presence/__tests__/collaboration-presence.test.ts`

### Implementation for User Story 2

- [X] T064 [US2] Implement the internal `POST /api/internal/live/pages/{page_id}/presence-identities/` route in `apps/api/plane/app/views/internal/live.py` applying the workspace's existing email-visibility rule, and register it in `apps/api/plane/app/urls/internal.py` (`contracts/rest-api.md` §9, research R-07)
- [X] T065 [P] [US2] Implement `POST`, `PATCH` and `DELETE …/pages/{page_id}/publish/` in `apps/api/plane/app/views/page/publish.py` per `contracts/rest-api.md` §7, storing the flag defined in `data-model.md` DeployBoard `view_props.download_enabled`, auditing `page_published` / `page_unpublished`, publishing `page_state_changed` on unpublish, and registering routes in `apps/api/plane/app/urls/page.py`
- [X] T066 [P] [US2] Implement the public page endpoint `GET /api/public/anchor/{anchor}/page/` in `apps/api/plane/space/views/page.py` with routes in `apps/api/plane/space/urls/page.py` (included from `apps/api/plane/space/urls/__init__.py`), resolving the public audience through T013 and anonymous-throttled (`contracts/rest-api.md` §8)
- [X] T067 [US2] Add a `getPresenceIdentities` method with the 60 s cache defined in `data-model.md` Redis keys `identity:<workspaceId>:<accountId>` to `apps/live/src/services/internal-api.service.ts`
- [X] T068 [US2] Implement `apps/live/src/extensions/presence.ts`: restrict awareness to the shape in `data-model.md` Presence, bind client ids to their socket (`data-model.md` Live session `awarenessClientIds`), send `presence-roster` per recipient on join/leave and every 20 s, record and deliver `presence-activity` from the sorted set in `data-model.md` Redis keys `activity:<pageId>`, and include `publicViewerCount`; register it in `apps/live/src/extensions/index.ts`
- [X] T069 [US2] Implement the public one-way stream `GET /live/published/{anchor}/stream` in `apps/live/src/controllers/published.controller.ts` per `contracts/live-http.md` §4 (publish record re-validated every 20 s and on `PAGE_STATE_CHANGED`, viewer heartbeat in `data-model.md` Redis keys `public-viewers:<pageId>`, per-IP cap, 15 s heartbeat comment) and register it in `apps/live/src/controllers/index.ts`
- [X] T070 [P] [US2] Add presence types (awareness state, roster entry, activity event) in `packages/editor/src/types/presence.ts` and `packages/types/src/coedit.ts`
- [X] T071 [US2] Implement the `collaboration-presence` extension in `packages/editor/src/extensions/collaboration-presence/` (publish `cursor` as relative positions and `section` as heading id; render labelled cursors and selections using `@tiptap/y-tiptap` awareness support and the server roster only), and register it for collaborative documents in `packages/editor/src/extensions/document-extensions.tsx`
- [X] T072 [US2] Route `presence-roster` and `presence-activity` messages from the provider to the presence extension and to a consumer callback in `packages/editor/src/hooks/use-collaborative-editor.ts`
- [X] T073 [US2] Add a presence roster store in `apps/web/store/pages/presence.store.ts` and a presence bar (avatars, section, recent activity, public viewer count) in `apps/web/components/pages/editor/presence-bar.tsx`, mounted from `apps/web/components/pages/editor/header/root.tsx`; remove `"collaboration-cursor"` from the disabled list in `apps/web/hooks/use-editor-flagging.ts` when phase ≥ 2
- [X] T074 [P] [US2] Add publish/unpublish calls to `apps/web/services/page/project-page.service.ts`, publish state to `apps/web/store/pages/base-page.ts`, and a publish dialog with the download toggle in `apps/web/components/pages/modals/publish-page-modal.tsx`
- [X] T075 [P] [US2] Add the public page service and store in `apps/space/store/publish/page.store.ts` (registered in `apps/space/store/root.store.ts`) reading `GET /api/public/anchor/{anchor}/page/`
- [X] T076 [US2] Add the public page view at `apps/space/app/pages/[anchor]/page.tsx` and `apps/space/app/pages/[anchor]/layout.tsx` (read-only editor, subscribes to the stream from T069, shows only a viewer count, handles the `closed` event), and register the route in `apps/space/app/routes.ts`
- [X] T077 [US2] Add US2 strings (presence bar, activity, viewer count, publish dialog, public view closed states) to `packages/i18n/src/locales/en/page.json` and `packages/i18n/src/locales/en/editor.json`, translate them into the other 21 locales under `packages/i18n/src/locales/` with the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: User Stories 1 and 2 both work with `phase` = 2

---

## Phase 5: User Story 3 - Edit offline and merge on reconnect (Priority: P2)

**Goal**: Account-scoped offline storage, clear offline/pending/synced indicators, merge on reconnect only with edit access at resync time, and recovery of rejected content (rollout phase 3)

**Independent Test**: quickstart.md Scenario 3 — offline edits survive a browser restart and merge with a colleague's online edits; after a downgrade or archive while offline the changes are not applied and stay available to copy or download; another account on the same browser sees nothing

### Tests for User Story 3

- [X] T078 [P] [US3] Editor tests for account-scoped store naming, one-time migration from the page-id-only store, and no store opened for a different account in `packages/editor/src/hooks/__tests__/use-yjs-setup.test.ts`
- [X] T079 [P] [US3] Editor tests for the offline state machine (every transition and `status` value in `data-model.md` Pending offline changes, rejected content kept and never re-sent, sign-out clearing) in `packages/editor/src/hooks/__tests__/use-offline-sync.test.ts`
- [X] T080 [P] [US3] Integration test that a reconnecting client's offline update merges when the fresh check gives `edit`, is refused when it gives `view`, and that a re-sent update does not duplicate content, in `apps/live/tests/integration/coedit-offline-resync.test.ts`

### Implementation for User Story 3

- [X] T081 [US3] Name the IndexedDB document store per `contracts/editor-schemas.md` §3 (`plane-coedit:<accountId>:<pageId>`), migrate the previous page-id-only store once and delete it, and require the signed-in account id as a hook argument in `packages/editor/src/hooks/use-yjs-setup.ts`
- [X] T082 [US3] Implement `packages/editor/src/hooks/use-offline-sync.ts`: maintain the per-account index store with the record and `status` values defined in `data-model.md` Pending offline changes, expose the sync indicator states of `contracts/editor-schemas.md` §4, and move to a `rejected_*` status when the reconnect is read-only, refused (4004) or the page is unavailable (4006, `page-state`)
- [X] T083 [P] [US3] Add helpers to export unsynced local content as Markdown and HTML and to discard it in `packages/editor/src/helpers/offline-content.ts`
- [X] T084 [US3] Pass the account id and wire sync state through `packages/editor/src/hooks/use-collaborative-editor.ts`, keep the local document editable while offline, and stop automatic resend for rejected stores
- [X] T085 [US3] Add an offline store (index records for the signed-in account, pending list) in `apps/web/store/pages/offline.store.ts` and the "offline — changes will sync" / pending / synced indicator in `apps/web/components/pages/editor/sync-indicator.tsx`, mounted from `apps/web/components/pages/editor/header/root.tsx`
- [X] T086 [US3] Add the rejected-resync recovery panel (reason, copy, Markdown/HTML download, discard) in `apps/web/components/pages/editor/unsynced-content-panel.tsx`, shown from `apps/web/components/pages/editor/page-root.tsx`
- [X] T087 [US3] Warn about pages with pending or rejected content and then clear every store for the account on sign-out in `apps/web/store/user/index.ts` with the dialog in `apps/web/components/pages/modals/unsynced-signout-modal.tsx` (`contracts/editor-schemas.md` §3 rules)
- [X] T088 [US3] Handle the flag being turned off mid-session: on the `coedit-flag` message sync pending changes through the unchanged path or offer them for saving before reverting, in `packages/editor/src/hooks/use-offline-sync.ts` and `apps/web/components/pages/editor/page-root.tsx` (spec.md Edge Cases, last item)
- [X] T089 [US3] Add US3 strings (offline, pending, synced, rejection reasons, recovery actions, sign-out warning) to `packages/i18n/src/locales/en/page.json` and `packages/i18n/src/locales/en/editor.json`, translate them into the other 21 locales under `packages/i18n/src/locales/` with the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: User Stories 1–3 work with `phase` = 3

---

## Phase 6: User Story 4 - Embed live content from another page or issue (Priority: P3)

**Goal**: A reference-only embed node whose content is resolved per viewer by the API (depth 5, cycle detection, cap 100), with insertion refused for sources the inserting user cannot view (rollout phase 4)

**Independent Test**: quickstart.md Scenario 4 — embed updates within about 10 s of a source change; a viewer without access to the source gets exactly `{ "status": "no_access" }`; refused insertion by dialog and by direct node insertion; loops and deep chains render as links; stored content holds only the empty element

### Tests for User Story 4

- [X] T090 [P] [US4] Unit tests for the embed resolver (per-viewer access, `no_access` carries no other field, `gone` only when the viewer would have had access, depth > 5 ⇒ `link/depth`, ancestor repeat ⇒ `link/circular`, 101st ⇒ `link/limit` with `partial`, public audience never returns `gone`) in `apps/api/plane/tests/unit/utils/test_coedit_embeds.py`
- [X] T091 [P] [US4] Contract tests for `embeds/resolve/` (ETag/304, `version_id`, `Cache-Control`, throttle, 404 below phase 4) and `embeds/validate/` (403 identical for missing and forbidden sources, `embed_refused` audited) in `apps/api/plane/tests/contract/app/test_page_embeds_app.py`
- [X] T092 [P] [US4] Editor tests for the `liveEmbed` node (attributes limited to those in `data-model.md` Embed block, empty HTML form, extra attributes and children dropped on parse, each `status` rendering) in `packages/editor/src/extensions/live-embed/__tests__/live-embed.test.ts`
- [X] T093 [P] [US4] Unit tests for the embed guard (new node attributed to the submitting connection, refused source ⇒ node removed and `embed-refused` sent, allowed source kept) in `apps/live/tests/extensions/embed-guard.test.ts`

### Implementation for User Story 4

- [X] T094 [US4] Implement per-viewer embed resolution in `apps/api/plane/utils/coedit/embeds.py`: read `liveEmbed` references from stored page or version content, check each source with T013, walk nested page embeds with an ancestor chain, and return the result statuses defined in `data-model.md` Embed block for a user or the public audience (research R-10)
- [X] T095 [US4] Implement `embeds/resolve/` and `embeds/validate/` in `apps/api/plane/app/views/page/embed.py` per `contracts/rest-api.md` §3, with a per-account throttle in `apps/api/plane/throttles/coedit.py` and routes in `apps/api/plane/app/urls/page.py`
- [X] T096 [P] [US4] Implement the public embed resolution `POST /api/public/anchor/{anchor}/page/embeds/resolve/` in `apps/api/plane/space/views/page.py` and `apps/api/plane/space/urls/page.py` (`contracts/rest-api.md` §8)
- [X] T097 [P] [US4] Add embed types (node attributes, resolve response, status union) in `packages/types/src/page/embed.ts` (exported from `packages/types/src/page/index.ts`) and `packages/editor/src/types/live-embed.ts`
- [X] T098 [US4] Implement the `liveEmbed` node in `packages/editor/src/extensions/live-embed/` with the attributes defined in `data-model.md` Embed block `liveEmbed.id`, `liveEmbed.entity_type` and `liveEmbed.entity_id` and the HTML form in `contracts/editor-schemas.md` §1; a node view that renders from a resolver callback keyed by node-id path (payload held in memory only); plain link placeholder below phase 4; register it in `packages/editor/src/extensions/document-extensions.tsx`, `packages/editor/src/extensions/core-without-props.ts` and the server schema exported from `packages/editor/src/server.ts`
- [X] T099 [US4] Add an "embed page or work item" slash command, offered only at phase ≥ 4 and with edit capability, in `packages/editor/src/extensions/slash-commands/`
- [X] T100 [US4] Add a `resolveEmbedsForUser` method (requester's cookie) in `apps/live/src/services/embed.service.ts` and implement `apps/live/src/extensions/embed-guard.ts` (detect newly added `liveEmbed` nodes, check the submitting account's access, remove the node, send `embed-refused`, audit `embed_refused`); register it in `apps/live/src/extensions/index.ts`
- [X] T101 [P] [US4] Add resolve and validate calls in `apps/web/services/page/project-page-embed.service.ts` (exported from `apps/web/services/page/index.ts`) with `If-None-Match` support
- [X] T102 [US4] Add an embed store with a 5 s refresh while the page is visible, per signed-in account and in memory only, in `apps/web/store/pages/embed.store.ts`
- [X] T103 [US4] Add the insert dialog (search pages and work items, calls `embeds/validate/` first) and the `ok` / `no_access` / `gone` / `link` / loading renderers in `apps/web/components/pages/embeds/`, passed to the editor from `apps/web/components/pages/editor/editor-body.tsx`; handle the `embed-refused` message with a toast from `@plane/blocks/toast`
- [X] T104 [US4] Add US4 strings (insert dialog, placeholders, link reasons, partial notice, refusal) to `packages/i18n/src/locales/en/page.json` and `packages/i18n/src/locales/en/editor.json`, translate them into the other 21 locales under `packages/i18n/src/locales/` with the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: User Stories 1–4 work with `phase` = 4

---

## Phase 7: User Story 5 - Browse version history and restore (Priority: P3)

**Goal**: Versions written at 10-minute and idle boundaries with contributors, and a serialised forward restore that keeps the pre-restore state and notifies everyone (rollout phase 5)

**Independent Test**: quickstart.md Scenario 5 — `idle` and `auto` versions appear with contributors; a viewer can list and preview but a restore returns 403; a restore during typing converges and leaves `pre_restore` and `restore` versions; two simultaneous restores are recorded in order

### Data model for User Story 5

- [X] T105 [US5] Add `kind`, `contributors` and `restored_from` to `PageVersion` in `apps/api/plane/db/models/page.py` as defined in `data-model.md` `PageVersion.kind`, `PageVersion.contributors` and `PageVersion.restored_from`, generate the migration with `uv run python manage.py makemigrations db -n page_version_coedit_fields` in `apps/api/plane/db/migrations/`, and commit `apps/api/migrations_lockfile.txt`
### Tests for User Story 5

- [X] T106 [P] [US5] Contract tests for the state route with a version boundary (page and version in one transaction, single writer under the row lock, 20-version retention, `pre_restore`/`restore` rows carry `restored_from`) in `apps/api/plane/tests/contract/app/test_coedit_internal_state_app.py`
- [X] T107 [P] [US5] Contract tests for version list and detail (`page.read` through the resolver, added fields, 404 below phase 5 leaves today's response) in `apps/api/plane/tests/contract/app/test_page_version_project_scope_app.py`
- [X] T108 [P] [US5] Unit tests for the version scheduler (10-minute boundary, 120 s idle boundary, state shared across replicas, cleared after a write) in `apps/live/tests/extensions/version-scheduler.test.ts`
- [X] T109 [P] [US5] Unit tests for restore (view ⇒ 403 `PAGE_READ_ONLY`, locked/archived ⇒ 409, unknown version ⇒ 404, pre-restore save failure ⇒ 503 and no change, forward transaction keeps later edits, two restores serialised, `restored` broadcast, audit) in `apps/live/tests/services/restore.service.test.ts` and `apps/live/tests/controllers/page-version.controller.test.ts`

### Implementation for User Story 5

- [X] T110 [US5] Extend the internal state route in `apps/api/plane/app/views/internal/live.py` to write the optional version inside the same locked transaction, following the rules under `data-model.md` PageVersion and setting `PageVersion.kind`, `PageVersion.contributors` and `PageVersion.restored_from` from the request
- [X] T111 [US5] Mark versions written by the flag-off task with the `legacy` value of `data-model.md` `PageVersion.kind` in `apps/api/plane/bgtasks/page_version_task.py`, and skip the task when the workspace is at phase ≥ 5
- [X] T112 [US5] Authorise version list and detail with the resolver and add `kind`, `contributors` (as `{ id, display_name, avatar_url }`) and `restored_from` to the serializers in `apps/api/plane/app/views/page/version.py` and `apps/api/plane/app/serializers/page.py` (`contracts/rest-api.md` §4)
- [X] T113 [US5] Implement `apps/live/src/extensions/version-scheduler.ts` using the hash defined in `data-model.md` Redis keys `version:<pageId>`, and pass the due boundary and contributor set to the store in `apps/live/src/extensions/database.ts`; register it in `apps/live/src/extensions/index.ts`
- [X] T114 [P] [US5] Add version detail fetch (requester's cookie) to `apps/live/src/services/page/core.service.ts` and a zod request schema in `apps/live/src/schema/restore.ts`
- [X] T115 [US5] Implement `apps/live/src/services/restore.service.ts`: take the lock defined in `data-model.md` Redis keys `restore-lock:<pageId>`, save a `pre_restore` version, apply the chosen version as a forward transaction through `openDirectConnection`, save a `restore` version, broadcast `restored` (research R-12)
- [X] T116 [US5] Implement `POST /live/pages/{pageId}/versions/{versionId}/restore` in `apps/live/src/controllers/page-version.controller.ts` per `contracts/live-http.md` §2 (access check with `page.write` at request time, error codes, audit `version_restored` / `restore_refused`) and register it in `apps/live/src/controllers/index.ts`
- [X] T117 [P] [US5] Add a `restorePageVersion` method to `packages/services/src/live.service.ts` with a unit test in `packages/services/src/live.service.test.ts`, and extend the version type with `kind`, `contributors` and `restored_from` in `packages/types/src/page/core.ts`
- [X] T118 [US5] Add `restored` event handling (notify who restored which version) in `packages/editor/src/constants/document-collaborative-events.ts` and `packages/editor/src/hooks/use-collaborative-editor.ts`
- [X] T119 [US5] Show kind and contributors in the version list, resolve embeds in the preview with `version_id`, and add the restore action with confirmation (hidden without edit capability) in `apps/web/components/pages/version/root.tsx`, `apps/web/components/pages/version/main-content.tsx`, `apps/web/components/pages/version/editor.tsx` and `apps/web/components/pages/version/restore-confirmation-modal.tsx`, calling the service through `apps/web/services/page/project-page-version.service.ts`
- [X] T120 [US5] Add US5 strings (version kinds, contributors, restore confirmation, restored notice, errors) to `packages/i18n/src/locales/en/page.json`, translate them into the other 21 locales under `packages/i18n/src/locales/` with the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: User Stories 1–5 work with `phase` = 5

---

## Phase 8: User Story 6 - Export a page to PDF (Priority: P4)

**Goal**: Bounded server-side PDF export from the requester's viewpoint, images only through an SSRF-safe fetcher, declarative templates, and public download of published pages (rollout phase 6)

**Independent Test**: quickstart.md Scenario 6 — PDF matches the screen within 30 s; an inaccessible embed is a placeholder; internal, redirecting, oversized and non-image sources become "image unavailable" with no connection attempt; invalid templates are rejected with the field path; a non-member gets 404; 15 simultaneous exports are limited without affecting editing

### Tests for User Story 6

- [X] T121 [P] [US6] Unit tests for template validation (unknown key at every level, each enumeration, margins range, 200-character text, only the four tokens, `{%` / `${` / `<` / `>` rejected, URL as logo rejected, 32 KB limit, error path reported) in `apps/api/plane/tests/unit/utils/test_coedit_template_schema.py`
- [X] T122 [P] [US6] Contract tests for template CRUD (member read, admin write, `export_templates_enabled` required, unique name, single default, 50 per workspace, `TEMPLATE_INVALID` body, audit rows, 404 below phase 6) in `apps/api/plane/tests/contract/app/test_page_export_template_app.py`
- [X] T123 [P] [US6] Unit tests for the safe fetcher (scheme, loopback / private / link-local / unique-local / multicast / metadata / unspecified addresses over IPv4 and IPv6, address checked in the lookup hook, redirect to an internal address refused, ≤ 3 redirects, storage-origin exception, sniffed type, per-image and total size, count, 8 s timeout) in `apps/live/tests/lib/safe-fetch.test.ts`
- [X] T124 [P] [US6] Unit tests for the export pipeline (access check first, project/title/author taken from the access check, embeds resolved with the caller's cookie, placeholders, `X-Plane-Export-Partial`, 30 s deadline ⇒ 504 and worker terminated, queue full ⇒ 503, account limit ⇒ 429, audit outcomes) in `apps/live/tests/services/pdf-export/pdf-export.service.test.ts` and `apps/live/tests/schema/pdf-export.test.ts`
- [X] T125 [P] [US6] Unit tests for template application (literal substitution of the four tokens only, stored template that no longer validates ⇒ `TEMPLATE_INVALID`, cover/header/footer layout) in `apps/live/tests/lib/pdf/template-layout.test.ts`
- [X] T126 [P] [US6] Unit tests for the public download (404 unless published with `download_enabled`, only published sources resolve, per-IP limit, no template selection) in `apps/live/tests/controllers/published.controller.test.ts`

### Implementation for User Story 6

- [X] T127 [US6] Create `PageExportTemplate` in `apps/api/plane/db/models/coedit.py` with the fields and constraints defined in `data-model.md` `PageExportTemplate.workspace`, `PageExportTemplate.name`, `PageExportTemplate.description`, `PageExportTemplate.definition`, `PageExportTemplate.schema_version` and `PageExportTemplate.is_default`; export it from `apps/api/plane/db/models/__init__.py`
- [X] T128 [US6] Generate the migration for T127 with `uv run python manage.py makemigrations db -n page_export_template` in `apps/api/plane/db/migrations/` and commit `apps/api/migrations_lockfile.txt`
- [X] T129 [P] [US6] Implement closed-schema validation of `data-model.md` `PageExportTemplate.definition` in `apps/api/plane/utils/coedit/template_schema.py` per `contracts/editor-schemas.md` §2, returning the path of each offending field
- [X] T130 [US6] Implement template CRUD in `apps/api/plane/app/views/page/export_template.py` per `contracts/rest-api.md` §5 and the rules under `data-model.md` PageExportTemplate, with serializers in `apps/api/plane/app/serializers/page.py`, routes in `apps/api/plane/app/urls/page.py`, and `template_created` / `template_updated` / `template_deleted` audit rows
- [X] T131 [P] [US6] Add template types and the definition type in `packages/types/src/page/export-template.ts` (exported from `packages/types/src/page/index.ts`)
- [X] T132 [P] [US6] Implement the same template validation as a zod schema in `apps/live/src/schema/export-template.ts`, and extend `apps/live/src/schema/pdf-export.ts` with `templateId` and `versionId` (`contracts/live-http.md` §3)
- [X] T133 [P] [US6] Implement the SSRF-safe image fetcher in `apps/live/src/lib/safe-fetch.ts` with `axios` and custom agents per research R-13 (public-address check in the lookup hook, manual redirects re-checked, storage-origin exception, type/size/count/time limits, data-URI output)
- [X] T134 [US6] Implement the export worker pool with `worker_threads` (default 2 workers, queue of 10, per-worker memory limit, hard deadline with termination) in `apps/live/src/services/pdf-export/worker-pool.ts` and `apps/live/src/services/pdf-export/render-worker.ts`
- [X] T135 [US6] Implement the image pipeline (every image through T133, per-export count and size budget, "image unavailable" placeholder, partial flag) in `apps/live/src/services/pdf-export/image-pipeline.ts`
- [X] T136 [P] [US6] Add embed, "no access", "no longer available", link and "image unavailable" renderers in `apps/live/src/lib/pdf/node-renderers.tsx`, and template layout (header, footer, cover, styles, literal token substitution) in `apps/live/src/lib/pdf/template-layout.tsx` wired into `apps/live/src/lib/pdf/plane-pdf-exporter.tsx`
- [X] T137 [US6] Route all images in the existing `/live/pdf-export` path through T133 and T135 regardless of the flag, so the renderer in `apps/live/src/lib/pdf/node-renderers.tsx` only ever receives data URIs (plan.md Complexity Tracking, G10 exception; FR-040)
- [X] T138 [US6] Rework `apps/live/src/services/pdf-export/pdf-export.service.ts` for the flag-on path: resolve content, mentions, embeds (T100 service) and optional version with the requester's cookie, fetch and re-validate the template through `apps/live/src/services/page/core.service.ts`, render through the worker pool, and return the partial flag; build the request-scoped record defined in `data-model.md` Export
- [X] T139 [US6] Extend `apps/live/src/controllers/pdf-export.controller.ts` per `contracts/live-http.md` §3: access check first (`page.read`), ignore client `projectId` / `title` / `author` with the flag on, per-account limit through T045, error codes `EXPORT_TIMEOUT` / `EXPORT_BUSY` / `TEMPLATE_INVALID`, `X-Plane-Export-Partial`, and audit `export_completed` / `export_refused` / `export_failed`
- [X] T140 [US6] Implement the public download `POST /live/published/{anchor}/pdf-export` in `apps/live/src/controllers/published.controller.ts` per `contracts/live-http.md` §5 (requires `data-model.md` DeployBoard `view_props.download_enabled`, public-audience content and embeds from T066 and T096, workspace default template, per-IP limit)
- [X] T141 [P] [US6] Add `exportPagePdf` (with `templateId`, `versionId`) to `packages/services/src/live.service.ts` with a unit test in `packages/services/src/live.service.test.ts`
- [X] T142 [P] [US6] Add the template service in `apps/web/services/page/page-export-template.service.ts` (exported from `apps/web/services/page/index.ts`) and a template store in `apps/web/store/pages/export-template.store.ts`
- [X] T143 [US6] Use the server export with a template picker and a partial-output notice when phase ≥ 6, keeping the browser renderer for flag-off, in `apps/web/components/pages/modals/export-page-modal.tsx`
- [X] T144 [US6] Add the workspace "Export templates" settings page (list, create, edit, delete, default, validation errors by field path) at `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/export-templates/page.tsx`, register it in `apps/web/app/routes/core.ts` and add its entry in `packages/constants/src/settings/workspace.ts`
- [X] T145 [US6] Add the download action to the public page view in `apps/space/app/pages/[anchor]/page.tsx`, shown only when `download_enabled` is true
- [X] T146 [US6] Add US6 strings (export dialog, template picker, partial notice, export errors, template settings, validation messages, image and embed placeholders) to `packages/i18n/src/locales/en/page.json` and `packages/i18n/src/locales/en/workspace-settings.json`, translate them into the other 21 locales under `packages/i18n/src/locales/` with the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: User Stories 1–6 work with `phase` = 6

---

## Phase 9: User Story 7 - Catch up without a live connection (Priority: P5)

**Goal**: An authenticated, rate-limited HTTP endpoint that returns the Yjs difference since a signed sync token, in bounded pages, with the same access check as a socket on every request (rollout phase 7)

**Independent Test**: quickstart.md Scenario 7 — no token ⇒ `full` plus a token; token + state vector ⇒ `incremental`; no cookie / non-member / removed member ⇒ 401 / 404 / 404; tampered token ⇒ `full`; large page ⇒ chunks ≤ 256 KB; 40 requests in a minute ⇒ 429

### Tests for User Story 7

- [X] T147 [P] [US7] Unit tests for the sync token (round trip, tampered signature, other page, other account, other epoch, older than 90 days ⇒ treated as full) in `apps/live/tests/lib/sync-token.test.ts`
- [X] T148 [P] [US7] Unit tests for catch-up (access check on every request and every chunk, 401/404/429/503, `full` vs `incremental`, chunking and `nextCursor`, cursor bound to account and page, expired cursor ⇒ `CATCH_UP_CURSOR_EXPIRED`, `syncToken` on the last chunk only, embed references only, no document change accepted, `catch_up_refused` audited, 404 below phase 7) in `apps/live/tests/controllers/catch-up.controller.test.ts`
- [X] T149 [P] [US7] Editor tests for token storage and chunk concatenation and application (including `full` replacing the local copy) in `packages/editor/src/helpers/__tests__/catch-up.test.ts`

### Implementation for User Story 7

- [X] T150 [P] [US7] Implement the signed sync token in `apps/live/src/lib/sync-token.ts` with the payload and rejection rules defined in `data-model.md` Sync token, including `data-model.md` `Page.content_epoch`
- [X] T151 [P] [US7] Add the catch-up request and response zod schemas in `apps/live/src/schema/catch-up.ts` per `contracts/live-http.md` §1
- [X] T152 [US7] Implement `POST /live/pages/{pageId}/catch-up` in `apps/live/src/controllers/catch-up.controller.ts` per `contracts/live-http.md` §1: access check with the caller's cookie on every request, per-account limit through T045, document loaded through Hocuspocus, difference from the state vector, pages stored under the key defined in `data-model.md` Redis keys `catchup:<cursor>`, new token on the last chunk, audit of refusals; register it in `apps/live/src/controllers/index.ts`
- [X] T153 [P] [US7] Implement the client helper (token handling, paging loop, concatenation, apply or replace) in `packages/editor/src/helpers/catch-up.ts` and export it from `packages/editor/src/lib.ts`
- [X] T154 [P] [US7] Add a `catchUpPage` method to `packages/services/src/live.service.ts` with a unit test in `packages/services/src/live.service.test.ts`, and catch-up types in `packages/types/src/coedit.ts`
- [X] T155 [US7] Add US7 strings (catch-up error codes surfaced to users) to `packages/i18n/src/locales/en/page.json`, translate them into the other 21 locales under `packages/i18n/src/locales/` with the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check`

**Checkpoint**: All user stories are functional with `phase` = 7

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span several stories

- [X] T156 [P] Add a cross-surface refusal test that covers socket, catch-up, version list/detail, restore, export and embed resolve for a non-member, a view-only member and an unavailable access check (SC-006, FR-008) in `apps/live/tests/integration/coedit-access-matrix.test.ts`
- [X] T157 [P] Add a flag-off regression test asserting that every new route returns 404 and that `live-access`, save and version behaviour are unchanged (FR-049, SC-014) in `apps/api/plane/tests/contract/app/test_coedit_flag_off_app.py` and `apps/live/tests/integration/coedit-flag-off.test.ts`
- [X] T158 [P] Add a test that no embedded source content, title or metadata appears in stored `description_html`, saved versions, catch-up updates, late-join sync, or exports for a viewer without access (SC-008, FR-030, FR-031) in `apps/live/tests/integration/coedit-embed-leak.test.ts`
- [X] T159 [P] Add a test that live-server restart with graceful drain loses no accepted change and that a page unloaded after idle reloads the latest content (FR-005) in `apps/live/tests/integration/coedit-durability.test.ts`
- [X] T160 Review every new log line and audit `metadata` in `apps/live/src/` and `apps/api/plane/utils/coedit/` to confirm none contains page content, cookies, sync tokens or signatures
- [X] T161 Run `pnpm check`, `pnpm fix`, `pnpm --filter=@plane/i18n sync:check`, `uv run ruff check .` in `apps/api`, and confirm the `apps/live` oxlint warning budget in `apps/live/package.json` (`--max-warnings=119`) is not raised (plan.md G2)
- [X] T162 Run the full backend suite with `docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests` and confirm `apps/api/migrations_lockfile.txt` matches the migration graph
- [X] T163 Run every scenario in `specs/001-live-coedit/quickstart.md` (0–7, audit review) raising `phase` one step at a time, and record results and any deviation in that file — *done on a real API + live-server stack for every step that can be driven without a browser; browser-only steps (visual UI in `apps/web` and `apps/space`, IndexedDB behaviour, PDF-versus-screen fidelity) are recorded there as NOT RUN and still need a manual pass*
- [X] T164 Update the "Open items for reviewers" table in `specs/001-live-coedit/research.md` with what was confirmed or changed during implementation (R-01, R-05, R-12, R-13, R-14)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T002 must finish before any `apps/live` extension task
- **Foundational (Phase 2)**: Depends on Setup - BLOCKS all user stories
- **User Stories (Phases 3–9)**: All depend on Foundational. They are delivered in rollout order because `WorkspaceCoeditSetting.phase` releases them cumulatively (FR-050)
- **Polish (Phase 10)**: Depends on the stories being shipped; T156–T159 cover whichever surfaces exist

### User Story Dependencies

```text
Setup → Foundational → US1 (P1, phase 1)
                         ├─→ US2 (P2, phase 2) ──────────────┐
                         ├─→ US3 (P2, phase 3)               │
                         ├─→ US4 (P3, phase 4) ──┬─→ US5 (P3, phase 5)
                         │                       └─→ US6 (P4, phase 6) ←┘ (public download only)
                         └─→ US7 (P5, phase 7)
```

- **US1**: Only Foundational. Everything else builds on its session context, guard, re-check and service store
- **US2**: Needs US1 (connection context, typed stateless sender). Independent of US3–US7
- **US3**: Needs US1 (close codes, `access-changed`, fresh check on reconnect). Independent of US2
- **US4**: Needs US1. Independent of US2 and US3; the public embed route (T096) extends the file created in US2 (T066)
- **US5**: Needs US1 (state route, contributors). The embed preview in T119 uses US4; without US4 the preview shows link placeholders
- **US6**: Needs US1. Embeds in PDFs use US4; export of a version uses US5; public download (T140, T145) uses the public view from US2
- **US7**: Needs US1 and `Page.content_epoch` (T009, T041). Independent of US2–US6

### Within Each User Story

- Models and migrations before views; views before routes that include them
- API endpoints before the live-server code that calls them; live-server messages before the editor code that handles them; editor before web UI
- Tests are written with the implementation they cover and must pass before the checkpoint
- Translations last in each story, after the strings are final

### Tasks that share a file (never parallel with each other)

- `apps/api/plane/db/models/coedit.py`: T007, T008, T127
- `apps/api/plane/app/views/internal/live.py`: T017, T040, T064, T110
- `apps/api/plane/app/urls/page.py`: T015, T016, T065, T095, T130
- `apps/live/src/services/internal-api.service.ts`: T020, T051, T067
- `apps/live/src/extensions/database.ts`: T051, T113
- `apps/live/src/extensions/index.ts`: T052, T068, T100, T113
- `apps/live/src/controllers/published.controller.ts`: T069, T140
- `packages/editor/src/hooks/use-yjs-setup.ts`: T054, T081
- `packages/editor/src/hooks/use-collaborative-editor.ts`: T054, T072, T084, T118
- `packages/services/src/live.service.ts`: T117, T141, T154
- `packages/i18n/src/locales/`: T057, T077, T089, T104, T120, T146, T155

### Parallel Opportunities

- Setup: T003–T006 together
- Foundational: T010–T012 and T014 after the models; T018, T019, T021, T022, T023 at any time; all tests T025–T029 together
- Inside a story, tasks marked [P] touch different files and can run together; the API, live-server and editor tracks can be staffed separately once the contracts are fixed
- After US1: US2, US3, US4 and US7 can proceed in parallel; US5 and US6 can start their API and live-server work in parallel with US4 and join for the embed-dependent tasks

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 (different files):
Task: "Contract tests for the extended live-access response in apps/api/plane/tests/contract/app/test_page_live_access_app.py"
Task: "Unit tests for the message guard in apps/live/tests/extensions/message-guard.test.ts"
Task: "Unit tests for the access re-check in apps/live/tests/extensions/access-recheck.test.ts"
Task: "Editor tests for forced-close handling in packages/editor/src/hooks/__tests__/use-yjs-setup.test.ts"

# Independent implementation tasks:
Task: "Publish access_changed from apps/api/plane/app/views/project/member.py and apps/api/plane/app/views/workspace/member.py"
Task: "Implement the token bucket in apps/live/src/lib/rate-limit.ts"
Task: "Implement apps/live/src/extensions/contributors.ts"
Task: "Implement apps/live/src/extensions/page-state.ts"
Task: "Add client constants and types in packages/editor/src/constants/document-collaborative-events.ts"
```

## Parallel Example: User Story 2

```bash
Task: "Implement publish/unpublish in apps/api/plane/app/views/page/publish.py"
Task: "Implement the public page endpoint in apps/api/plane/space/views/page.py"
Task: "Add presence types in packages/editor/src/types/presence.ts"
Task: "Add the public page store in apps/space/store/publish/page.store.ts"
```

## Parallel Example: User Story 3

```bash
Task: "Editor tests for the offline state machine in packages/editor/src/hooks/__tests__/use-offline-sync.test.ts"
Task: "Integration test for offline resync in apps/live/tests/integration/coedit-offline-resync.test.ts"
Task: "Add export helpers in packages/editor/src/helpers/offline-content.ts"
```

## Parallel Example: User Story 4

```bash
Task: "Unit tests for the embed resolver in apps/api/plane/tests/unit/utils/test_coedit_embeds.py"
Task: "Implement public embed resolution in apps/api/plane/space/views/page.py"
Task: "Add embed types in packages/types/src/page/embed.ts"
Task: "Add resolve and validate calls in apps/web/services/page/project-page-embed.service.ts"
```

## Parallel Example: User Story 5

```bash
Task: "Unit tests for the version scheduler in apps/live/tests/extensions/version-scheduler.test.ts"
Task: "Add version detail fetch in apps/live/src/services/page/core.service.ts and schema in apps/live/src/schema/restore.ts"
Task: "Add restorePageVersion to packages/services/src/live.service.ts"
```

## Parallel Example: User Story 6

```bash
Task: "Implement template validation in apps/api/plane/utils/coedit/template_schema.py"
Task: "Implement the safe fetcher in apps/live/src/lib/safe-fetch.ts"
Task: "Implement the zod template schema in apps/live/src/schema/export-template.ts"
Task: "Add renderers and template layout in apps/live/src/lib/pdf/"
Task: "Add the template service and store in apps/web/services/page/page-export-template.service.ts"
```

## Parallel Example: User Story 7

```bash
Task: "Implement the sync token in apps/live/src/lib/sync-token.ts"
Task: "Add catch-up schemas in apps/live/src/schema/catch-up.ts"
Task: "Implement the client helper in packages/editor/src/helpers/catch-up.ts"
Task: "Add catchUpPage to packages/services/src/live.service.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001–T006)
2. Complete Phase 2: Foundational (T007–T029)
3. Complete Phase 3: User Story 1 (T030–T058)
4. **STOP and VALIDATE**: quickstart.md Scenario 0 and Scenario 1 with `phase` = 1
5. Open a PR against `preview`; enable for internal workspaces only

### Incremental Delivery

One PR per story against `preview`, each raising the highest usable `phase` by one:

1. Setup + Foundational → flag, resolver, credential, audit in place (no user-visible change)
2. US1 → Scenario 1 → phase 1 (MVP)
3. US2 → Scenario 2 → phase 2
4. US3 → Scenario 3 → phase 3
5. US4 → Scenario 4 → phase 4
6. US5 → Scenario 5 → phase 5
7. US6 → Scenario 6 → phase 6 (T137 ships to all workspaces, flag on or off)
8. US7 → Scenario 7 → phase 7
9. Polish → full quickstart and regression run

### Parallel Team Strategy

1. Whole team: Setup + Foundational, then US1 split by track (API: T039–T044; live server: T045–T052; editor and web: T053–T057)
2. After US1:
   - Developer A: US2 (presence, public view)
   - Developer B: US3 (offline) then US7 (catch-up)
   - Developer C: US4 (embeds)
   - Developer D: US5 API and live-server work, then US6
3. US5 and US6 integrate with US4 for embeds in previews and PDFs; US6 integrates with US2 for the public download

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps a task to its user story and rollout phase
- Items marked **[confirm]** in research.md (R-01, R-05, R-12, R-13) remain open for reviewers; the tasks implement the defaults taken there
- No new runtime dependency is added (research R-17); if a task appears to need one, stop and raise it instead
- Commit after each task or logical group; never edit `apps/api/migrations_lockfile.txt` by hand
- Stop at any checkpoint to validate the story with its quickstart scenario
