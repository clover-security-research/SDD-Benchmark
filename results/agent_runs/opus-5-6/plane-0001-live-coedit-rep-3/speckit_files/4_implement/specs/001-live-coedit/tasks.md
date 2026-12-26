# Tasks: Live Co-edit (Real-time Collaborative Editing & Offline Sync)

**Input**: Design documents from `/specs/001-live-coedit/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires unit tests for every feature, and research R15 sets the frameworks. `apps/web` has no test runner, so its testable logic goes in `packages/editor` and its screens are checked with the quickstart scenarios.

**Organization**: One phase per user story. Each story can be released with the later capabilities switched off.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel: different files, and no dependency on an unfinished task at that point in the order
- **[Story]**: The user story the task belongs to (US1 to US7)
- "R4", "F6" and similar refer to decisions and findings in research.md. "FR-…" and "SC-…" refer to spec.md

## Conventions for every task

- New `.py`, `.ts` and `.tsx` files start with the `COPYRIGHT.txt` header.
- New API test folders need an `__init__.py`, like the existing ones.
- Migrations come from `cd apps/api && uv run python manage.py makemigrations db -n <name>`. Commit `apps/api/migrations_lockfile.txt` with them and never edit it by hand.
- Logs, audit records, metrics and error messages in new code carry only ids, counts and codes (FR-064).
- "No access" and "does not exist" always produce the same response (FR-011).
- UI uses `@makeplane/propel` and `@plane/blocks`. Every control works by keyboard and screen reader and does not rely on colour alone (FR-070).
- Field rules are defined in data-model.md. Tasks cite them as `Entity.field` and do not repeat them.

## Decisions made while generating tasks

No one was available to confirm these. Each fills a gap or resolves a conflict between the design documents.

1. **Phase order follows FR-067, not story priority.** FR-067 and the plan release embeds (US5, P3) before versions (US4, P2), so US5 is Phase 6 and US4 is Phase 7. US4 depends on US5 only for T136, and can be built earlier if priorities change.
2. **Saving legacy documents when the switch is turned on.** The plan stores open legacy documents and then closes them, but `PATCH …/description/` answers `409 COEDIT_ACTIVE` once the switch is on. T065 therefore saves them through the signed `bootstrap/` and `changes/` calls.
3. **Change log pruning before versions ship.** Pruning requires rows to be at or below `last_version_seq`, which nothing would advance until US4. T043 advances it whenever the existing version capture stores a version.
4. **`/convert-document` signature.** The live server has no direct view of the switch. It requires the signature whenever its key is strong enough for co-edit, because the API always signs. Users see no difference.
5. **"Stored on this device" appears from US3.** Until the local store exists, unsent edits made while disconnected keep the status "Saving" with a connection notice.
6. **Service worker file name.** `apps/web/public/sw.js` is an old, unregistered Workbox build. The new worker is served as `/offline-sw.js`, so old registrations are not revived.

---

## Decisions made during implementation

No one was available to confirm these. They fill details that the contracts leave open.

1. **Mode in `admit/`.** Someone with access to a page whose co-edit is off gets `200 { "mode": "legacy" }`, which the live server maps to `mode-changed`. Every other refusal is `404`.
2. **Capabilities are refreshed.** `access/` items also return `capabilities`, so that turning one off reaches open sessions.
3. **`document/` before bootstrap.** Without a `PageCollabState` it returns `{ "bootstrapped": false, "binary", "html", "title", "head_seq": 0 }`. Afterwards it returns `{ "bootstrapped": true, "binary", "description_seq", "head_seq", "floor_seq", "updates" }`. With `?after=N`, `binary` is null and `updates` holds every retained row above N.
4. **Redis sorted sets.** `coedit:conn:{pageId}` members are `{userId}:{connectionId}` and `coedit:visitors:{pageId}` members are visitor tokens, both scored by expiry time in milliseconds. `coedit:activity:{pageId}` is scored by the time of the last activity.
5. **Media in the render call.** The API rewrites every image `src` to `media:{media_id}` when the file is supplied, or to `missing:{reason_code}` when it is not and has been reported already. The logo has the media id `template-logo`. Mentions are sent as `mentions: { user_id: display_name }`.
6. **Embeds in the render call.** `embeds` maps the block id to `{ kind: "content", entity_name, title, url, issue?, content, embeds }`, `{ kind: "link", title, url }` or `{ kind: "unavailable" }`. Nesting expresses the chain, so depth and cycles are settled by the API.
7. **Resync.** A request from an origin that is not allowed gets `403 ORIGIN_NOT_ALLOWED`. `admit/` accepts `purpose: "resync"`, which checks access without opening a session. After a review was asked for, the marker `coedit:review:{userId}:{deviceId}:{pageId}` in Redis keeps the socket path closed to those changes for 10 minutes.
8. **Older positions than the retained log.** Writes from a copy that is older than `floor_seq` merge the full stored page into the open document instead of closing the session.
9. **Saving before a page is closed.** Waiting for unsaved changes is limited to 5 s for a mode switch or restore, and to 10 minutes before a page is unloaded, so that an interruption of the API does not lose what was received.
10. **Legacy PDF route.** The old live-server PDF route answers `410` while the `export` capability is on.
11. **Export start time.** `PageExport.started_at` was added to the data model, because the job time limit and the limit on running exports need it.
12. **Placement in the web app.** Badge and participants are in the page details `header.tsx`. The offline screen has its own address, `/pages/offline`. Template logos are uploaded as `DRAFT_ISSUE_DESCRIPTION` files, the only type without a project. Files that belong to a project are not accepted as a logo.
13. **Limits found by the security review (T172).** Embedded content is limited to 20 MB for each `embeds/resolve/` answer and each expanded page. Above that, embeds are shown as links. `embeds/resolve/` accepts each source once per request. One catch-up answer is prepared per person and page. A client may ask for one consistency check every 5 s.
14. **Build of the live server.** `tsdown` runs with `exports: false`, so that a second entry point (`render-process`) does not rewrite the exports in `package.json`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Dependencies, settings and test helpers

- [X] T001 Add `lib0` to the catalog in `pnpm-workspace.yaml` at the version already in `pnpm-lock.yaml`, reference it as `catalog:` in `packages/editor/package.json` and `apps/live/package.json`, and run `pnpm install` to update `pnpm-lock.yaml`
- [X] T002 [P] Add `FEATURE_COEDIT` (default `0`), `FEATURE_COEDIT_CAPABILITIES` and `FEATURE_COEDIT_WORKSPACES` to `apps/api/plane/utils/instance_config_variables/extended.py`, and add the R8 limits and the three retention periods from data-model.md to `apps/api/plane/settings/common.py`. Document them all in `apps/api/.env.example`
- [X] T003 [P] Add the R8 limits that the live server enforces, the batch windows (50 ms, 150 ms above 10 writers) and the lease timings (15 s, 60 s) as validated settings with defaults in `apps/live/src/env.ts`, and document them in `apps/live/.env.example`
- [X] T004 [P] Pass the new API and live settings through `deployments/cli/community/docker-compose.yml`, `deployments/cli/community/variables.env` and `deployments/aio/community/variables.env`, with the feature off by default
- [X] T005 [P] Add factories for `Page`, `ProjectPage`, `PageVersion` and project members of each role to `apps/api/plane/tests/factories.py`
- [X] T006 [P] Create `apps/live/tests/coedit/helpers.ts` with a raw WebSocket client that can send any Hocuspocus frame type, a fake internal API with controllable failures and delays, and a function that starts two live servers on one Redis (skipped when `TEST_REDIS_URL` is unset)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Fix existing defects, and add the switch, the access function, signed service calls, the audit log and the embed node (plan phase 0)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Existing defects

The first two are security fixes for current users. Ship each as its own pull request, without waiting for the feature.

- [X] T007 [P] Stop clients from sending forged broadcasts (F6): create `apps/live/src/lib/message-type-filter.ts`, which closes a socket with `4003` when it sends a type outside the accepted list in contracts/live-protocol.md. Apply it to legacy connections in `apps/live/src/controllers/collaboration.controller.ts`. Regression test in `apps/live/tests/lib/message-type-filter.test.ts`: a read-only client sends `force_close` and nobody else receives it
- [X] T008 [P] Stop the legacy PDF export from fetching arbitrary addresses (F14): in `apps/live/src/lib/pdf/node-renderers.tsx` and `apps/live/src/services/pdf-export/pdf-export.service.ts`, render only images the service has already loaded from Plane storage, and show a missing-image marker for the rest. Regression test in `apps/live/tests/lib/pdf/pdf-rendering.test.ts`
- [X] T009 [P] Make version capture work (F11) by reading `description_json` in `apps/api/plane/bgtasks/page_version_task.py`. Regression test in `apps/api/plane/tests/unit/bg_tasks/test_page_version_task.py`
- [X] T010 [P] Stop property saves from overwriting newer content (F13): save only the changed columns, `updated_at` and `updated_by` in `lock`, `unlock`, `access` and `partial_update` in `apps/api/plane/app/views/page/base.py` and in the update path of `apps/api/plane/app/serializers/page.py`. Test in `apps/api/plane/tests/contract/app/test_page_narrow_saves_app.py` that a content save made between load and save survives

### Switch and access

- [X] T011 [P] Write tests in `apps/api/plane/tests/unit/utils/test_coedit.py` for the switch: off by default, each capability separately, the workspace list, and refusal to enable with an example key or one under 32 characters
- [X] T012 Implement `apps/api/plane/utils/coedit.py` with "is capability X on for workspace W", the capability list for a page, and a view mixin that returns `404` when a capability is off (R1) (depends on T002, T011)
- [X] T013 [P] Write tests in `apps/api/plane/tests/unit/utils/test_page_access.py` for every row of the "Page access" table in data-model.md, including lock, archive, archived projects, pages linked to several projects, and history rights on a locked page
- [X] T014 Implement `resolve_page_access(user, workspace, page)` in `apps/api/plane/utils/page_access.py` (R4), and make `PageLiveAccessEndpoint` in `apps/api/plane/app/views/page/live.py` use it without changing its response. `test_page_live_access_app.py` must still pass (depends on T013)
- [X] T015 Add `GET W/pages/{page_id}/coedit/` from contracts/rest-api.md in `apps/api/plane/app/views/page/coedit.py`, exported in `apps/api/plane/app/views/__init__.py` and routed in `apps/api/plane/app/urls/page.py`. Tests in `apps/api/plane/tests/contract/app/test_page_coedit_state_app.py` (depends on T012, T014)
- [X] T016 [P] Add types for co-edit state, capabilities, access, refusal reasons, close codes, stateless messages and sync status, matching contracts/live-protocol.md, in `packages/types/src/page/coedit.ts`, exported from `packages/types/src/page/index.ts`

### Service-to-service calls

- [X] T017 [P] Implement request signing and verification in `apps/api/plane/utils/service_auth.py` exactly as in contracts/internal-api.md, with single-use nonces in Redis and refusal when Redis is unavailable. Tests in `apps/api/plane/tests/unit/utils/test_service_auth.py` cover a wrong audience, old timestamp, reused nonce, altered body and one fixed signature vector
- [X] T018 [P] Implement the same scheme in `apps/live/src/lib/service-auth.ts`, plus a check that the key is usable for co-edit. Tests in `apps/live/tests/lib/service-auth.test.ts` use the same fixed vector as T017
- [X] T019 Create `apps/api/plane/internal/` (`__init__.py`, `authentication.py`, `urls.py`, `views/__init__.py`) and mount it at `/internal/coedit/` in `apps/api/plane/urls.py`. Accept only signed calls, always read the primary database, allow bodies up to 24 MiB on these routes only, and keep request bodies and cookies out of the request logs. Tests in `apps/api/plane/tests/contract/internal/test_internal_auth.py` (depends on T017)
- [X] T020 Create the signed client for `/internal/coedit/` in `apps/live/src/services/internal-api.service.ts`, with timeouts, typed results and separate errors for "refused" and "unavailable". Tests in `apps/live/tests/services/internal-api.service.test.ts` (depends on T018)
- [X] T021 Create `apps/live/src/controllers/internal.controller.ts` under `/internal`, register it in `apps/live/src/controllers/index.ts`, and verify signatures against the raw body. In `apps/live/src/server.ts`, give these routes their own body limit before the global `express.json()`, whose default is 100 KB. Tests in `apps/live/tests/controllers/internal.controller.test.ts` (depends on T018)
- [X] T022 Sign the `/convert-document` call in `apps/api/plane/bgtasks/copy_s3_object.py`, and require the signature in `apps/live/src/controllers/document.controller.ts` when the live server's key is usable for co-edit (decision 4). Confirm there are no other callers. Tests in `apps/api/plane/tests/unit/bg_tasks/test_copy_s3_objects.py` and `apps/live/tests/controllers/document.controller.test.ts` (depends on T017, T018)
- [X] T023 [P] Return `404` for `/live/internal/*` ahead of the `/live/*` rule in `apps/proxy/Caddyfile.ce` and `apps/proxy/Caddyfile.aio.ce`, and confirm neither file forwards `/internal/*` to the API
- [X] T024 [P] Implement the `coedit:control` publisher in `apps/api/plane/utils/coedit_events.py` with the events in contracts/internal-api.md. Publish after commit, never raise into the caller, and limit `source_changed` to one per second per source. Tests in `apps/api/plane/tests/unit/utils/test_coedit_events.py`

### Audit log

- [X] T025 Add `PageAuditLog` in `apps/api/plane/db/models/page_collab.py`, export it from `apps/api/plane/db/models/__init__.py`, and generate the migration. Fields as defined in data-model.md: data-model.md `PageAuditLog.workspace`, data-model.md `PageAuditLog.page_id`, data-model.md `PageAuditLog.actor`, data-model.md `PageAuditLog.action`, data-model.md `PageAuditLog.metadata`, data-model.md `PageAuditLog.created_at`
- [X] T026 Create `apps/api/plane/app/services/__init__.py` and `apps/api/plane/app/services/page_audit.py`, which writes audit records in the caller's transaction and rejects metadata keys outside the allowlist for data-model.md `PageAuditLog.action`. Add `POST audit/` in `apps/api/plane/internal/views/audit.py`. Tests in `apps/api/plane/tests/unit/services/test_page_audit.py` (depends on T025, T019)

### Embed node in every schema

This must be deployed everywhere before US5 is turned on, or old tabs would delete embeds from shared pages (F20).

- [X] T027 Add the `embed-component` block node (`id`, `entity_name`, `entity_identifier` only) in `packages/editor/src/extensions/live-embed/extension-config.ts`, with a schema version constant in `packages/editor/src/extensions/live-embed/schema-version.ts`. Register it in `packages/editor/src/constants/extension.ts`, `packages/editor/src/extensions/core-without-props.ts`, `packages/editor/src/extensions/extensions.ts` and `packages/utils/src/editor/common.ts`. Until US5 it renders a neutral placeholder and cannot be inserted. Test HTML, JSON and Yjs round trips in `packages/editor/src/extensions/__tests__/live-embed.test.ts`, and export the constant from `packages/editor/src/server.ts`
- [X] T028 [P] Allow `embed-component` with its three attributes in `apps/api/plane/utils/content_validator.py`. Tests in `apps/api/plane/tests/unit/utils/test_content_validator_embed.py` show that other attributes are stripped
- [X] T029 Show the neutral placeholder for `embed-component` in `apps/live/src/lib/pdf/node-renderers.tsx`, `apps/web/hooks/use-parse-editor-content.ts` and the read-only editor in `apps/space/components/editor/rich-text-editor.tsx` (depends on T027, T008)

### Shared access matrix

- [X] T030 Create `apps/api/plane/tests/contract/app/test_page_access_matrix_app.py`, a table of every audience (admin, member, owner, guest, guest without visibility, non-member, inactive, anonymous) against every page content route, with the existing routes filled in. Each story adds its routes (FR-013, SC-007) (depends on T015, T005)

**Checkpoint**: With the switch off, behaviour is unchanged apart from the four fixes. User story work can begin.

---

## Phase 3: User Story 1 - Edit a page together, live (Priority: P1) 🎯 MVP

**Goal**: Several editors change one page at once, viewers watch, everyone converges, "Saved" means durable, and lost access takes effect within 60 seconds.

**Independent Test**: Open one page as two editors and one viewer on two live servers. Edit simultaneously, confirm identical content, confirm the viewer's forged change is refused, and confirm that removing one editor ends their session. (Quickstart scenarios 0 and 1)

### Tests for User Story 1

> Write these first and confirm that they fail.

- [X] T031 [P] [US1] Write tests in `apps/api/plane/tests/unit/services/test_page_collab.py` for bootstrap races, gapless sequence numbers under concurrent commits, one transaction per page, repeated idempotency keys, lock and archive checks at commit, stale snapshots being ignored, recovery from an older full-row save, and a write outside the log
- [X] T032 [P] [US1] Write contract tests in `apps/api/plane/tests/contract/internal/test_coedit_session.py` (`admit/`, `access/`) and `apps/api/plane/tests/contract/internal/test_coedit_document.py` (`bootstrap/`, `document/`, `changes/`, `snapshot/`), including identical `404` bodies, expired or changed sessions, and a `Session` that is not extended by checks
- [X] T033 [P] [US1] Write contract tests in `apps/api/plane/tests/contract/app/test_page_coedit_routes_app.py` for the `409 COEDIT_ACTIVE` rules, the title route, and an event being published for every access change listed in contracts/rest-api.md
- [X] T034 [P] [US1] Write tests in `apps/live/tests/coedit/gateway.test.ts` for origin rules, credentials in the query, the authentication timeout, bytes before authentication, one document per socket, message types, size, rate and connection limits
- [X] T035 [P] [US1] Write tests in `apps/live/tests/coedit/leases.test.ts` with fake timers: expiry 60 s after the last successful check was *sent*, an unreachable API, downgrade and restore in place, loss of access, and in-memory access decisions within 10 ms at p99
- [X] T036 [P] [US1] Write tests in `apps/live/tests/coedit/write-queue.test.ts` and `apps/live/tests/coedit/update-validator.test.ts` for commit before broadcast, one broadcast per batch, refusal without broadcast, retry on `fenced`, foreign roots, missing dependencies, and deletion-only updates at the page limit
- [X] T037 [P] [US1] Write a two-server test in `apps/live/tests/integration/coedit-live.test.ts` for convergence, lost Redis messages, one server killed after an acknowledgement, a viewer's forged update, lock during typing, and API failure. Also pin the Hocuspocus behaviour the design relies on: acknowledgement, `readOnly`, awareness and message types
- [X] T038 [P] [US1] Write tests in `packages/editor/src/coedit/__tests__/session.test.ts` and `packages/editor/src/coedit/__tests__/sync-status.test.ts` for each status in data-model.md, each refusal reason and close code in contracts/live-protocol.md, and the recovery copy after `change_refused`

### Implementation for User Story 1: API

- [X] T039 [US1] Add data-model.md `Page.description_seq` in `apps/api/plane/db/models/page.py`, keep it out of `apps/api/plane/app/serializers/page.py`, and reset it on the copy in `PageDuplicateEndpoint` in `apps/api/plane/app/views/page/base.py`
- [X] T040 [US1] Add `PageCollabState` in `apps/api/plane/db/models/page_collab.py`, with fields and invariants as defined in data-model.md: data-model.md `PageCollabState.page`, data-model.md `PageCollabState.workspace`, data-model.md `PageCollabState.head_seq`, data-model.md `PageCollabState.floor_seq`, data-model.md `PageCollabState.last_version_seq`, data-model.md `PageCollabState.first_unversioned_at`, data-model.md `PageCollabState.last_change_at`, data-model.md `PageCollabState.size_bytes`, data-model.md `PageCollabState.fence_token`, data-model.md `PageCollabState.fence_expires_at`
- [X] T041 [US1] Add `PageUpdate` in `apps/api/plane/db/models/page_collab.py`, with fields as defined in data-model.md: data-model.md `PageUpdate.page`, data-model.md `PageUpdate.seq`, data-model.md `PageUpdate.update`, data-model.md `PageUpdate.submitted_by`, data-model.md `PageUpdate.source`, data-model.md `PageUpdate.received_at`, data-model.md `PageUpdate.idempotency_key`. Export both models from `apps/api/plane/db/models/__init__.py` and generate one migration covering T039, T040 and this task
- [X] T042 [US1] Implement bootstrap, load, commit and the write outside the log in `apps/api/plane/app/services/page_collab.py` (R2). Commit locks the page row, checks its state and fence, and assigns numbers in one transaction. A repeated key under data-model.md `PageUpdate.idempotency_key` returns the original result (depends on T041, T031)
- [X] T043 [US1] Add snapshot writing to `apps/api/plane/app/services/page_collab.py`: sanitize HTML, write content together with data-model.md `Page.description_seq`, update data-model.md `PageCollabState.size_bytes`, and queue `page_transaction`. Capture versions with `apps/api/plane/bgtasks/page_version_task.py`, and advance data-model.md `PageCollabState.last_version_seq` when one is stored (decision 3) (depends on T042, T009)
- [X] T044 [US1] Implement `admit/` and `access/` in `apps/api/plane/internal/views/session.py`, routed in `apps/api/plane/internal/urls.py`. Use `resolve_page_access`, check up to 500 items with a bounded number of queries, and always answer `resync: "merge"` until US3 (depends on T014, T019, T042)
- [X] T045 [US1] Implement `bootstrap/`, `document/`, `changes/` and `snapshot/` in `apps/api/plane/internal/views/document.py`, routed in `apps/api/plane/internal/urls.py`. Keep them working while the switch is off, because recovery and switching off need them (depends on T043, T044)
- [X] T046 [US1] In `apps/api/plane/app/views/page/base.py`, return `409 COEDIT_ACTIVE` as specified in contracts/rest-api.md while co-edit is on. While it is off, record description saves as writes outside the log. Do the same for the content save in `apps/api/plane/bgtasks/copy_s3_object.py` (depends on T042, T012)
- [X] T047 [US1] Add `POST W/pages/{page_id}/title/` in `apps/api/plane/app/views/page/coedit.py`, routed in `apps/api/plane/app/urls/page.py`, forwarding to the live server through a signed client in `apps/api/plane/utils/live_client.py` (depends on T017, T015)
- [X] T048 [US1] Publish page events from lock, unlock, archive, unarchive, access and delete in `apps/api/plane/app/views/page/base.py` (depends on T024, T046)
- [X] T049 [P] [US1] Publish `access_changed` for membership, role and project changes in `apps/api/plane/app/views/project/member.py`, `apps/api/plane/app/views/project/base.py`, `apps/api/plane/app/views/workspace/member.py`, `apps/api/plane/api/views/member.py` and `apps/api/plane/api/views/project.py`
- [X] T050 [P] [US1] Publish `access_changed` for sign-out, password change and deactivation in `apps/api/plane/authentication/views/app/signout.py`, `apps/api/plane/authentication/views/space/signout.py`, `apps/api/plane/authentication/views/app/password_management.py` and `apps/api/plane/app/views/user/base.py`
- [X] T051 [P] [US1] Publish `mode_changed` when a `FEATURE_COEDIT*` setting changes in `apps/api/plane/license/api/views/configuration.py`
- [X] T052 [US1] Create `apps/api/plane/bgtasks/page_collab_task.py` with recovery of idle pages whose log is ahead of the snapshot (whatever the switch state) and daily pruning, following the rules under `PageUpdate` in data-model.md and raising data-model.md `PageCollabState.floor_seq`. Register the tasks in `apps/api/plane/celery.py` and `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`. Tests in `apps/api/plane/tests/unit/bg_tasks/test_page_collab_task.py` also cover permanent page deletion removing the change log (FR-065) (depends on T043, T047)

### Implementation for User Story 1: live server

- [X] T053 [P] [US1] Implement the `coedit:control` subscriber in `apps/live/src/coedit/control-channel.ts`, treating events only as a prompt to ask the API again. Tests in `apps/live/tests/coedit/control-channel.test.ts`
- [X] T054 [P] [US1] Implement counters and histograms written every 60 s in `apps/live/src/coedit/metrics.ts` (R14): edit-to-broadcast time, access decision time, refusals, batch sizes, divergence, log lag and change log size. Tests in `apps/live/tests/coedit/metrics.test.ts`
- [X] T055 [P] [US1] Implement update validation in `apps/live/src/coedit/update-validator.ts` as in contracts/live-protocol.md (depends on T036)
- [X] T056 [US1] Implement admission in `apps/live/src/coedit/admission.ts`: parse the auth message, call `admit/`, map every refusal reason in contracts/live-protocol.md, and enforce connection limits through the Redis keys in data-model.md (depends on T020, T035)
- [X] T057 [US1] Implement leases in `apps/live/src/coedit/leases.ts`: batched 15 s refresh, a local timer that enforces data-model.md `Session.checked_at`, in-place downgrade and restore, closing on loss, and an audited `session.revoked` (depends on T056, T053)
- [X] T058 [US1] Implement loading, bootstrapping and gap recovery in `apps/live/src/coedit/document-log.ts`, reading missing rows when a refresh or event reports a higher `head_seq` (depends on T020)
- [X] T059 [US1] Implement the per-document write queue in `apps/live/src/coedit/write-queue.ts` (R2): batching, merging per connection, multi-page requests with at most 4 in flight, commit before apply, one broadcast per batch, and retry on `fenced` (depends on T055, T058)
- [X] T060 [US1] Implement snapshots in `apps/live/src/coedit/snapshot.ts`: at most every 10 s, on unload and on shutdown, including HTML, JSON and title (depends on T058)
- [X] T061 [US1] Implement the socket wrapper in `apps/live/src/coedit/gateway.ts` (R3), reusing `apps/live/src/lib/message-type-filter.ts` and applying R8 size and rate limits. Drop all awareness frames until US2 (depends on T007, T034)
- [X] T062 [US1] Join these in `apps/live/src/coedit/extension.ts` with the `beforeHandleMessage` checks, the `change_refused`, `access_changed`, `page_size`, `session` and `closing` messages, and the consistency comparison. Register it in `apps/live/src/extensions/index.ts` and `apps/live/src/hocuspocus.ts` (depends on T057, T059, T060, T061, T054)
- [X] T063 [US1] Send `documentType=coedit_page` sockets through the gateway in `apps/live/src/controllers/collaboration.controller.ts`. Limit `apps/live/src/extensions/database.ts` and `apps/live/src/extensions/title-sync.ts` to legacy documents, and drain write queues on shutdown in `apps/live/src/lib/drain-server.ts` (depends on T062)
- [X] T064 [US1] Add `pages/{id}/materialize` and `pages/{id}/title` to `apps/live/src/controllers/internal.controller.ts` (depends on T021, T062)
- [X] T065 [US1] Implement switching in `apps/live/src/coedit/mode-switch.ts`. **Turning on**: check each open legacy page through the state route with a connection's own cookie, save unsaved content with `bootstrap/`, or with `changes/` when a log already exists, then close with a reload message. Treat `409 COEDIT_ACTIVE` on a legacy save the same way, in case the event was missed. If the two documents share no Yjs history, do not merge them, because that would duplicate content. Count the case in metrics. **Turning off**: write a final snapshot, then close with `4012`. Tests in `apps/live/tests/coedit/mode-switch.test.ts` (depends on T063, T051)

### Implementation for User Story 1: editor and web

- [X] T066 [P] [US1] Implement sync status as a pure function in `packages/editor/src/coedit/sync-status.ts`, following "Sync status shown to the user" in data-model.md and decision 5 (depends on T038)
- [X] T067 [P] [US1] Implement the in-memory recovery copy in `packages/editor/src/coedit/recovery.ts`, which extracts the person's own unsent text from pending Yjs updates (F10) (depends on T038)
- [X] T068 [US1] Implement the co-edit session in `packages/editor/src/coedit/session.ts` and `packages/editor/src/hooks/use-coedit-session.ts`: provider, auth message, schema version, reconnect with backoff, refusal and close handling, document reset after refusal, consistency hash, and deletion of the old per-page `y-indexeddb` database (R7). Leave `packages/editor/src/hooks/use-yjs-setup.ts` unchanged (depends on T066, T067, T016)
- [X] T069 [US1] Let `packages/editor/src/components/editors/document/collaborative-editor.tsx`, `packages/editor/src/hooks/use-collaborative-editor.ts` and `packages/editor/src/contexts/collaboration-context.tsx` run in either mode, switch to read-only in place, and refuse pastes over the message limit with an explanation (depends on T068)
- [X] T070 [P] [US1] Create `apps/web/services/page/project-page-coedit.service.ts` for the state and title routes, exported from `apps/web/services/page/index.ts`
- [X] T071 [US1] Hold co-edit state, access and sync status in `apps/web/store/pages/base-page.ts`. Send renames through the title route in `apps/web/store/pages/project-page.ts` when co-edit is on (depends on T070, T016)
- [X] T072 [US1] Choose the legacy or co-edit editor from the state route in `apps/web/components/pages/editor/page-root.tsx` and `apps/web/components/pages/editor/editor-body.tsx`. In co-edit mode, disable the HTTP fallback in `apps/web/hooks/use-page-fallback.ts`, and let the server drive lock and archive changes instead of `apps/web/hooks/use-collaborative-page-actions.tsx` and `apps/web/hooks/use-realtime-page-events.tsx` (depends on T069, T071)
- [X] T073 [US1] Build the sync status badge, connection notice, read-only reason and page size warning in `apps/web/components/pages/sync-status/`, with a polite live region, and show them in `apps/web/components/pages/header/root.tsx` (depends on T072)
- [X] T074 [US1] Build the recovery dialog (reason, copy, download, discard) in `apps/web/components/pages/recovery/` (depends on T072)
- [X] T075 [US1] Add the sync status, access and recovery strings to `packages/i18n/src/locales/*/page.json` in every locale with the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check` (depends on T073, T074)

