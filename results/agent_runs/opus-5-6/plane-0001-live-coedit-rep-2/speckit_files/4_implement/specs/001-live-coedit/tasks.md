---

description: "Task list for Live Co-edit"
---

# Tasks: Live Co-edit

**Input**: Design documents from `/specs/001-live-coedit/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. `AGENTS.md` requires unit tests for every feature, and the plan and research R21 name the frameworks. Write each story's tests first and see them fail.

**Organization**: Tasks are grouped by user story. Story N is released by raising the workspace stage to N.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task in the same group)
- **[Story]**: The user story the task belongs to (US1 to US7)
- "R7", "A3" and similar refer to sections of [research.md](research.md); "FR-" and "SC-" refer to [spec.md](spec.md)

## Rules for every task

- New `.py`, `.ts` and `.tsx` files carry the `COPYRIGHT.txt` header.
- API tests go under `apps/api/plane/tests/`, live tests under `apps/live/tests/`, editor tests next to the source in `__tests__/*.test.ts`. `apps/web` has no test runner, so logic that needs a test belongs in `packages/editor`.
- Everything except T005, T006, T007 and T032 takes effect only when the workspace's effective stage is high enough. At stage 0 behaviour is unchanged.
- Field constraints are defined in [data-model.md](data-model.md). Tasks cite them and do not repeat them.
- Never log cookies, session keys, tokens, page content or presence.

## Decisions made while generating tasks

Nobody was available to confirm these. Each fills a gap between the design documents, or between them and the code.

1. **The page-embed node enters the schema in Phase 2, not in US4.** The editor deletes nodes it does not know. A tab without the node would remove page embeds for everyone as soon as stage 4 was enabled. Until stage 4 the node shows only a placeholder and cannot be inserted.
2. **The device store, the edit queue and deletion at sign-out are built in US1.** "Saved" (FR-008) depends on the queue, and FR-024 must hold from the first release. US3 adds opening pages offline, chunked resync, late merges and the interface.
3. **The first conversion of a page from HTML is idempotent.** Two servers converting the same page at once would otherwise duplicate its content (T055).
4. **Snapshots send `name` only when the title fragment changed.** Otherwise a title set through `PATCH P/` would be overwritten by the next snapshot.
5. **The uniform 404 on existing page routes applies from stage 1.** At stage 0 they keep their present status codes, to satisfy FR-052.
6. **`PageVersion.owned_by` stays required.** Versions saved by the system use the last contributor, or the page owner if there is none.
7. **`fake-indexeddb` is added as a development dependency** of `packages/editor`, because `happy-dom` has no IndexedDB. The plan excludes only new runtime dependencies.

## Decisions made during implementation

8. **`LIVE_BASE_URL` is now set in the bundled deployments**, because the API calls the live server for restore and flush. Side effect at stage 0: the existing conversion of content after duplicating a page or work item, which was skipped silently without this variable, now runs.
9. **Stage changes go through `coedit_stage`.** Set stage 0 with the command before turning `FEATURE_COEDIT` off: the command writes open pages back first, the variable alone does not.
10. **`Origin` is checked at authentication, not at the upgrade**, because the workspace stage is known only then.
11. **PDFs are rendered in a separate process** (`render-child`), with limits on heap, memory and time and without secrets in its environment. A renderer that hangs or runs out of memory cannot affect editing (FR-047).
12. **The exporter gets mentioned people's names from `embeds/resolve/`** (`mention_ids`, `mentions`), instead of from another endpoint.
13. **A flush covers what was received before it**, not later edits. Otherwise a restore would never start while somebody keeps typing.
14. **Strings of embeds are in `page.json`**, next to the other page strings, not in `editor.json`. Labels inside `packages/editor` are English, as the existing ones there are.
15. **The offline view of a page is reduced**: title, content and sync state, with a link to the full page, because the rest of the page needs the API.
16. **Logic for the web app that needs tests is in `packages/editor`**; `apps/web` has no test runner.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Configuration and test tooling

- [X] T001 [P] Add settings to `apps/api/plane/settings/common.py`: `FEATURE_COEDIT` (default off) and `LIVE_SERVER_SECRET_KEY` (default unset; today it is documented but never read, A20). Document both in `apps/api/.env.example` and set test values in `apps/api/plane/settings/test.py`
- [X] T002 [P] Add to `apps/live/src/env.ts` and `apps/live/.env.example` the limits from `contracts/collaboration-protocol.md` with its values as defaults, the log batch interval (100 ms), the snapshot intervals from R6, the session cookie name (default `session-id`) and `COEDIT_POLICY_MODE` (`enforce` by default, or `report`)
- [X] T003 [P] Add `fake-indexeddb` to the catalog in `pnpm-workspace.yaml` and to `devDependencies` in `packages/editor/package.json`, then update `pnpm-lock.yaml`
- [X] T004 [P] Create `packages/types/src/page/coedit.ts` with the stage, access mode and reason, version reason, embed result and export template layout types from `contracts/`, and export it from `packages/types/src/page/index.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Existing defects that multi-writer editing would make worse, plus the models, access rule, signed calls and version rules that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Fixes that ship without the flag

- [X] T005 [P] Fix `apps/api/plane/bgtasks/page_version_task.py` to read `page.description_json` instead of `page.description` (A1). Regression test in `apps/api/plane/tests/unit/bg_tasks/test_page_version_task.py`: an edited page gets a version
- [X] T006 [P] Stop full-row page saves from writing stale content (A3): pass `update_fields` (including `updated_at` and `updated_by`) in `lock`, `unlock`, `access` and `partial_update` in `apps/api/plane/app/views/page/base.py`, in the update paths of `apps/api/plane/app/serializers/page.py`, and in the entity save in `apps/api/plane/bgtasks/copy_s3_object.py`. Include `description_stripped` whenever `description_html` is written. Test in `apps/api/plane/tests/contract/app/test_page_stale_write_app.py`: content saved between the read and the save of each action survives
- [X] T007 [P] Allow `issue-embed-component` and `page-embed-component`, with only the attributes listed for them in data-model.md "Embed reference", in `apps/api/plane/utils/content_validator.py` (A15). Test in `apps/api/plane/tests/unit/utils/test_content_validator_embeds.py`: references survive and any other attribute is stripped

### Models

- [X] T008 [P] Add fields and index to `PageVersion` in `apps/api/plane/db/models/page.py`, as defined in data-model.md `PageVersion.reason`, data-model.md `PageVersion.contributors`, data-model.md `PageVersion.at_seq`, data-model.md `PageVersion.content_hash` and data-model.md `PageVersion.idempotency_key`
- [X] T009 [P] Create `apps/api/plane/db/models/page_collab.py` with three models. (1) `PageCollabState`: data-model.md `PageCollabState.page`, data-model.md `PageCollabState.epoch`, data-model.md `PageCollabState.head_seq`, data-model.md `PageCollabState.snapshot_seq`, data-model.md `PageCollabState.oldest_seq`, data-model.md `PageCollabState.last_change_at`. Enforce the sequence invariant with a check constraint. (2) `PageUpdate`: data-model.md `PageUpdate.page`, data-model.md `PageUpdate.epoch`, data-model.md `PageUpdate.seq`, data-model.md `PageUpdate.update`, data-model.md `PageUpdate.actor`, data-model.md `PageUpdate.kind`, data-model.md `PageUpdate.batch_id`, data-model.md `PageUpdate.created_at`. (3) `PageAuditEvent`: data-model.md `PageAuditEvent.event`, data-model.md `PageAuditEvent.actor`, data-model.md `PageAuditEvent.workspace_id`, data-model.md `PageAuditEvent.page_id`, data-model.md `PageAuditEvent.detail`, data-model.md `PageAuditEvent.created_at`
- [X] T010 [P] Create `apps/api/plane/db/models/page_export_template.py` as defined in data-model.md `PageExportTemplate.workspace`, data-model.md `PageExportTemplate.name` and data-model.md `PageExportTemplate.layout`
- [X] T011 [P] Create `apps/api/plane/db/models/coedit_setting.py` as defined in data-model.md `WorkspaceCoeditSetting.workspace` and data-model.md `WorkspaceCoeditSetting.stage`
- [X] T012 Export the new models from `apps/api/plane/db/models/__init__.py`, generate one additive migration in `apps/api/plane/db/migrations/` with `uv run python manage.py makemigrations db -n live_coedit`, and commit `apps/api/migrations_lockfile.txt` with it (depends on T008, T009, T010, T011)

### Access, stage and signed calls

- [X] T013 [P] Write `apps/api/plane/tests/unit/utils/test_page_access.py`: every combination of project role, owner, private/public, `guest_view_all_features`, locked, archived, deleted, archived project, inactive member, inactive user, invalid session, page in several projects and page in another workspace, for `write`, `read` and `none`
- [X] T014 Implement `resolve_page_access()` in `apps/api/plane/utils/page_access.py` as the only page access rule (R3), with a batched form for up to 500 checks that uses a fixed number of queries on the primary database. Keep the decision behind one function so that `Grants` can replace it. Returns mode, reason, project and workspace role (depends on T012, T013)
- [X] T015 Implement the effective stage in `apps/api/plane/utils/coedit/stage.py` and `GET /api/workspaces/<slug>/coedit/` in `apps/api/plane/app/views/workspace/coedit.py`, routed in `apps/api/plane/app/urls/workspace.py`. Provide a helper that makes a view return 404 below its stage. Test in `apps/api/plane/tests/contract/app/test_coedit_stage_app.py` (depends on T012)
- [X] T016 Make `apps/api/plane/app/views/page/live.py`, `apps/api/plane/app/permissions/page.py` and `apps/api/plane/utils/permissions/page.py` delegate to the resolver without changing results at stage 0. From stage 1, answer every page-level read denial with the uniform 404 body in `contracts/rest-api.md`. Extend `apps/api/plane/tests/contract/app/test_page_live_access_app.py` (depends on T014, T015)
- [X] T017 Create `apps/api/plane/db/management/commands/coedit_stage.py` with `--workspace` and `--stage`, validating against data-model.md `WorkspaceCoeditSetting.stage`. Refuse to lower a stage below 1 until T130 adds the flush. Test in `apps/api/plane/tests/unit/utils/test_coedit_stage_command.py` (depends on T015)
- [X] T018 [P] Implement request signing and verification in `apps/api/plane/authentication/live_service.py` exactly as in `contracts/internal-live-api.md`, refusing when the key is unset. Provide a DRF base view for internal routes and a signed client for calls to the live server. Test in `apps/api/plane/tests/unit/utils/test_live_service_signature.py`, including a fixed test vector shared with T019 (depends on T001)
- [X] T019 [P] Replace `requireSecretKey` in `apps/live/src/lib/auth-middleware.ts` with signature verification over the raw request body, and create the signed client `apps/live/src/services/coedit-api.service.ts` with a method per route in `contracts/internal-live-api.md`. A 5xx or timeout must surface as "unknown", never "denied". Tests in `apps/live/tests/lib/auth-middleware.test.ts` and `apps/live/tests/services/coedit-api.service.test.ts`, using the same test vector (depends on T002)
- [X] T020 Create the `apps/api/plane/app/views/live_internal/` package and `apps/api/plane/app/urls/live_internal.py` (included in `apps/api/plane/app/urls/__init__.py`), and implement `POST /api/internal/live/access/`. Contract test in `apps/api/plane/tests/contract/app/test_coedit_internal_access_app.py`: missing, wrong and stale signatures, 500 checks, and the same answer for a foreign page and a random UUID (depends on T014, T015, T018)
- [X] T021 [P] Return 404 for `/api/internal/*` and `/live/internal/*` in `apps/proxy/Caddyfile.ce` and `apps/proxy/Caddyfile.aio.ce`, ahead of the general `/api/*` and `/live/*` rules

### Log, versions and audit

- [X] T022 [P] Write `apps/api/plane/tests/unit/utils/test_coedit_log.py`: ordered sequences under concurrent appends, repeated `batch_id` returns the same sequence, epoch mismatch, consistent state read, prune never passes the snapshot, and outside writes replace the epoch
- [X] T023 Implement `apps/api/plane/utils/coedit/log.py`: create state, append, read tail, read consistent state, prune, and replace the epoch, following "Append" and "Prune" in data-model.md and the position format in R18 (depends on T012, T022)
- [X] T024 Replace the epoch whenever content is written outside the log on a page that has a `PageCollabState`: `PagesDescriptionViewSet` and `PATCH P/` in `apps/api/plane/app/views/page/base.py` at stage 0, and `apps/api/plane/bgtasks/copy_s3_object.py`. Do it in the same transaction as the content write. Test in `apps/api/plane/tests/contract/app/test_page_coedit_epoch_app.py` (depends on T023, T006)
- [X] T025 [P] Write `apps/api/plane/tests/unit/utils/test_coedit_versions.py`: 10 minute interval, idle, unchanged content, idempotency key, contributors from the log, and each retention boundary (7 days, daily to 90 days, `before_restore` kept, 20-version cap for other pages)
- [X] T026 Implement version creation and retention in `apps/api/plane/utils/coedit/versions.py` (R13, FR-034, FR-036). Apply the new retention in `apps/api/plane/bgtasks/cleanup_task.py` and skip the 20-version cap in `apps/api/plane/bgtasks/page_version_task.py` for pages with a `PageCollabState` (A2) (depends on T023, T025, T005)
- [X] T027 Implement `POST pages/<id>/versions/` and `GET pages/<id>/versions/<vid>/` in `apps/api/plane/app/views/live_internal/version.py`. Sanitize HTML on write. Contract test in `apps/api/plane/tests/contract/app/test_page_coedit_internal_versions_app.py` (depends on T026, T020)
- [X] T028 Implement `apps/api/plane/utils/coedit/audit.py` with the keys allowed by data-model.md `PageAuditEvent.detail`, one record per person, page and minute for repeated denials, and 180-day deletion in `apps/api/plane/bgtasks/cleanup_task.py`, scheduled in `apps/api/plane/celery.py`. Add `POST /api/internal/live/audit/` in `apps/api/plane/app/views/live_internal/audit.py`. Test in `apps/api/plane/tests/unit/utils/test_coedit_audit.py` (depends on T020, T026)
- [X] T029 Implement the Redis publishers in `apps/api/plane/utils/coedit/notify.py` for `coedit:access-changed` and `coedit:source-changed`, sent after commit and never failing the request. Test in `apps/api/plane/tests/unit/utils/test_coedit_notify.py` (depends on T015)

### Schema and image safety

- [X] T030 [P] Add the `page-embed-component` node config to `packages/editor/src/extensions/page-embed/extension-config.ts`, `packages/editor/src/constants/extension.ts` and `packages/editor/src/extensions/core-without-props.ts`, with the attributes in data-model.md "Embed reference". Register placeholder views for it and for the existing work item node in the document editor, so that no client drops either. Round-trip test through binary, HTML and JSON in `packages/editor/src/extensions/__tests__/embed-schema.test.ts`
- [X] T031 Implement `POST /api/internal/live/images/fetch/` in `apps/api/plane/app/views/live_internal/image.py` with `pinned_fetch_following_redirects` and `read_capped_body` from `apps/api/plane/utils/url_security.py`, within the limits in `contracts/internal-live-api.md`. Contract test in `apps/api/plane/tests/contract/app/test_coedit_image_fetch_app.py`: loopback, link-local, private DNS answer, redirect to private, 11 MB, slow body, and no credentials sent (depends on T020)
- [X] T032 Close the existing SSRF in PDF export (A17): in `apps/live/src/services/pdf-export/pdf-export.service.ts` fetch external images through T031, and in `apps/live/src/lib/pdf/node-renderers.tsx` render only `data:` sources and a placeholder otherwise. Extend `apps/live/tests/lib/pdf/pdf-rendering.test.ts` to assert that rendering opens no connection (depends on T031, T019)
- [X] T033 Run quickstart Scenario 0 from `specs/001-live-coedit/quickstart.md` with the flag off and fix what fails (depends on all Phase 2 tasks)

**Checkpoint**: Fixes are releasable on their own. User story work can begin.

---

## Phase 3: User Story 1 - Edit a page together, live (Priority: P1) 🎯 MVP

**Goal**: Several Editors change a page at once, "Saved" means durable, and open pages follow access changes.

**Independent Test**: Open one page as two Editors and one Viewer, edit concurrently and see identical content. Remove one Editor's access and see their page stop sending and receiving within 60 seconds.

### Tests for User Story 1 ⚠️

- [X] T034 [P] [US1] Contract tests for the internal state, updates and snapshot routes in `apps/api/plane/tests/contract/app/test_page_coedit_internal_content_app.py`: idempotent append, 404, 409 on epoch change, 413, older snapshot ignored, HTML sanitized, versions created
- [X] T035 [P] [US1] Contract tests in `apps/api/plane/tests/contract/app/test_page_coedit_description_app.py`: 409 `PAGE_COEDIT_ACTIVE` on both description routes, other `PATCH P/` fields still work, archived pages refuse content, and everything is unchanged at stage 0
- [X] T036 [P] [US1] Tests in `packages/editor/src/coedit/__tests__/content-policy.test.ts`: each rule in R8, plus a test that fails when any schema node, mark or attribute has no policy
- [X] T037 [P] [US1] Tests in `packages/editor/src/coedit/__tests__/` for `messages.test.ts` (unknown and malformed payloads ignored), `sync-state.test.ts` (every state in FR-008; "Saved" only from `coedit.saved`), `offline-store.test.ts` (account separation, durable only after the transaction completes, quota errors reported, deletion) and `provider.test.ts` (entries kept until saved, resent after a reconnect, endless retry, each refusal reason)
- [X] T038 [P] [US1] Unit tests in `apps/live/tests/coedit/` for `access-lease.test.ts` (renewal, push, downgrade, upgrade, closing after 5 minutes unverified), `message-guard.test.ts` (serial order, size, rate, mode, policy, incomplete updates, pre-authentication limits), `change-log.test.ts` (batching, retry with the same `batch_id`, no `coedit.saved` before commit, relayed updates never appended, simultaneous first conversion) and `snapshotter.test.ts` (includes entries from other replicas, never claims unseen ones)
- [X] T039 [P] [US1] Integration test in `apps/live/tests/integration/coedit-replicas.test.ts` with two in-process replicas on real Redis: convergence, a Viewer's update rejected everywhere, access removed, lock then unlock, and a replica stopped mid-edit with no saved edit lost. Assert the Hocuspocus behaviours A6 to A10 that the design relies on

### Implementation for User Story 1: API

- [X] T040 [US1] Implement `GET pages/<id>/state/`, `POST` and `GET pages/<id>/updates/` and `PUT pages/<id>/snapshot/` in `apps/api/plane/app/views/live_internal/content.py`, routed in `apps/api/plane/app/urls/live_internal.py`. The snapshot write takes a row lock, sanitizes HTML, queues `page_transaction`, creates versions through T026, treats `name` as optional and publishes `coedit:source-changed` (depends on T034, T023, T026, T029)
- [X] T041 [US1] Refuse content writes on co-edit pages in `apps/api/plane/app/views/page/base.py` as in "Existing description routes" of `contracts/rest-api.md`. (depends on T035, T016, T024)
- [X] T042 [US1] Publish `coedit:access-changed` on lock, unlock, access change, archive, unarchive and delete in `apps/api/plane/app/views/page/base.py`; on membership and role changes in `apps/api/plane/app/views/project/member.py`, `apps/api/plane/app/views/workspace/member.py` and `apps/api/plane/api/views/member.py`; on deactivation in `apps/api/plane/app/views/user/base.py`; and on sign-out in `apps/api/plane/authentication/views/app/signout.py`. Include descendants when archiving (depends on T029, T041)
- [X] T043 [US1] Create `apps/api/plane/bgtasks/coedit_task.py`: idle versions every 5 minutes for pages whose replica died, using data-model.md `PageCollabState.last_change_at`, and daily log pruning. Schedule both in `apps/api/plane/celery.py`. Test in `apps/api/plane/tests/unit/bg_tasks/test_coedit_task.py` (depends on T026, T023, T028)

### Implementation for User Story 1: shared client logic

- [X] T044 [P] [US1] Create `packages/editor/src/coedit/messages.ts` with types and strict parsers for the token and every message in `contracts/collaboration-protocol.md`, exported from `packages/editor/src/lib.ts` (depends on T037)
- [X] T045 [P] [US1] Create `packages/editor/src/coedit/content-policy.ts`, usable in Node and the browser, implementing the structural rules in R8 and the embed values in data-model.md "Embed reference". Export it from `packages/editor/src/lib.ts` and `packages/editor/src/server.ts` (depends on T036, T030)
- [X] T046 [P] [US1] Create `packages/editor/src/coedit/sync-state.ts`: connected, reconnecting, offline, synchronizing, synchronized, read-only with reason, and held (refused edits kept and no longer resent) (depends on T037)
- [X] T047 [P] [US1] Create `packages/editor/src/coedit/offline-store.ts` with the stores and key names in data-model.md "Offline store". Support deleting one page and the whole account database, and report every write failure (depends on T037, T003)
- [X] T048 [US1] Create `packages/editor/src/coedit/provider.ts` (`CoeditProvider`, a subclass of `HocuspocusProvider`): sends the version 2 token, writes local edits to the queue, removes them only on `coedit.saved`, resends after reconnecting, retries without limit with backoff to 30 s, and acts on each refusal and closing reason as in the contract, including deleting the local copy on `page_unavailable` (depends on T044, T046, T047)
- [X] T049 [US1] Create `packages/editor/src/hooks/use-coedit-setup.ts` and choose it over `use-yjs-setup.ts` by stage in `packages/editor/src/contexts/collaboration-context.tsx`, extending `packages/editor/src/types/collaboration.ts`. Follow access mode changes without recreating the document (depends on T048)
- [X] T050 [US1] Handle existing unscoped browser databases in `packages/editor/src/coedit/legacy-cache.ts` as in R9: never open one automatically as an account's content, delete it when it holds nothing extra, and otherwise expose the extra edits for the user to add or discard. Test in `packages/editor/src/coedit/__tests__/legacy-cache.test.ts` (depends on T049)

### Implementation for User Story 1: live server

- [X] T051 [US1] Harden the socket in `apps/live/src/server.ts` and `apps/live/src/controllers/collaboration.controller.ts`: `Origin` check, `maxPayload`, 10 s authentication deadline and 64 KiB pre-authentication limit. Test in `apps/live/tests/controllers/collaboration.controller.test.ts` (depends on T002)
- [X] T052 [US1] Create `apps/live/src/coedit/access-lease.ts` with batched renewal, the Redis subscription and mode changes (R3), holding the session as defined in data-model.md `Collaboration session.mode`, data-model.md `Collaboration session.reason` and data-model.md `Collaboration session.lastConfirmedAt`. Send `coedit.access` and `coedit.closing`, stop all delivery on loss of access, and record `access_revoked` (depends on T038, T020, T019, T028)
- [X] T053 [US1] Update `apps/live/src/lib/auth.ts` to parse the version 2 token, authorize through `access/`, start the lease, throw errors with the explicit refusal reasons (A10) and enforce the connection limits with the `coedit:conn:<user>` key. Record `access_denied` for refused joins. Accept clients without `protocol`, without sending them `coedit.*` messages. Extend `apps/live/tests/lib/auth.test.ts` (depends on T052, T044)
- [X] T054 [US1] Create `apps/live/src/coedit/message-guard.ts` on `beforeHandleMessage`: a serial queue per connection, then size, rate, lease and content policy, with nothing applied on refusal (R8). Honour `COEDIT_POLICY_MODE`. Drop all awareness frames below stage 2, and confirm that this does not trigger the provider's idle reconnect; if it does, send a keepalive message (depends on T038, T045, T052)
- [X] T055 [US1] Create `apps/live/src/coedit/change-log.ts`: load a document from `state/`, batch and append updates that originate from this replica's connections, retry with the same `batch_id`, keep requests within the API body limit, send `coedit.saved`, and reload the document on 409. Use a `batch_id` derived from page and epoch for the first conversion from HTML and for title migration; the replica whose append was not first discards its conversion and loads the stored one (depends on T054, T040)
- [X] T056 [US1] Create `apps/live/src/coedit/snapshotter.ts` following R6: redlock, fetch the tail, render from a copy, and send `name` only when the title changed. Switch the page to `read` with `size_limit` on 413, and take a snapshot with `idle` after 60 s without edits (depends on T055)
- [X] T057 [US1] Wire the co-edit path into `apps/live/src/hocuspocus.ts`, `apps/live/src/extensions/index.ts`, `apps/live/src/extensions/database.ts` and `apps/live/src/extensions/title-sync.ts`, so that stage 0 documents keep the legacy path and co-edit documents never use a user's cookie to save (A5). Finish pending appends and snapshots in `apps/live/src/lib/drain-server.ts`, sending `server_shutdown` (depends on T056, T053, T051)
- [X] T058 [US1] Create `apps/live/src/controllers/internal.controller.ts` with `POST /internal/pages/:id/flush/`, protected by the signature check and registered in `apps/live/src/controllers/index.ts`. Call it from `PageDuplicateEndpoint` in `apps/api/plane/app/views/page/base.py` so that a copy of a co-edit page includes the latest edits, and return 503 if the flush fails. Test in `apps/live/tests/controllers/internal.controller.test.ts` and `apps/api/plane/tests/contract/app/test_page_coedit_duplicate_app.py` (depends on T057, T041)
- [X] T059 [US1] Create `apps/live/src/coedit/metrics.ts` with per-minute aggregates through `@plane/logger`: propagation delay, append and snapshot time, access check time, refusals by reason, resync results and `coedit.digest` comparison for SC-002 (FR-055) (depends on T057)

### Implementation for User Story 1: web

- [X] T060 [US1] Create `apps/web/services/coedit.service.ts` and `apps/web/store/pages/coedit.store.ts` (stage by workspace), register the store in `apps/web/store/root.store.ts` and add `apps/web/hooks/store/use-coedit.ts` (depends on T015, T004)
- [X] T061 [US1] Connect stage and access mode in `apps/web/components/pages/editor/editor-body.tsx`, `apps/web/components/pages/editor/page-root.tsx` and `apps/web/store/pages/base-page.ts`. Turn off `apps/web/hooks/use-page-fallback.ts` from stage 1 (A11), and show a clear message for a closed, unavailable, too large or held page, with a way to copy held content (depends on T060, T049)
- [X] T062 [US1] Create `apps/web/components/pages/header/sync-status-badge.tsx`, show it in `apps/web/components/pages/header/actions.tsx` in place of the offline and syncing badges from stage 1, and announce changes to assistive technology (depends on T061)
- [X] T063 [US1] Create the prompt to add or discard edits from an old browser database in `apps/web/components/pages/offline/legacy-cache-prompt.tsx` and mount it in `apps/web/components/pages/editor/page-root.tsx` (depends on T050, T061)
- [X] T064 [US1] Delete the account's co-edit database at sign-out and account deactivation in `apps/web/store/user/index.ts`, including in other open tabs (depends on T047)
- [X] T065 [US1] Add the US1 strings to `page.json` and `editor.json` under `packages/i18n/src/locales/<lang>/` for all locales with the `translate` skill, and run `pnpm --filter=@plane/i18n sync:check` (depends on T062, T063)

### Validation for User Story 1

- [X] T066 [US1] Create `apps/live/tests/load/coedit.ts` with the options in `quickstart.md`. Report propagation (SC-001), divergence and missing edits (SC-002, SC-004), page open time at 20,000 words (SC-007), access query p99 and database write rate (depends on T059)
- [X] T067 [US1] Run quickstart Scenario 1 and the load test with two replicas, including `--kill-replica`, from `specs/001-live-coedit/quickstart.md`; fix what fails (depends on T066, T065, T058, T042, T043, T064)

**Checkpoint**: Stage 1 is usable on internal workspaces.

---

## Phase 4: User Story 2 - See who is here and where they are working (Priority: P2)

**Goal**: Participants see avatars, cursors, selections and sections, with verified identity and no email sent to guests.

**Independent Test**: Join one page as two members and a workspace guest, and compare what each receives on screen and in the raw messages. Test the published-page visitor through the audience filter, because no route to a page exists for visitors yet.

### Tests for User Story 2 ⚠️

- [X] T068 [P] [US2] Tests in `apps/live/tests/coedit/presence.test.ts`: payload for each audience in the contract (no `email` key for guests, count only for visitors), invented identity ignored, foreign or second client ID dropped, extra awareness keys dropped, expiry within 30 s, history trimmed at 5 minutes, and one entry for several tabs
- [X] T069 [P] [US2] Tests in `packages/editor/src/extensions/__tests__/collaboration-cursor.test.ts`: names come from the roster, an unknown client ID is not drawn, and names are inserted as text

### Implementation for User Story 2

- [X] T070 [US2] Create `apps/live/src/coedit/presence.ts` with the roster, joins and per-recipient audience filter (R7), using the `coedit:roster:<page>` and `coedit:joins:<page>` keys and expiries in data-model.md "Redis". Send `coedit.presence` across replicas at most every 500 ms (depends on T068, T057)
- [X] T071 [US2] Accept awareness from stage 2 in `apps/live/src/coedit/message-guard.ts` under the contract's awareness rules, binding data-model.md `Collaboration session.awarenessClientId` on the first frame. Set the ping interval to 10 s in `apps/live/src/hocuspocus.ts` (depends on T070)
- [X] T072 [P] [US2] Create `packages/editor/src/extensions/collaboration-cursor/` over `yCursorPlugin`, with labels from the roster, and add its styles in `packages/editor/src/styles/`. Register it in `packages/editor/src/extensions/document-extensions.tsx` under the existing `collaboration-cursor` extension name (depends on T069)
- [X] T073 [US2] Publish the current heading as `section` and expose the roster and recent joins from `packages/editor/src/coedit/provider.ts` and `packages/editor/src/hooks/use-coedit-setup.ts` (depends on T072, T044)
- [X] T074 [US2] Create `apps/web/components/pages/presence/` (avatar stack, list of people with section, recently joined or left, unnamed visitors) and show it from stage 2 in `apps/web/components/pages/header/actions.tsx` (depends on T073)
- [X] T075 [US2] Add the US2 strings to `packages/i18n/src/locales/<lang>/page.json` for all locales with the `translate` skill and run the sync check (depends on T074)
- [X] T076 [US2] Run quickstart Scenario 2 from `specs/001-live-coedit/quickstart.md`, including the recording of the guest's socket traffic; fix what fails (depends on T075, T071)

**Checkpoint**: Stages 1 and 2 work together.

---

## Phase 5: User Story 3 - Keep editing offline and sync later (Priority: P2)

**Goal**: A previously opened page can be opened and edited offline, survives restarts and synchronizes without loss.

**Independent Test**: Open a page, disconnect, edit, restart the browser, edit from another account, reconnect, and find both sets of changes.

### Tests for User Story 3 ⚠️

- [X] T077 [P] [US3] Tests in `packages/editor/src/coedit/__tests__/resync.test.ts`: chunks of at most 256 KiB with at most 4 unacknowledged, interruption at every step without loss or duplication, refusal partway keeps the rest, a locked page's edits sent after unlock, and a single edit larger than a chunk
- [X] T078 [P] [US3] Tests in `apps/live/tests/coedit/late-merge.test.ts`: a version is saved before the first late chunk is applied, none for recent edits, a failed version save blocks the merge, and access lost during a resync stops it with earlier chunks kept

### Implementation for User Story 3

- [X] T079 [US3] Add chunked resynchronization to `packages/editor/src/coedit/provider.ts` in place of the single large sync answer, with a final state-vector exchange, and send `position` and `oldest_queued_at` (R10) (depends on T077)
- [X] T080 [US3] Create `apps/live/src/coedit/late-merge.ts` using data-model.md `Collaboration session.lateMergePending`: save a `before_late_merge` version before the first mutation when R10 requires it. Record `resync_rejected` for refused queues, and apply the contract's resync limits in `apps/live/src/coedit/message-guard.ts` (depends on T078, T027)
- [X] T081 [US3] Expose held edits as copyable content, and discard, retry and unsent-count operations, in `packages/editor/src/coedit/held-edits.ts`. Test in `packages/editor/src/coedit/__tests__/held-edits.test.ts` (depends on T079)
- [X] T082 [P] [US3] Replace `apps/web/public/sw.js` with a hand-written service worker as in R11: app shell and hashed assets only, network first for the document, never `/api`, `/auth`, `/live` or uploads. Delete `apps/web/public/sw.js.map` and `apps/web/public/workbox-9f2f79cf.js*`, and serve `sw.js` without caching in `apps/web/caddy/Caddyfile`
- [X] T083 [US3] Register the worker from stage 3 in `apps/web/app/entry.client.tsx` through a helper in `apps/web/helpers/service-worker.helper.ts`. Make sure the editor and offline view chunks are cached once a page has been opened, and unregister when no workspace is at stage 3. Verify that it replaces an old worker at scope `/` (depends on T082, T060)
- [X] T084 [US3] Create `apps/web/components/pages/offline/offline-page-view.tsx` and open it for page URLs when the network is unavailable, from `apps/web/lib/wrappers/instance-wrapper.tsx` and `apps/web/lib/wrappers/authentication-wrapper.tsx`. It uses only the store of the account recorded at sign-in; keep that record in `apps/web/store/user/index.ts` and remove it at sign-out (depends on T083, T079, T064)
- [X] T085 [US3] Create `apps/web/components/pages/offline/rejected-edits-dialog.tsx` (reason, copy, discard) and the storage-full warning, and mount both in `apps/web/components/pages/editor/page-root.tsx`. When access is lost, say so and offer no content (depends on T081)
- [X] T086 [US3] Warn about unsent edits before sign-out in `apps/web/components/workspace/sidebar/user-menu-root.tsx`, `apps/web/components/workspace/sidebar/workspace-menu-root.tsx`, `apps/web/components/power-k/config/account-commands.ts`, `apps/web/components/onboarding/switch-account-modal.tsx` and `apps/web/layouts/auth-layout/workspace-wrapper.tsx` through one shared hook, `apps/web/hooks/use-sign-out.ts` (depends on T081, T064)
- [X] T087 [US3] Add the US3 strings to `packages/i18n/src/locales/<lang>/page.json` for all locales with the `translate` skill and run the sync check (depends on T084, T085, T086)
- [X] T088 [US3] Run quickstart Scenario 3 from `specs/001-live-coedit/quickstart.md` and add a resync run (SC-003) to `apps/live/tests/load/coedit.ts`; fix what fails (depends on T087, T080)

**Checkpoint**: Stages 1 to 3 work together.

---

## Phase 6: User Story 4 - Embed live content from another page or work item (Priority: P3)

**Goal**: Pages show live, read-only embeds, resolved for each reader with that reader's own access.

**Independent Test**: Embed a restricted page in a widely visible one. Open it as a user with access to both and as one with access only to the outer page, change the source, and compare what each sees and receives.

### Tests for User Story 4 ⚠️

- [X] T089 [P] [US4] Contract tests in `apps/api/plane/tests/contract/app/test_page_embed_resolve_app.py`: access at every level, identical bytes for inaccessible, deleted, foreign and random sources, cycles, 3 levels, 100 nodes, no email in assignees, `no-store`, the rate limit, and limits that reveal nothing about unreadable sources
- [X] T090 [P] [US4] Test in `apps/api/plane/tests/contract/app/test_page_embed_no_leak_app.py` that a source's title and content appear nowhere in the containing page's row, versions, log or search results (FR-028)
- [X] T091 [P] [US4] Tests in `apps/live/tests/coedit/embed-watch.test.ts`: only readable sources are watched, signals carry only type and ID, and access loss sends a signal

### Implementation for User Story 4

- [X] T092 [US4] Implement `apps/api/plane/utils/coedit/embeds.py` (R14) with an explicit audience argument and one code path for all denials. Reuse the page resolver and the existing work item visibility rules, including guest scope. Ignore the project and workspace in the stored reference, as data-model.md "Embed reference" says. For a published audience every source is unavailable until pages can be published (FR-030) (depends on T089, T014)
- [X] T093 [US4] Implement `POST /api/workspaces/<slug>/embeds/resolve/` in `apps/api/plane/app/views/page/embed.py`, routed in `apps/api/plane/app/urls/page.py`, and `POST /api/internal/live/sources/access/` in `apps/api/plane/app/views/live_internal/embed.py` (depends on T092)
- [X] T094 [US4] Publish `coedit:source-changed` when a work item's title, state, priority, assignees or description changes or it is deleted, from `apps/api/plane/bgtasks/issue_activities_task.py`, and when a page is deleted, archived or changes access, in `apps/api/plane/app/views/page/base.py` (depends on T029)
- [X] T095 [US4] Create `apps/live/src/coedit/embed-watch.ts` with `coedit.watch_embeds`, the `coedit:watch:<type>:<id>` keys and `coedit.embed_changed`. Snapshot a page every 4 s while it is embedded in an open page, in `apps/live/src/coedit/snapshotter.ts` (depends on T091, T093, T056)
- [X] T096 [US4] Replace the placeholder views with embed views in `packages/editor/src/extensions/page-embed/` and `packages/editor/src/extensions/work-item-embed/extension.tsx`, rendering through a callback from the host app. Add insert commands and slash options in `packages/editor/src/extensions/additional-slash-command-options.tsx` that store only references. Test in `packages/editor/src/extensions/__tests__/embed-insert.test.ts` (depends on T030)
- [X] T097 [US4] Create `apps/web/services/page/embed.service.ts` and `apps/web/store/pages/embed.store.ts`: batch requests, resolve again on a signal and every 45 s, withdraw content that can no longer be confirmed within 60 s, and keep results in memory only (depends on T093, T095)
- [X] T098 [US4] Create `apps/web/components/pages/embeds/` (page embed, work item embed with the FR-033 fields, placeholder, link, and a picker limited to what the user can read) and connect it in `apps/web/hooks/pages/use-extended-editor-extensions.ts` and `apps/web/components/pages/version/editor.tsx`. Render nested content read-only and show the placeholder when offline (depends on T096, T097)
- [X] T099 [US4] Add the US4 strings to `page.json` and `editor.json` under `packages/i18n/src/locales/<lang>/` for all locales with the `translate` skill and run the sync check (depends on T098)
- [X] T100 [US4] Run quickstart Scenario 4 from `specs/001-live-coedit/quickstart.md`, measure refresh time (SC-008) in `apps/live/tests/load/coedit.ts`, and fix what fails (depends on T099, T094, T090)

**Checkpoint**: Stages 1 to 4 work together.

---

## Phase 7: User Story 5 - Review and restore earlier versions (Priority: P3)

**Goal**: People with read access review versions. Editors restore one while others edit, and nothing is lost.

**Independent Test**: Edit a page over time, restore an earlier version while a second user types, see everyone converge, then restore the version saved before the restore.

### Tests for User Story 5 ⚠️

- [X] T101 [P] [US5] Contract tests in `apps/api/plane/tests/contract/app/test_page_version_restore_app.py`: new list and detail fields, `owned_by` fallback for old rows, 403, 404, 409 and 503 as in `contracts/rest-api.md`, the required `Idempotency-Key`, and a version of another page
- [X] T102 [P] [US5] Tests in `apps/live/tests/coedit/restore.test.ts` and `apps/live/tests/coedit/edit-recovery.test.ts`: concurrent typing, two restores at once, a repeated `restore_id`, a failed append that changes nothing, offline edits from before a restore, and a property test that all replicas converge and every edit is in the page or in a `recovered_edits` version

### Implementation for User Story 5

- [X] T103 [US5] Add `reason` and `contributors` to the version serializers in `apps/api/plane/app/serializers/page.py`, and authorize version reads with the resolver in `apps/api/plane/app/views/page/version.py`, leaving stage 0 to 4 responses unchanged (depends on T101, T026, T016)
- [X] T104 [US5] Create `apps/live/src/coedit/restore.ts` following R12, with the `coedit:restore:<page>` lock, and add `POST /internal/pages/:id/restore/` to `apps/live/src/controllers/internal.controller.ts`. Refuse when the page is locked, archived or deleted, and send `coedit.restored` (depends on T102, T056, T027, T058)
- [X] T105 [US5] Create `apps/live/src/coedit/edit-recovery.ts` following "Edits that lose their place" in R12, using the restore markers from `state/`, and send `coedit.edits_recovered` to the author (depends on T104)
- [X] T106 [US5] Implement `POST P/versions/<id>/restore/` in `apps/api/plane/app/views/page/version.py`, routed in `apps/api/plane/app/urls/page.py`, calling the live server through the signed client and recording `version_restored` (depends on T103, T104)
- [X] T107 [US5] Send `Idempotency-Key` from `apps/web/services/page/project-page-version.service.ts` and use the restore route from stage 5 in place of clearing and refilling the editor (A19) in `apps/web/components/pages/editor/page-root.tsx` and `apps/web/components/pages/version/main-content.tsx`, with confirmation and an error state (depends on T106)
- [X] T108 [US5] Show time, contributors and reason in `apps/web/components/pages/navigation-pane/tab-panels/version-history.tsx`, extend `TPageVersion` in `packages/types/src/page/core.ts`, and show notices for `coedit.restored` and `coedit.edits_recovered` with a link to the version in `apps/web/components/pages/version/restore-notice.tsx` (depends on T107)
- [X] T109 [US5] Add the US5 strings to `packages/i18n/src/locales/<lang>/page.json` for all locales with the `translate` skill and run the sync check (depends on T108)
- [X] T110 [US5] Run quickstart Scenario 5 from `specs/001-live-coedit/quickstart.md` and time SC-009; fix what fails (depends on T109, T105)

**Checkpoint**: Stages 1 to 5 work together.

---

## Phase 8: User Story 6 - Export a page to a faithful PDF (Priority: P4)

**Goal**: Readers export a faithful PDF, with an optional workspace template, without risk to the network or to live editing.

**Independent Test**: Export a reference page with every block type, with and without a template, and compare it with the screen. Repeat as a user without access to one embed.

### Tests for User Story 6 ⚠️

- [X] T111 [P] [US6] Contract tests in `apps/api/plane/tests/contract/app/test_page_export_template_app.py`: roles, guest fields, other workspace is 404, and every rule in `contracts/export-template.md` rejected with its path
- [X] T112 [P] [US6] Tests in `apps/live/tests/lib/pdf/pdf-coverage.test.ts` and `apps/live/tests/lib/pdf/template.test.ts`: every schema node has a renderer (R17), the reference set matches in content, order and structure (SC-010), and field values such as `{{author}}` print literally
- [X] T113 [P] [US6] Tests in `apps/live/tests/services/pdf-export/coedit-export.test.ts`: hostile images from quickstart Scenario 6, the 200-image limit, placeholder for an inaccessible embed, timeout, memory limit, a fourth export refused, a missing `audience`, and a foreign `Origin`

### Implementation for User Story 6

- [X] T114 [US6] Implement the layout validator in `apps/api/plane/utils/coedit/export_template.py`, the serializer in `apps/api/plane/app/serializers/page_export_template.py`, and the views in `apps/api/plane/app/views/page/export_template.py`, routed in `apps/api/plane/app/urls/page.py`, enforcing data-model.md `PageExportTemplate.name` and data-model.md `PageExportTemplate.layout`. Every lookup filters by workspace, `asset_id` must be an upload in the same workspace, and changes are recorded in the audit log (depends on T111, T028)
- [X] T115 [US6] Add `POST /api/internal/live/embeds/resolve/` with a required `audience` to `apps/api/plane/app/views/live_internal/embed.py`. Add an internal template read to `apps/api/plane/app/views/live_internal/export_template.py` that returns a layout with its computed field values, and add that route to `specs/001-live-coedit/contracts/internal-live-api.md`, which does not list it yet (depends on T093, T114)
- [X] T116 [P] [US6] Create `apps/live/src/services/pdf-export/images.ts`: uploads through the requester's own access, external images through T031, JPEG, PNG, WebP and GIF only, FR-044 limits, one placeholder, and a count of omitted images (depends on T113, T032)
- [X] T117 [P] [US6] Add renderers for page and work item embeds, their placeholder and link, and any node missing from the registry in `apps/live/src/lib/pdf/node-renderers.tsx` and `apps/live/src/lib/pdf/styles.ts` (depends on T112)
- [X] T118 [US6] Create `apps/live/src/lib/pdf/template.tsx` (header, footer, cover and section styles) with its own strict validation, and use it in `apps/live/src/lib/pdf/plane-pdf-exporter.tsx` (depends on T117)
- [X] T119 [US6] Create `apps/live/src/services/pdf-export/render-process.ts` and `render-child.ts`: decode and render in a child process with a heap limit and an RSS watchdog, killed at 120 s. Add the child entry to `apps/live/tsdown.config.ts` and check that `apps/live/Dockerfile.live` ships it (depends on T116, T118)
- [X] T120 [US6] Update `apps/live/src/services/pdf-export/pdf-export.service.ts` to read the snapshot and log tail at one position, resolve embeds as the requester, apply a template and enforce the limits in R15 with the `coedit:export:<user>` key. Record `page_exported` (depends on T119, T115)
- [X] T121 [US6] Extend `apps/live/src/schema/pdf-export.ts` and `apps/live/src/controllers/pdf-export.controller.ts` with the fields, statuses, `Origin` rule and `X-Export-Omitted-Images` header in `contracts/rest-api.md`. Accept JSON only, allow `templateLayout` for workspace admins only, and add `POST /internal/pdf-export/` with a required `audience` to `apps/live/src/controllers/internal.controller.ts`. Keep stage 0 to 5 requests working (depends on T120, T058)
- [X] T122 [US6] Use the live route from stage 6 in `apps/web/components/pages/modals/export-page-modal.tsx`, with a template choice, progress, the omitted image count, and messages for 422, 429 and 504. Add `apps/web/services/page/page-export.service.ts` (depends on T121)
- [X] T123 [US6] Create the template settings: `apps/web/components/workspace/settings/page-export-templates/` (list, form, preview, delete), the store `apps/web/store/pages/export-template.store.ts`, the page at `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/page-export-templates/page.tsx`, its route in `apps/web/app/routes/core.ts` and its admin-only entry in `packages/constants/src/settings/workspace.ts`, hidden below stage 6 (depends on T122, T114)
- [X] T124 [US6] Add the US6 strings to `page.json` and `workspace-settings.json` under `packages/i18n/src/locales/<lang>/` for all locales with the `translate` skill and run the sync check (depends on T123)
- [X] T125 [US6] Run quickstart Scenario 6 from `specs/001-live-coedit/quickstart.md`. Add `apps/live/tests/load/export.ts` to time a 50-page document with 20 images (SC-011) and typing delay during exports (FR-047); fix what fails (depends on T124)

**Checkpoint**: Stages 1 to 6 work together.

---

## Phase 9: User Story 7 - Catch up over an intermittent mobile connection (Priority: P5)

**Goal**: A client without a live connection brings its copy of a page up to date over HTTP.

**Independent Test**: Record a position, edit the page elsewhere, request the changes since that position, and see the client's copy match the page.

### Tests for User Story 7 ⚠️

- [X] T126 [P] [US7] Contract tests in `apps/api/plane/tests/contract/app/test_page_coedit_catch_up_app.py`: paging without gaps, `limit` and 1 MiB bounds, one update larger than 1 MiB, pruned, unknown and future positions return `state`, an unparseable `since` is 400, uniform 404, 429 with `Retry-After`, and no authorship in the response
- [X] T127 [P] [US7] Test in `apps/live/tests/coedit/catch-up-replay.test.ts` that applying `ops`, and `state` followed by `ops`, reproduces the document, including after a restore

### Implementation for User Story 7

- [X] T128 [US7] Implement `GET /api/live/<page_id>/ops/` in `apps/api/plane/app/views/page/catch_up.py`, routed in `apps/api/plane/app/urls/page.py`, using the resolver and one consistent read of the log, as in "Catch-up" of `contracts/rest-api.md` (depends on T126, T023, T014, T015)
- [X] T129 [US7] Run quickstart Scenario 7 from `specs/001-live-coedit/quickstart.md` and fix what fails (depends on T128, T127)

**Checkpoint**: All user stories work.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Turning the feature off, deployment, and checks that span stories

- [X] T130 Finish lowering the stage in `apps/api/plane/db/management/commands/coedit_stage.py`: flush pages whose log is ahead of their snapshot, stop without switching if any flush fails, then switch, then make open sessions reconnect in legacy mode. Extend `apps/api/plane/tests/unit/utils/test_coedit_stage_command.py`. This is needed before any customer workspace is enabled (depends on T058, T041)
- [X] T131 [P] Pass `FEATURE_COEDIT` and `LIVE_SERVER_SECRET_KEY` to both the API and live services in `docker-compose.yml`, `deployments/cli/community/docker-compose.yml`, `deployments/cli/community/variables.env` and `deployments/aio/community/variables.env`
- [X] T132 [P] Document the deployment order, the stage command, blocking internal routes on custom proxies, the limits and the metrics in `deployments/cli/community/README.md`, `deployments/aio/community/README.md` and `deployments/kubernetes/community/README.md`
- [X] T133 [P] Add an exposure matrix test in `apps/api/plane/tests/contract/app/test_page_coedit_exposure_app.py` covering every role and embed depth over live state, version preview, export input and catch-up, with no restricted content or disallowed email (SC-006)
- [X] T134 [P] Check keyboard use, focus and screen reader labels in `apps/web/components/pages/{presence,offline,embeds}/` and `apps/web/components/workspace/settings/page-export-templates/`, and run the `react-doctor` skill on the changed React code
- [X] T135 Run the automated checks in `specs/001-live-coedit/quickstart.md` (API tests, live and editor tests, `pnpm check`, `ruff`, i18n sync) and fix what fails
- [X] T136 Run quickstart Scenario 8 from `specs/001-live-coedit/quickstart.md` and a full load and failure run with every stage on; record the results against SC-001 to SC-012 in the pull request. SC-013 is measured in the design-partner trials (depends on T130, T135)

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Phase 1 Setup ─▶ Phase 2 Foundational ─▶ US1 (stage 1) ─┬─▶ US2 (stage 2)
                                    │                    ├─▶ US3 (stage 3)
                                    │                    ├─▶ US4 (stage 4) ─▶ US6 (stage 6)
                                    │                    └─▶ US5 (stage 5)
                                    └─▶ US7 (stage 7; build needs only Phase 2)
All stories ─▶ Phase 10 Polish
```

### User Story Dependencies

| Story | Needs | Why |
|---|---|---|
| US1 | Phase 2 | The base for every other story |
| US2 | US1 | Uses its connection, guard and provider |
| US3 | US1 | Extends its store, queue and provider. Late merges use the version routes from Phase 2 |
| US4 | US1 | Uses snapshots for change signals |
| US5 | US1 | Restores through the change log |
| US6 | US1, US4 | Reads the log and resolves embeds |
| US7 | Phase 2 | Reads the log. T127 covers restores, so run that case after US5 |

Building can overlap, but **release follows story order**, because a stage includes all lower ones (FR-052).

T130 is listed in Phase 10 but depends only on US1. Finish it before stage 1 reaches a customer workspace.

### Within Each User Story

- Tests first, and failing, before the implementation they cover
- API, then shared editor logic, then live server, then web
- Strings after the interface that uses them; the quickstart scenario last

### Files edited by several stories

Do not work on these at the same time in two stories: `apps/live/src/coedit/message-guard.ts`, `apps/live/src/coedit/snapshotter.ts`, `apps/live/src/controllers/internal.controller.ts`, `packages/editor/src/coedit/provider.ts`, `apps/api/plane/app/views/page/base.py`, `apps/api/plane/app/urls/page.py`, `apps/web/components/pages/editor/page-root.tsx`, `apps/web/components/pages/header/actions.tsx`, and `page.json` in each locale.

---

## Parallel Opportunities

| Group | Tasks that can run together |
|---|---|
| Setup | T001, T002, T003, T004 |
| Foundational, first | T005, T006, T007, T008, T009, T010, T011, T018, T019, T021, T030 |
| Foundational, tests | T013, T022, T025 |
| US1 tests | T034, T035, T036, T037, T038, T039 |
| US1 shared logic | T044, T045, T046, T047 |
| US2 | T068, T069; then T070 with T072 |
| US3 | T077, T078, T082; then T079 with T080 |
| US4 | T089, T090, T091; then T092 with T096 |
| US5 | T101, T102; then T103 with T104 |
| US6 | T111, T112, T113; then T114, T116, T117 |
| US7 | T126, T127 |
| Polish | T131, T132, T133, T134 |

### Parallel Example: User Story 1

```bash
# Tests first:
Task: "T034 contract tests for the internal content routes"
Task: "T036 content policy tests in packages/editor"
Task: "T038 lease, guard, change log and snapshotter tests in apps/live"

# Then the shared logic, one file each:
Task: "T044 packages/editor/src/coedit/messages.ts"
Task: "T045 packages/editor/src/coedit/content-policy.ts"
Task: "T046 packages/editor/src/coedit/sync-state.ts"
Task: "T047 packages/editor/src/coedit/offline-store.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phases 1 and 2. The four fixes can ship at once, without the flag.
2. Complete US1 and run T067.
3. **STOP and VALIDATE** on internal workspaces, with `COEDIT_POLICY_MODE=report` first to find legitimate old content that the policy would refuse. Do not use report mode for customers, since it does not enforce FR-011.
4. Complete T130 and T131 before enabling stage 1 for a customer.

### Incremental Delivery

Add US2 to US7 in order. For each: run its quickstart scenario, release with the stage unchanged, confirm that every live replica runs the new version, then raise the stage by one per workspace.

### Parallel Team Strategy

After US1, one developer can take US2 then US3 (same provider code), another US4 then US6, and a third US5. US7 can be built at any time after Phase 2.

---

## Notes

- Commit after each task or logical group, and stop at any checkpoint to validate the story.
- Open pull requests against `preview`.
- After each phase, run the checks in `AGENTS.md` for the packages you changed.

---

## Validation results

For the pull request (T136). Measured on one machine with the real API, Celery, PostgreSQL, Redis and two live servers,
at stage 7, with the scripts in `apps/live/tests/load/`. Runs lasted about one minute; repeat with `--minutes 10` before a release.

| Criterion | Result |
|---|---|
| SC-001 propagation, 25 editors | p95 16 ms, p99 31 ms |
| SC-002 divergence, missing edits | 0 of 25 people, 0 edits |
| SC-003 resyncs | 50 of 50 without user action, 0 of 250 edits lost |
| SC-004 server killed while typing | 0 of 1,017 saved edits lost |
| SC-007 open a page of 20,000 words | p95 508 ms (server and client library, without rendering in a browser) |
| SC-008 embed refreshed | 3.0 s |
| SC-009 restore | 0.5 to 1.9 s for the request; earlier content recovered. The time a person needs was not measured |
| SC-011 export, 60 pages with 20 images, two at a time | p95 16.5 s |
| FR-047 typing during exports | p95 31 ms, p99 253 ms |

Access: removal, demotion, lock and sign-out took effect within 4 s, and within 29 s with no Redis notification. With the
API down, new sessions were refused, the open one closed after 5 minutes, and text typed meanwhile was saved 2 s after the
API returned.

**Not run in a browser**, because none was available: the web interface as such, reopening a page offline after a browser
restart, replacement of the old service worker, sign-out with several tabs, a full storage quota, and keyboard and screen
reader use. The logic behind the offline store, the queue and sign-out is covered by the tests of `packages/editor`. SC-006, SC-010 and SC-012 rest
on automated tests, not on a measurement.