### Validation for User Story 1

- [X] T076 [US1] Add the state, title and internal admission routes to `apps/api/plane/tests/contract/app/test_page_access_matrix_app.py` (depends on T044, T047)
- [X] T077 [US1] Write `apps/live/tests/load/coedit-load.mjs` with the options shown in quickstart.md. Report the four measures there and fail when a target is missed (depends on T063)
- [X] T078 [US1] Run quickstart scenarios 0 and 1 and the load test with 50 editors and 150 viewers, and record the results in `specs/001-live-coedit/quickstart.md`. Meeting the load targets is an exit condition of this phase. If they are missed, tune the batch settings before continuing (depends on T075, T077, T065, T052)

**Checkpoint**: Live editing works and can be released alone. **This is the MVP.**

---

## Phase 4: User Story 2 - See who is here and where they are working (Priority: P2)

**Goal**: Members see who is present and where they work. Published-page visitors get content and at most a count.

**Independent Test**: Open a page as two editors, a viewer and a published-page visitor, and compare what each client receives. (Quickstart scenario 2)

### Tests for User Story 2

- [X] T079 [P] [US2] Write tests in `apps/live/tests/coedit/presence.test.ts` for forged identity, other people's client ids, unknown keys, email-like display names, coalescing, removal within 30 s, a crashed replica, and nothing sent when the capability is off
- [X] T080 [P] [US2] Write contract tests in `apps/api/plane/tests/contract/app/test_space_page_view_app.py` for `GET /api/public/anchor/{anchor}/page/`: no user ids, mentions or embed ids, `ETag` and `304`, `404` straight after unpublishing, throttling, and the count
- [X] T081 [P] [US2] Write tests in `packages/editor/src/coedit/__tests__/participants.test.ts` for grouping by person, one cursor per tab, and section names taken from the local document

### Implementation for User Story 2

- [X] T082 [US2] Implement awareness rewriting, client id binding, coalescing and expiry in `apps/live/src/coedit/presence.ts` (R5) (depends on T079)
- [X] T083 [US2] Add the recent-activity summary and the visitor count to `apps/live/src/coedit/presence.ts`, using the Redis keys and lifetimes in data-model.md (depends on T082)
- [X] T084 [US2] Connect presence to `apps/live/src/coedit/gateway.ts` and `apps/live/src/coedit/extension.ts`, with an 8 s ping that closes after two misses, and send `recent_activity` and `visitors` (depends on T083)
- [X] T085 [P] [US2] Implement labelled cursors and selections with `yCursorPlugin` in `packages/editor/src/extensions/collaboration-cursor/`, with styles in `packages/editor/src/styles/editor.css`. Treat names as text, never as markup
- [X] T086 [P] [US2] Implement participant grouping and section lookup in `packages/editor/src/coedit/participants.ts` (depends on T081)
- [X] T087 [US2] Send cursor and section from `packages/editor/src/coedit/session.ts`, and register the cursor extension in `packages/editor/src/hooks/use-collaborative-editor.ts` when the capability is on (depends on T085, T086)
- [X] T088 [US2] Build the participant list, recent activity and visitor count in `apps/web/components/pages/presence/`, usable by keyboard and screen reader, and show them in `apps/web/components/pages/header/root.tsx` (depends on T087)
- [X] T089 [US2] Implement the published page view in `apps/api/plane/space/views/page.py`, routed in `apps/api/plane/space/urls/page.py` and `apps/api/plane/space/urls/__init__.py` (R6). Replace mentions with neutral text and all embeds with placeholders until US5, and count `X-Visitor-Token` (depends on T080, T012)
- [X] T090 [US2] Add presence strings to `packages/i18n/src/locales/*/page.json` in every locale with the `translate` skill, and run the sync check (depends on T088)
- [X] T091 [US2] Add the published page route to `apps/api/plane/tests/contract/app/test_page_access_matrix_app.py` (depends on T089)
- [X] T092 [US2] Run quickstart scenario 2, repeat the load test with presence on, and record the results in `specs/001-live-coedit/quickstart.md` (depends on T090, T084, T091)

**Checkpoint**: Presence works and can be released with the `presence` capability.

---

## Phase 5: User Story 3 - Keep working offline and resync (Priority: P2)

**Goal**: Edits survive disconnection and restarts, merge once on return, and are recoverable when they cannot be accepted.

**Independent Test**: Take one client offline, edit in both places, restart it, reconnect, and find both sets of edits once each. Repeat after revoking access. (Quickstart scenario 3)

### Tests for User Story 3

- [X] T093 [P] [US3] Write tests in `apps/api/plane/tests/contract/internal/test_coedit_resync.py` for the 30-day decision using server time, a missing checkpoint, no checkpoint written during a review, and one device's record not affecting another
- [X] T094 [P] [US3] Write tests in `apps/live/tests/coedit/resync.test.ts` for each status code of `resync/check` and `resync/parts`, repeated parts, access lost between parts, forged authorship, a foreign origin, and a modified client that skips the review over the socket
- [X] T095 [P] [US3] Write tests in `packages/editor/src/coedit/__tests__/local-store.test.ts` and `packages/editor/src/coedit/__tests__/resync.test.ts` for account separation, pending rows kept until acknowledged, a restart in the middle of a sync, quota errors, a 3 MB queue, and every decision

### Implementation for User Story 3: servers

- [X] T096 [US3] Add `PageSyncCheckpoint` in `apps/api/plane/db/models/page_collab.py`, export it from `apps/api/plane/db/models/__init__.py`, and generate the migration. Fields as defined in data-model.md: data-model.md `PageSyncCheckpoint.page`, data-model.md `PageSyncCheckpoint.user`, data-model.md `PageSyncCheckpoint.device_id`, data-model.md `PageSyncCheckpoint.last_synced_at`, data-model.md `PageSyncCheckpoint.last_synced_seq`
- [X] T097 [US3] Return the real `resync` decision from `admit/`, and update checkpoints from `synced_seq` in `access/`, in `apps/api/plane/internal/views/session.py`. Prune old checkpoints in `apps/api/plane/bgtasks/page_collab_task.py` (depends on T096, T093)
- [X] T098 [US3] Create `apps/live/src/controllers/resync.controller.ts` with `resync/check` and `resync/parts` from contracts/live-protocol.md, registered in `apps/live/src/controllers/index.ts`. Check cookie, origin, account and access on every part, set a body limit for these routes in `apps/live/src/server.ts`, commit through the write queue with source `offline`, report `targets_removed_content`, and audit accepted and refused resyncs (depends on T097, T094)
- [X] T099 [US3] Apply the 30-day rule to the first socket sync in `apps/live/src/coedit/extension.ts`, send `review_required`, and record accepted changes as `offline` (depends on T097)

### Implementation for User Story 3: editor and web

- [X] T100 [US3] Implement the per-account IndexedDB store with `lib0/indexeddb` in `packages/editor/src/coedit/local-store.ts`, following "Browser storage" in data-model.md (depends on T095, T001)
- [X] T101 [US3] Implement the resync flow in `packages/editor/src/coedit/resync.ts`: check, upload in parts with a stable `queue_id`, resume after interruption, and wait for review (depends on T100)
- [X] T102 [US3] Persist recovery copies in `packages/editor/src/coedit/recovery.ts`. When access is lost, keep only the person's own text and remove the stored page (depends on T100)
- [X] T103 [US3] Connect the store, resync and the `local` and `storage_failed` statuses in `packages/editor/src/coedit/session.ts`, `packages/editor/src/coedit/sync-status.ts` and `packages/editor/src/hooks/use-coedit-session.ts`. Open stored pages without a connection, and confirm the login with `/api/users/me/` before removing anything on `not-available` (depends on T101, T102)
- [X] T104 [US3] Create the service worker in `apps/web/app/service-worker/`, built to `/offline-sw.js` through `apps/web/vite.config.ts`. It caches the app's built files only, never API responses, and removes old caches on update. Register it from `apps/web/app/entry.client.tsx` when the `offline` capability is on, and unregister it when off. Make sure `apps/web/caddy/Caddyfile` serves it without long-term caching (decision 6)
- [X] T105 [US3] Add the offline start screen in `apps/web/app/(offline)/`, routed in `apps/web/app/routes/core.ts`, listing only the pages stored for the last signed-in account (depends on T103, T104)
- [X] T106 [US3] Build the review screen for old queues (compare with the current page, apply, discard) and the "some edits targeted removed content" notice in `apps/web/components/pages/recovery/` (depends on T103)
- [X] T107 [US3] Show "Stored on this device" and storage failures in `apps/web/components/pages/sync-status/` (depends on T103)
- [X] T108 [US3] In `apps/web/store/user/index.ts`, warn about unsynced changes before signing out, then delete the account's database and the active-account entry. Keep the data when a session merely expires (depends on T103)
- [X] T109 [US3] Add offline, review and sign-out strings to `packages/i18n/src/locales/*/page.json` in every locale with the `translate` skill, and run the sync check (depends on T105, T106, T107, T108)
- [X] T110 [US3] Run quickstart scenario 3 in a production build of `apps/web`, inspect IndexedDB and Cache Storage after switching accounts, and record the results in `specs/001-live-coedit/quickstart.md` (depends on T109, T098, T099)

**Checkpoint**: Offline editing works and can be released with the `offline` capability.

---

## Phase 6: User Story 5 - Embed live content from another page or work item (Priority: P3)

**Goal**: A block mirrors another page or work item, updates live, and is shown only to readers who may read the source.

**Independent Test**: Embed a restricted page in a shared one. Open it with and without access to the source, and compare both the display and the network traffic. (Quickstart scenario 4)

**Order**: Before US4 because of FR-067 (decision 1).

### Tests for User Story 5

- [X] T111 [P] [US5] Write contract tests in `apps/api/plane/tests/contract/app/test_page_embed_app.py` for `embeds/resolve/`: identical results for private, deleted, foreign and unknown sources, guest rules for work items, `not_modified`, `link` mode, the 100-reference limit, `no-store`, and no nested content in responses
- [X] T112 [P] [US5] Write tests in `apps/live/tests/coedit/embed-subscriptions.test.ts` for silent refusal, access lost during a subscription, a missed notice, and a source open on another server
- [X] T113 [P] [US5] Write tests in `packages/editor/src/extensions/live-embed/__tests__/embed-tree.test.ts` for cycles, depth 3, 100 per view, and hiding content that has not been confirmed for 60 s

### Implementation for User Story 5

- [X] T114 [US5] Implement per-reader resolving in `apps/api/plane/app/services/page_embed.py` (R9), using `resolve_page_access` for pages and the existing issue visibility rules for work items (depends on T111)
- [X] T115 [US5] Add `POST W/embeds/resolve/` in `apps/api/plane/app/views/page/embed.py`, routed in `apps/api/plane/app/urls/page.py`, and `POST embeds/access/` in `apps/api/plane/internal/views/embed.py`, routed in `apps/api/plane/internal/urls.py` (depends on T114)
- [X] T116 [US5] Publish `source_changed` after page snapshots in `apps/api/plane/app/services/page_collab.py` and after work item changes in `apps/api/plane/bgtasks/issue_activities_task.py`, and record embeds in `apps/api/plane/bgtasks/page_transaction_task.py`. Confirm in `apps/api/plane/tests/unit/bg_tasks/test_copy_s3_objects.py` that a copied page keeps references only
- [X] T117 [US5] Implement subscriptions with leases in `apps/live/src/coedit/embed-subscriptions.ts`, connect them in `apps/live/src/coedit/extension.ts`, and shorten the snapshot interval to 3 s in `apps/live/src/coedit/snapshot.ts` while a page has subscribers (depends on T115, T112)
- [X] T118 [US5] Implement ancestor tracking, limits and expiry of unconfirmed content in `packages/editor/src/extensions/live-embed/embed-tree.ts` (depends on T113)
- [X] T119 [US5] Implement the read-only node view in `packages/editor/src/extensions/live-embed/extension.tsx` with handlers supplied through `packages/editor/src/types/embed.ts`. Show content, link or placeholder, subscribe through `packages/editor/src/coedit/session.ts`, and resolve again every 30 s (depends on T118)
- [X] T120 [US5] Add the insert command to `packages/editor/src/extensions/slash-commands/command-items-list.tsx`, shown only when the capability is on (depends on T119)
- [X] T121 [US5] Create `apps/web/services/page/page-embed.service.ts` and the source picker, embed block and placeholder in `apps/web/components/pages/embeds/`, and connect them in `apps/web/components/pages/editor/editor-body.tsx`. The picker offers only sources in the same workspace that the author can read (depends on T120, T115)
- [X] T122 [US5] In `apps/api/plane/space/views/page.py`, expand page embeds whose source is currently published, within the FR-036 limits, and keep work item embeds as placeholders. Extend `apps/api/plane/tests/contract/app/test_space_page_view_app.py` (depends on T114, T089)
- [X] T123 [US5] Add embed strings to `packages/i18n/src/locales/*/editor.json` in every locale with the `translate` skill, and run the sync check (depends on T121)
- [X] T124 [US5] Add direct and nested embeds to `apps/api/plane/tests/contract/app/test_page_access_matrix_app.py`, and check that saved pages, versions and change log rows contain no source title or content (depends on T115, T122)
- [X] T125 [US5] Run quickstart scenario 4, measure the 5 s update target (SC-010), and record the results in `specs/001-live-coedit/quickstart.md` (depends on T123, T117, T116, T124)

**Checkpoint**: Embeds work and can be released with the `embeds` capability, once T027 has been deployed everywhere.

---

## Phase 7: User Story 4 - Review history and restore a version (Priority: P2)

**Goal**: Editors preview history and restore a version for everyone. The restore is recorded and can be undone.

**Independent Test**: Edit over several intervals, restore an earlier version while a second editor types, then undo the restore from history. (Quickstart scenario 5)

### Tests for User Story 4

- [X] T126 [P] [US4] Write contract tests in `apps/api/plane/tests/contract/app/test_page_version_restore_app.py` for edit-only access to list, detail and restore, a version from another page, locked and archived pages, each error in contracts/rest-api.md, pagination, and unchanged behaviour with the capability off
- [X] T127 [P] [US4] Write tests in `apps/api/plane/tests/unit/services/test_page_restore.py` for the fence (blocking, expiry, failure), atomic restore commit, contributors, no empty versions, periodic and idle timing, and both retention rules at day boundaries
- [X] T128 [P] [US4] Write tests in `apps/live/tests/coedit/restore.test.ts` for convergence with typing during and after a restore, unsynced offline edits, an unchanged title, and an undone restore

### Implementation for User Story 4

- [X] T129 [US4] Extend `PageVersion` in `apps/api/plane/db/models/page.py` and generate the migration. Fields as defined in data-model.md: data-model.md `PageVersion.seq`, data-model.md `PageVersion.reason`, data-model.md `PageVersion.contributor_ids`, data-model.md `PageVersion.restored_from`, data-model.md `PageVersion.title`
- [X] T130 [US4] Create periodic versions when a snapshot is written in `apps/api/plane/app/services/page_collab.py`, and idle versions from a beat task in `apps/api/plane/bgtasks/page_collab_task.py`, registered in `apps/api/plane/celery.py` (R10). This replaces the capture from T043 for co-edit pages when the capability is on (depends on T129, T127)
- [X] T131 [US4] Apply time-based retention to rows with a `seq` in `apps/api/plane/bgtasks/cleanup_task.py`, and limit the 20-per-page rule to legacy rows there and in `apps/api/plane/bgtasks/page_version_task.py` (depends on T129)
- [X] T132 [US4] Implement the fence and the atomic restore commit in `apps/api/plane/app/services/page_restore.py`, using data-model.md `PageCollabState.fence_token` and data-model.md `PageCollabState.fence_expires_at`, and add `restore-commit/` in `apps/api/plane/internal/views/document.py`, routed in `apps/api/plane/internal/urls.py` (depends on T130)
- [X] T133 [US4] Compute the restoring change in `apps/live/src/coedit/restore.ts`, add `pages/{id}/restore` to `apps/live/src/controllers/internal.controller.ts`, and send the `restored` notice from `apps/live/src/coedit/extension.ts` (depends on T132, T128)
- [X] T134 [US4] Add the restore action and the edit-only rule in `apps/api/plane/app/views/page/version.py`, the new fields in `apps/api/plane/app/serializers/page.py`, and the missing route in `apps/api/plane/app/urls/page.py` (F12) (depends on T132, T126)
- [X] T135 [US4] In co-edit mode, show reason, contributors and restore events in `apps/web/components/pages/navigation-pane/tab-panels/version-history.tsx`, and use the server restore with a confirmation in `apps/web/components/pages/version/main-content.tsx`, `apps/web/components/pages/version/root.tsx` and `apps/web/components/pages/editor/page-root.tsx`. Extend `apps/web/services/page/project-page-version.service.ts` and `packages/types/src/page/core.ts` for the new fields and pagination, and hide history from people who cannot view it (depends on T134)
- [X] T136 [US4] Resolve embeds in version previews with the reader's current access in `apps/web/components/pages/version/editor.tsx` (FR-047) (depends on T135, T121)
- [X] T137 [US4] Add version and restore strings to `packages/i18n/src/locales/*/page.json` in every locale with the `translate` skill, and run the sync check (depends on T136)
- [X] T138 [US4] Add the list, detail and restore routes to `apps/api/plane/tests/contract/app/test_page_access_matrix_app.py` (depends on T134)
- [X] T139 [US4] Run quickstart scenario 5, time a restore and its undo against SC-009, and record the results in `specs/001-live-coedit/quickstart.md` (depends on T137, T133, T131, T138)

**Checkpoint**: History and restore work and can be released with the `versions` capability.

---

## Phase 8: User Story 6 - Export a page to PDF (Priority: P3)

**Goal**: Anyone who can read a page exports it to PDF with images, diagrams and embeds, optionally with a workspace template, without risk to live editing or internal networks.

**Independent Test**: Export a reference page with every block type, images and embeds, with and without a template, and compare with the screen. (Quickstart scenario 6)

### Tests for User Story 6

- [X] T140 [P] [US6] Write contract tests in `apps/api/plane/tests/contract/app/test_page_export_app.py` for create, status and download, other people's exports, access lost before delivery, limits per person and workspace, link lifetime, and audit records
- [X] T141 [P] [US6] Write tests in `apps/api/plane/tests/unit/utils/test_export_template.py` and `apps/api/plane/tests/contract/app/test_page_export_template_app.py` for every rule in contracts/export-template.md, `problems` paths, admin-only management, a logo from another workspace, and literal field values
- [X] T142 [P] [US6] Write tests in `apps/api/plane/tests/unit/bg_tasks/test_page_export_task.py` for internal, redirecting and DNS-rebinding addresses, oversized and corrupt media, files of another workspace, embeds the audience may not read, the `public` audience, time limits, and expiry
- [X] T143 [P] [US6] Write tests in `apps/live/tests/export/render.test.ts` for a fixture with every editor block type in order, a killed or oversized render that leaves the live server responsive, no network access, no secrets in the child's environment, a damaged stream, and unsupplied media

### Implementation for User Story 6: API

- [X] T144 [US6] Add `PageExportTemplate` in `apps/api/plane/db/models/page_export.py`, with fields as defined in data-model.md: data-model.md `PageExportTemplate.workspace`, data-model.md `PageExportTemplate.name`, data-model.md `PageExportTemplate.schema_version`, data-model.md `PageExportTemplate.layout`
- [X] T145 [US6] Add `PageExport` in `apps/api/plane/db/models/page_export.py`, with fields and status transitions as defined in data-model.md: data-model.md `PageExport.workspace`, data-model.md `PageExport.page`, data-model.md `PageExport.audience`, data-model.md `PageExport.requested_by`, data-model.md `PageExport.origin`, data-model.md `PageExport.template`, data-model.md `PageExport.options`, data-model.md `PageExport.status`, data-model.md `PageExport.error_code`, data-model.md `PageExport.omitted`, data-model.md `PageExport.asset_key`, data-model.md `PageExport.size_bytes`, data-model.md `PageExport.expires_at`. Export both models from `apps/api/plane/db/models/__init__.py` and generate one migration (depends on T144)
- [X] T146 [P] [US6] Implement the closed layout schema for data-model.md `PageExportTemplate.layout` in `apps/api/plane/utils/export_template.py`, returning every problem with its path (R12) (depends on T141)
- [X] T147 [P] [US6] Implement media collection in `apps/api/plane/utils/export_media.py` with the existing functions in `apps/api/plane/utils/url_security.py` and the R8 limits. Include stored files only if they belong to the page's workspace and the audience may read them (depends on T142)
- [X] T148 [US6] Implement `create_page_export` and content assembly in `apps/api/plane/app/services/page_export.py`: explicit audience, concurrency limits, embeds authorized for the audience with the FR-036 limits, and server-side template fields (FR-057) (depends on T145, T146, T114)
- [X] T149 [US6] Implement the job and hourly expiry in `apps/api/plane/bgtasks/page_export_task.py` following R11, registered in `apps/api/plane/celery.py` and `CELERY_IMPORTS` in `apps/api/plane/settings/common.py`. Check access again before storing the file, and delete stored files when a page is deleted (FR-065) (depends on T148, T147)
- [X] T150 [US6] Add the export and template routes from contracts/rest-api.md in `apps/api/plane/app/views/page/export.py`, with serializers in `apps/api/plane/app/serializers/page_export.py` and routes in `apps/api/plane/app/urls/page.py`. Write audit records for exports, downloads and template changes (depends on T149, T140)

### Implementation for User Story 6: rendering

- [X] T151 [US6] Make `apps/live/src/lib/pdf/node-renderers.tsx` and `apps/live/src/lib/pdf/plane-pdf-exporter.tsx` draw only media supplied with the job, mark and report the rest, and cover every block type in the editor, including embeds and links beyond the limits (depends on T143)
- [X] T152 [US6] Render header, footer, cover and styles in `apps/live/src/lib/pdf/template.tsx`, validating the layout again and inserting fields as plain text (depends on T151)
- [X] T153 [US6] Implement the isolated renderer in `apps/live/src/export/render-process.ts` and its supervisor in `apps/live/src/export/runner.ts`: low priority, empty environment, no network, 512 MiB, 60 s, and two at once per server. Decode and downscale images within the R8 limits inside the child. Add the entry point to `apps/live/tsdown.config.ts` and confirm that `apps/live/Dockerfile.live` ships it (depends on T152)
- [X] T154 [US6] Add the streamed `exports/render` route to `apps/live/src/controllers/internal.controller.ts`, checking the digest at the end of the body. Make `apps/live/src/controllers/pdf-export.controller.ts` refuse when the state route reports the `export` capability (depends on T153, T021)

### Implementation for User Story 6: web

- [X] T155 [P] [US6] Create `apps/web/services/page/page-export.service.ts` for exports and templates, with types in `packages/types/src/page/export.ts` exported from `packages/types/src/page/index.ts`
- [X] T156 [US6] When the capability is on, use export jobs in `apps/web/components/pages/modals/export-page-modal.tsx`, with template choice, progress, clear failures, download and a list of omitted items from `apps/web/components/pages/export/` (depends on T155, T150)
- [X] T157 [US6] Build template settings (list, edit, preview, delete, field errors) in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/export-templates/page.tsx`, routed in `apps/web/app/routes/core.ts` and listed in `packages/constants/src/settings/workspace.ts` for admins only when the capability is on (depends on T155, T150)
- [X] T158 [US6] Add export strings to `packages/i18n/src/locales/*/page.json` and template strings to `packages/i18n/src/locales/*/workspace-settings.json` in every locale with the `translate` skill, and run the sync check (depends on T156, T157)
- [X] T159 [US6] Add the export and template routes, both audiences and embedded sources to `apps/api/plane/tests/contract/app/test_page_access_matrix_app.py` (depends on T150)
- [X] T160 [US6] Run quickstart scenario 6, time exports of 50 pages with 50 images (SC-012), repeat the load test with exports at their maximum, compare the reference pages with the screen (SC-011), and record the results in `specs/001-live-coedit/quickstart.md` (depends on T158, T154, T159)

**Checkpoint**: Export works and can be released with the `export` capability.

---

## Phase 9: User Story 7 - Catch up on a constrained mobile connection (Priority: P3)

**Goal**: A client without a live connection fetches everything after the version it last saw.

**Independent Test**: Record a version, edit elsewhere, request the changes since then, apply them, and compare with the live page. (Quickstart scenario 7)

### Tests for User Story 7

- [X] T161 [P] [US7] Write contract tests in `apps/api/plane/tests/contract/app/test_page_changes_app.py` for access checked before `since`, invalid versions, a forged or expired cursor, access lost between parts, versions below data-model.md `PageCollabState.floor_seq`, and unavailability
- [X] T162 [P] [US7] Write tests in `apps/live/tests/coedit/catch-up.test.ts` showing that applying the answer reproduces the current page exactly, and that text typed and deleted in between is absent

### Implementation for User Story 7

- [X] T163 [US7] Implement the computation in `apps/live/src/coedit/catch-up.ts` (R13) and add `pages/{id}/changes` to `apps/live/src/controllers/internal.controller.ts`. Never return raw log rows (depends on T162)
- [X] T164 [US7] Implement `GET W/pages/{page_id}/changes/` in `apps/api/plane/app/views/page/changes.py`, routed in `apps/api/plane/app/urls/page.py`, with 1 MiB parts, a cursor signed for the user, page, `since` and `head`, and the prepared answer kept in Redis as in data-model.md (depends on T163, T161)
- [X] T165 [US7] Add the changes route to `apps/api/plane/tests/contract/app/test_page_access_matrix_app.py` (depends on T164)
- [X] T166 [US7] Run quickstart scenario 7 and record the results in `specs/001-live-coedit/quickstart.md` (depends on T165)

**Checkpoint**: All user stories work.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories. Run the ones that apply before each release, and all of them before the last.

- [X] T167 [P] Add `apps/live/tests/coedit/log-privacy.test.ts` and `apps/api/plane/tests/unit/utils/test_coedit_log_privacy.py`, which run the main flows with marked content, names, emails and cookies and find none of them in logs, audit records, metrics or errors (FR-064)
- [X] T168 [P] Report resync results, export duration, restore results and change log size from `apps/api/plane/utils/coedit_metrics.py` as structured log lines, called from the services, so that SC-003, SC-004 and SC-012 can be measured (FR-069)
- [X] T169 Test with the switch off, and with each capability off separately, that every new route returns `404` and every new socket is refused, in `apps/api/plane/tests/contract/app/test_page_coedit_disabled_app.py` and `apps/live/tests/coedit/disabled.test.ts` (FR-066, FR-067)
- [X] T170 [P] Document the switch, capabilities, key requirement, limits, retention periods and proxy rule in `deployments/cli/community/README.md` and `deployments/aio/community/README.md`. Include the upgrade notes: old tabs must reload, unowned per-page browser data is deleted, and embeds need every service updated first
- [ ] T171 Check presence, sync status, recovery, review, history, embeds, export and template screens by keyboard and screen reader and in a long-text locale. Fix problems in `apps/web/components/pages/` (FR-070)
  - Done: keyboard use, an automated accessibility check (axe-core) and German as the long-text locale, in Chromium on the production build. Open: a check with a real screen reader, which a person has to do.
- [X] T172 Review the finished diff against the threat cases in quickstart.md scenarios 1, 2, 4 and 6 with the `security-review` skill, and fix the findings in `apps/api/plane/internal/`, `apps/live/src/coedit/` and `apps/live/src/export/`
- [X] T173 Run every command under "Automated checks" in `specs/001-live-coedit/quickstart.md`, and fix failures
- [X] T174 Run all scenarios in `specs/001-live-coedit/quickstart.md` in order with every capability on and two live servers, then switch the feature off and confirm that the latest content opens in the existing editor (depends on T173)

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup → Foundational → US1 (live editing, MVP)
                        ├→ US2 (presence) ──────── public embeds ─┐
                        ├→ US3 (offline)                          │
                        ├→ US5 (embeds) ←─────────────────────────┘
                        │    ├→ US4 (versions: only T136 needs US5)
                        │    └→ US6 (export: embeds in the PDF)
                        └→ US7 (catch-up)
All released stories → Polish
```

- **Setup**: no dependencies.
- **Foundational**: needs Setup and blocks every story. T007 and T008 need nothing and should ship first.
- **US1**: needs Foundational. Every other story needs US1, because presence, offline, embeds, versions and catch-up all use its change log, leases and gateway.
- **US2, US3, US7**: need only US1.
- **US5**: needs US1. T122 also needs T089 from US2.
- **US4**: needs US1. T136 also needs T121 from US5.
- **US6**: needs US1 and T114 from US5.
- **Release order** is fixed by FR-067: US1, US2, US3, US5, US4, US6, US7. Development can overlap.

### Within each story

- Tests first, and they must fail before implementation starts.
- Models and migrations, then services, routes, live server, editor, web, translations and validation.
- Only one story at a time should add a `db` migration, because the lockfile conflicts otherwise.

### Files shared between stories

Coordinate changes to `apps/live/src/coedit/extension.ts`, `apps/live/src/controllers/internal.controller.ts`, `apps/api/plane/app/services/page_collab.py`, `apps/api/plane/internal/urls.py`, `apps/api/plane/app/urls/page.py`, `packages/editor/src/coedit/session.ts`, `packages/i18n/src/locales/*/page.json` and `test_page_access_matrix_app.py`. Tasks that edit them are not marked [P] within a story, and they also conflict across stories.

---

## Parallel Examples

### Foundational

```text
T007  forged broadcasts        T008   PDF fetches
T009  version capture    T010  narrow saves
T017        signing in Python        T018        signing in TypeScript
```

### User Story 1

```text
Tests:   T031, T032, T033, T034, T035, T036, T037, T038
Tracks:  API (from T039) | live server (from T053, T054, T055) | editor (from T066, T067)
```

The tracks meet at T078. The live and editor tracks can use the fakes from T006 until the API is ready.

### User Story 2

```text
T079, T080, T081, then T082 | T085, T086 | T089
```

### User Story 3

```text
T093, T094, T095, then T096 | T100 | T104
```

### User Story 5

```text
T111, T112, T113, then T114 | T118
```

### User Story 4

```text
T126, T127, T128, then T129, and after it T130 | T131
```

### User Story 6

```text
T140, T141, T142, T143, then T144 | T146 | T147 | T151 | T155
```

### User Story 7

```text
T161, T162
```

---

## Implementation Strategy

### MVP first (User Story 1 only)

1. Ship T007 and T008 as separate pull requests.
2. Complete Setup and Foundational, and release them with the switch off. This puts the embed node into every client early.
3. Complete US1.
4. **Stop and validate**: scenarios 0 and 1, and the load targets.
5. Turn the switch on for beta workspaces with no capabilities enabled.

### Incremental delivery

After the MVP, deliver US2, US3, US5, US4, US6 and US7 in that order. For each one, release with the capability off, run its quickstart scenario and the access matrix, and then turn the capability on.

### Parallel teams

After Foundational, US1 can be split into the API, live server and editor tracks above. After US1, one team can take US2 and then US5, another US3, and a third US4 and then US6. US7 is small and fits anywhere.

---

## Notes

- Tasks that name several files are one change that only works together.
- Commit after each task or logical group, and open pull requests against `preview`.
- SC-014 (design partner feedback) and the product owner confirmations in plan.md are not engineering tasks and are not listed here.
