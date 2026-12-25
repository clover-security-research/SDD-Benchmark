# Tasks: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Input**: Design documents from `/specs/001-live-coedit/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires unit tests for every feature, and the plan's testing approach lists what must be proven.

**Organization**: One phase per user story, in priority order. That is also the release order required by FR-062.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run at the same time as the other [P] tasks in its group. It touches different files and depends only on earlier groups.
- **[Story]**: The user story the task belongs to (US1 to US7).
- "data-model.md: `Entity.field`" means the rules for that field are defined there and are not repeated here.

## Rules for every task

- New `.py`, `.ts` and `.tsx` files start with the header in `COPYRIGHT.txt`.
- Except for tasks marked "both flag states", behaviour with `FEATURE_COEDIT` off must not change (FR-060).
- Never log page content, cookies, tokens or internal request bodies (FR-063).
- Take limits from the two limits files (T005, T006). Do not write the numbers elsewhere.
- API tests go in `apps/api/plane/tests/`, live server tests in `apps/live/tests/`, and editor tests in `packages/editor/src/**/__tests__/*.test.ts` (the Vitest config only picks up `.test.ts`). `apps/web` has no test runner, so keep its components thin.
- Locale tasks use the `translate` skill, change all 22 locales, and end with `pnpm --filter=@plane/i18n sync:check`.

## Decisions made while writing the tasks

Nobody was available to confirm these. They fill small gaps in the design documents and do not change them.

| Decision | Reason |
|---|---|
| A page write in old mode moves `head_seq`, `snapshot_seq` and `log_floor_seq` to `head_seq + 1`, instead of only raising the floor | If only the floor moved, a client already at `head_seq` would be told it is up to date and would miss the old-mode write |
| New internal routes on the live server use their own secret check. The existing `requireSecretKey` is not changed | Refusing default secrets on existing routes would change behaviour with the flag off |
| The shared SSRF address list lives in `apps/api/plane/tests/fixtures/`, and the live server's tests read it from there | The API test image contains only `apps/api` |
| Duplicating a page first compacts the source page | `Page.description_html` can be up to 10 s behind the change log |
| Recovery of an unattended page may create an `idle` version | Otherwise a node that dies before the 2-minute idle point would leave the last edits without a version |
| `fake-indexeddb` is added as a development-only dependency of `packages/editor` | The offline store cannot be tested without IndexedDB. The plan rules out new runtime packages only |
| A full catch-up first asks the live server to compact the page. If that fails, it serves the stored snapshot with the snapshot's own position | The client then fetches the remaining changes incrementally, so the result is still correct |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Two standalone defect fixes, configuration, and limits.

### Standalone fixes (both flag states, one pull request each)

Each fix can be dropped in review without affecting the rest ([research.md](./research.md) R14).

- [X] T001 [P] Fix version capture in `apps/api/plane/bgtasks/page_version_task.py`: read `page.description_json` in place of the missing `page.description`, in both the update and create branches. Add `apps/api/plane/tests/unit/bg_tasks/test_page_version_task.py` covering create, update within 10 minutes, and the 20-row trim
- [X] T002 [P] Create shared SSRF test vectors (address, blocked or allowed) in `apps/api/plane/tests/fixtures/blocked_addresses.json`, covering every range in `apps/api/plane/utils/ip_address.py`, IPv4-mapped IPv6 and unusual literal forms. Check them against the API's list in `apps/api/plane/tests/unit/utils/test_ip_address_vectors.py`
- [X] T003 Implement `apps/live/src/lib/safe-fetch.ts` as described in research.md R11: `http` on port 80 and `https` on port 443 only, custom `lookup` that connects to the address it checked, separate check for address literals, at most 3 redirects re-checked by hand, no credentials, and size and time limits. Test in `apps/live/tests/lib/safe-fetch.test.ts` with the vectors from T002, a redirect to a private address, and DNS answers that change between checks
- [X] T004 Close the PDF export SSRF hole: in `apps/live/src/services/pdf-export/pdf-export.service.ts` fetch linked images through `safe-fetch.ts` and pass them on as data. Fetch signed upload addresses on a separate path that refuses redirects. In `apps/live/src/lib/pdf/node-renderers.tsx` make `image` and `imageComponent` render only supplied data, or an "image unavailable" marker. Extend `apps/live/tests/lib/pdf/pdf-rendering.test.ts` to prove the renderer makes no request (depends on T003)

### Configuration

- [X] T005 [P] Create `apps/api/plane/utils/coedit/__init__.py` and `apps/api/plane/utils/coedit/limits.py` with the API-side constants from data-model.md section 6, plus the version timings and retention periods in section 1
- [X] T006 [P] Create `apps/live/src/coedit/limits.ts` with the live-side constants from data-model.md section 6 and the Redis expiry times in section 2
- [X] T007 [P] Pass `FEATURE_COEDIT` (default `0`) and `LIVE_SERVER_SECRET_KEY` to the API's web, worker and beat processes in `docker-compose.yml`, `docker-compose-local.yml`, `docker-compose-test.yml`, `deployments/cli/community/{docker-compose.yml,variables.env}` and `deployments/aio/community/{start.sh,variables.env}`. Check what the swarm and kubernetes folders under `deployments/` need. Add both variables to `apps/api/.env.example`
- [X] T008 [P] Return 404 for `/api/internal/*` and `/live/internal/*`, ahead of the existing API and live routes, in `apps/proxy/Caddyfile.ce` and `apps/proxy/Caddyfile.aio.ce`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The flag, the access rule, the change log tables, the internal channel, and the embed node that every release must already understand.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

### Tests

- [X] T009 [P] Write `apps/api/plane/tests/unit/settings/test_coedit_flag.py`: off by default; on with a real secret; stays off, with a system check error, when the secret is empty, `secret-key` or `change-this-key-on-deployment`
- [X] T010 [P] Write a table-driven test in `apps/api/plane/tests/unit/utils/test_page_access.py` for each role (owner, admin, member, guest with and without `guest_view_all_features`, non-member, deactivated) against each page state (public, private, locked, archived, deleted, project archived, linked to several projects), asserting capability and read-only reason
- [X] T011 [P] Write `apps/api/plane/tests/unit/utils/test_embed_sanitizer.py`: `content-embed-component` survives with its three allowed attributes; every other attribute and any inner content is removed
- [X] T012 [P] Write `packages/editor/src/extensions/__tests__/content-embed.test.ts`: the node survives HTML → Yjs → HTML using the server codecs, and drops unknown attributes

### API

- [X] T013 Add `FEATURE_COEDIT` and `LIVE_SERVER_SECRET_KEY` to `apps/api/plane/settings/common.py`. Create `apps/api/plane/utils/coedit/flag.py` with `is_coedit_enabled()`, a view mixin that returns 404 when the flag is off, and a Django system check for unsafe secrets. Register the check in the app config
- [X] T014 Create `apps/api/plane/db/models/page_collab.py` and export its models from `apps/api/plane/db/models/__init__.py`. data-model.md: `PageCollabState.page`, `PageCollabState.initialized`, `PageCollabState.head_seq`, `PageCollabState.snapshot_seq`, `PageCollabState.log_floor_seq`, `PageCollabState.last_change_at`, `PageCollabState.last_version_seq`, `PageCollabState.last_version_at`; data-model.md: `PageChange.id`, `PageChange.page`, `PageChange.seq`, `PageChange.change_id`, `PageChange.update`, `PageChange.kind`, `PageChange.author`, `PageChange.queued_at`, `PageChange.created_at`; data-model.md: `PageChangeClient.page`, `PageChangeClient.client_id`, `PageChangeClient.user`
- [X] T015 Add the new `PageVersion` columns in `apps/api/plane/db/models/page.py`. data-model.md: `PageVersion.reason`, `PageVersion.name`, `PageVersion.at_seq`, `PageVersion.contributors`, `PageVersion.restored_from`
- [X] T016 Generate one migration for T014 and T015 with `uv run python manage.py makemigrations db -n live_coedit` and commit it with the regenerated `apps/api/migrations_lockfile.txt`
- [X] T017 Create `apps/api/plane/utils/page_access.py`: one function returning capability (`none`, `read`, `write`), read-only reason and project for a user and page, following research.md R3. Start from the rules in `apps/api/plane/app/views/page/live.py` and `apps/api/plane/app/permissions/page.py`, and add active workspace membership, project archive, lock and archive. Read from the primary database. Add a bulk form for many (user, page) pairs without a query per pair. Makes T010 pass
- [X] T018 [P] Create `apps/api/plane/utils/coedit/audit.py` with structured helpers for the `plane.coedit.audit` and `plane.coedit.metric` loggers (who, what, when, page ID), and configure both loggers in `apps/api/plane/settings/local.py` and `apps/api/plane/settings/production.py`
- [X] T019 [P] Allow `content-embed-component` in `apps/api/plane/utils/content_validator.py`. data-model.md: `contentEmbed.id`, `contentEmbed.source_type`, `contentEmbed.source_id`. The global `*` attributes must not widen this tag's list. Makes T011 pass
- [X] T020 Create `apps/api/plane/app/permissions/live_server.py` (constant-time check of `live-server-secret-key`, refusing unsafe secrets with 401) and `apps/api/plane/app/views/internal/base.py` with a base view that has no session authentication and a helper that loads the real session and active user from a `cookie` in the body. Route `api/internal/live/` in `apps/api/plane/urls.py` through a new `apps/api/plane/app/urls/internal.py`. Make sure `apps/api/plane/middleware/logger.py` never logs these bodies
- [X] T021 Create `apps/api/plane/utils/coedit/live_client.py` for the "API → live server" calls in contracts/internal-api.md (compact, initialize, replace-assets, restore), with timeouts and typed errors that callers can turn into 503

### Live server

- [X] T022 [P] Add `reason` to `AppError` in `apps/live/src/lib/errors.ts`, so that Hocuspocus passes the refusal reasons in contracts/live-protocol.md to the client
- [X] T023 [P] Add a `requireInternalSecret` middleware to `apps/live/src/lib/auth-middleware.ts`: constant-time comparison, refusing empty and shipped-default secrets. Leave `requireSecretKey` as it is. Test in `apps/live/tests/lib/auth-middleware.test.ts`
- [X] T024 Create `apps/live/src/services/coedit.service.ts`, a typed client for every "Live server → API" endpoint in contracts/internal-api.md. It must tell apart a definite `page_not_accessible` answer, a refusal, `coedit_disabled`, and "unavailable" (bare 404, 5xx, timeout)

### Editor and types

- [X] T025 [P] Add co-edit types to `packages/types/src/page/core.ts`: `coedit_enabled`, capability, read-only reasons, version reasons and extra version fields, and embed references
- [X] T026 Create the `contentEmbed` node in `packages/editor/src/extensions/content-embed/{extension-config.ts,extension.tsx,types.ts,index.ts}`, with the attributes of data-model.md: `contentEmbed.id`, `contentEmbed.source_type`, `contentEmbed.source_id`. Render the unavailable placeholder only. Register it in `packages/editor/src/constants/extension.ts`, `packages/utils/src/editor/common.ts`, `packages/editor/src/extensions/core/without-props.ts` and `packages/editor/src/extensions/document-extensions.tsx`, in both flag states and with no way to insert it yet. Makes T012 pass
- [X] T027 [P] In `packages/editor/src/hooks/use-yjs-setup.ts`, record the current account as owner in the existing IndexedDB store, and mark the store as shared if another account opens it (research.md R6). Old-mode behaviour is otherwise unchanged. This must be released before the flag is first turned on. Test in `packages/editor/src/hooks/__tests__/use-yjs-setup.test.ts`

**Checkpoint**: Tables exist, both servers can call each other safely, and every component understands the embed node. Nothing visible has changed.

---

## Phase 3: User Story 1 - Edit a page together, live (Priority: P1) 🎯 MVP

**Goal**: Several people edit one page at once. A change is stored before anyone else sees it, and lost access takes effect within 60 seconds.

**Independent Test**: Open one page as two editors and one viewer, edit simultaneously, and confirm that all three converge on identical content, no edit is lost, and the viewer cannot change anything. Then run "Phase 0" in [quickstart.md](./quickstart.md).

### Early check

- [X] T028 [US1] Prove that the editor works when the document it edits is not the provider's document: test `unique-id`, the title editor and `PageRenderer` in `packages/editor/src/coedit/__tests__/two-document.test.ts`. If an extension needs provider members, define the small adapter named in research.md ("To verify while building") in `packages/editor/src/coedit/provider-adapter.ts`

### Tests for User Story 1

> Write these first and confirm that they fail.

- [X] T029 [P] [US1] Contract test for `access-checks/` in `apps/api/plane/tests/contract/app/test_coedit_access_checks_app.py`: 401 without the secret, 200 checks in one call, signed-out and deactivated sessions, identical answers for "no access" and "does not exist", and a user ID in the body being ignored
- [X] T030 [P] [US1] Contract test for `state/`, `initialize/` and `changes/` in `apps/api/plane/tests/contract/app/test_coedit_commit_app.py`: order, repeated `change_id`, one refused entry among accepted ones, lost write access, lock, archive, borrowed client ID, simultaneous initialize, `coedit_disabled`
- [X] T031 [P] [US1] Contract test for `snapshot/` and version rules in `apps/api/plane/tests/contract/app/test_coedit_snapshot_app.py`: older and future `seq`, sanitizing, `periodic` and `idle` versions, no version without changes, contributors, allowed while the flag is off
- [X] T032 [P] [US1] Contract test for changed routes in `apps/api/plane/tests/contract/app/test_coedit_flag_routes_app.py`: 409s with the flag on, unchanged responses with it off, `live-access` additions, tail compaction on an old-mode read, positions after an old-mode write, and duplication
- [X] T033 [P] [US1] Unit tests in `apps/api/plane/tests/unit/bg_tasks/test_coedit_page_collab_task.py` and `test_cleanup_task.py`: tail recovery, log trimming and floor, each retention age band, always keeping the newest version, and 20-row trims that ignore rows with a `reason`
- [X] T034 [P] [US1] Hostile-client tests in `apps/live/tests/coedit/message-gate.test.ts`: disallowed message types, oversized, malformed and too-frequent messages, unknown top-level types, clock gaps, writes from a viewer, page size limit with deletions still allowed
- [X] T035 [P] [US1] Tests in `apps/live/tests/coedit/commit-queue.test.ts`: order across connections, batching while a commit is in flight, retry with the same IDs, closing after 30 s, no broadcast before commit
- [X] T036 [P] [US1] Tests in `apps/live/tests/coedit/session-registry.test.ts` and `apps/live/tests/lib/auth.test.ts`: every refusal reason, `Origin` rules, downgrade, upgrade, close, a session missing from the response, and read-only after 5 minutes without confirmation
- [X] T037 [P] [US1] Two-node tests with Redis in `apps/live/tests/integration/coedit-multi-node.test.ts`: convergence, simultaneous first load, lost Redis message repaired before a snapshot, compaction on a node without the page open, and an acknowledged change surviving a killed node
- [X] T038 [P] [US1] Tests in `packages/editor/src/coedit/__tests__/client.test.ts`: one batch in flight, removal only on `change.accepted`, resend after a dropped connection, refused changes kept apart, local undo that never undoes other people's changes

### Implementation for User Story 1 — API

- [X] T039 [US1] Implement `POST access-checks/` in `apps/api/plane/app/views/internal/access_checks.py` using the bulk form of `page_access.py`, returning identity (never email), capability, reason, `head_seq` and `coedit_enabled`. Return an empty `embeds` list until T092. Makes T029 pass
- [X] T040 [US1] Implement the commit transaction in `apps/api/plane/utils/coedit/commit.py` and `state/`, `initialize/` and `changes/` in `apps/api/plane/app/views/internal/pages.py`, following contracts/internal-api.md. Lock `PageCollabState`, then check session, write access, lock, archive and client ID ownership for each entry. data-model.md: `PageCollabState.initialized`, `PageCollabState.head_seq`, `PageChange.seq`, `PageChange.change_id`, `PageChange.author`, `PageChangeClient.client_id`, `PageChangeClient.user`. Makes T030 pass
- [X] T041 [US1] Implement `apps/api/plane/utils/coedit/snapshot.py`, `apps/api/plane/utils/coedit/versions.py` and the `snapshot/` endpoint in `apps/api/plane/app/views/internal/pages.py`: sanitize, store, run `page_transaction`, and create `periodic` and `idle` versions. data-model.md: `PageCollabState.snapshot_seq`, `PageCollabState.last_version_seq`, `PageCollabState.last_version_at`, `PageVersion.reason`, `PageVersion.at_seq`, `PageVersion.contributors`. Makes T031 pass (depends on T040)
- [X] T042 [US1] In `apps/api/plane/app/views/page/base.py`, with the flag on: return 409 `PAGE_COEDIT_ACTIVE` as listed in contracts/app-api.md, add `coedit_enabled` to the page detail, and compact the source before duplicating. With the flag off and a co-edit row present: compact any tail before serving the description, and after an old-mode content or title write move the three sequence numbers as decided above. Add the code to `apps/api/plane/utils/error_codes.py`
- [X] T043 [US1] In `apps/api/plane/app/views/page/live.py`, add the `coedit` object to `?action=view` when the flag is on, using `page_access.py`. Leave the existing fields and flag-off response unchanged. Together with T042, makes T032 pass
- [X] T044 [US1] In `apps/api/plane/bgtasks/copy_s3_object.py`, with the flag on, send the asset ID mapping for duplicated pages to `replace-assets` through `live_client.py`, and do not write the page document directly. Extend `apps/api/plane/tests/unit/bg_tasks/test_copy_s3_objects.py`
- [X] T045 [US1] Create `apps/api/plane/bgtasks/page_collab_task.py` with two tasks: compact pages whose tail has waited more than 5 minutes, and trim the log per data-model.md: `PageCollabState.log_floor_seq`, `PageChange.created_at`. Schedule both in `apps/api/plane/celery.py` and add the module to the Celery imports in `apps/api/plane/settings/common.py`
- [X] T046 [US1] Apply the retention rule in data-model.md section 1 ("PageVersion") in `apps/api/plane/bgtasks/cleanup_task.py`, and make the 20-row trims there and in `apps/api/plane/bgtasks/page_version_task.py` ignore rows with a `PageVersion.reason`. Together with T045, makes T033 pass

### Implementation for User Story 1 — live server

- [X] T047 [US1] In `apps/live/src/lib/auth.ts`, add the co-edit branch: `Origin` check, protocol version, refusal reasons, and identity from the API. Treat only a definite API answer as `access-denied`. Extend the context type in `apps/live/src/types/index.ts`
- [X] T048 [US1] Implement `apps/live/src/coedit/message-gate.ts`: message type allowlist, validation in the order given in contracts/live-protocol.md, `change.meta` pairing, and the token buckets of data-model.md: `CollaborationSession.rateBucket`. Allowed top-level types are in data-model.md section 5. Makes T034 pass
- [X] T049 [US1] Implement `apps/live/src/coedit/document-state.ts`: load snapshot plus tail, initialize from HTML and title by compare-and-set, always use the stored document, fill gaps before saving, save after 10 s, and send `idle` after 2 minutes or when the last person leaves
- [X] T050 [US1] Implement `apps/live/src/coedit/commit-queue.ts`: one first-in, first-out queue per page, group commit, retries, then apply, broadcast and answer with `change.accepted` or `change.refused`. Makes T035 pass (depends on T048, T049)
- [X] T051 [US1] Implement `apps/live/src/coedit/session-registry.ts`: sessions with data-model.md: `CollaborationSession.sessionId`, `CollaborationSession.user`, `CollaborationSession.capability`, `CollaborationSession.readOnlyReason`, `CollaborationSession.lastConfirmedAt`, `CollaborationSession.cookie`; batched re-checks every 20 s; `session.ready`, `session.capability` and `session.closing`; `mode-changed` when the flag goes off; and connection limits in Redis (data-model.md section 2). Together with T047, makes T036 pass
- [X] T052 [US1] Wire the module into `apps/live/src/hocuspocus.ts` (`beforeHandleMessage`), `apps/live/src/lib/stateless.ts` and `apps/live/src/server.ts` (12 MiB WebSocket frame limit in both modes). Skip co-edit pages in `apps/live/src/extensions/database.ts` and `apps/live/src/extensions/title-sync.ts`. Changes arriving from Redis must be applied without a second commit
- [X] T053 [US1] Finish pending commits and save snapshots for co-edit pages at shutdown in `apps/live/src/lib/drain-server.ts`, and cover it in `apps/live/tests/lib/drain-server.test.ts`
- [X] T054 [US1] Create `apps/live/src/controllers/internal.controller.ts` with `compact`, `initialize` and `replace-assets` behind `requireInternalSecret`, and register it in `apps/live/src/controllers/index.ts`. Each works whether or not the page is open on that node. With T052, makes T037 pass
- [X] T055 [US1] Log refused access, access withdrawn mid-session, rejected changes, time to join, commit latency and `state.digest` mismatches as structured lines in `apps/live/src/coedit/metrics.ts` (FR-063, FR-064)

### Implementation for User Story 1 — editor and web

- [X] T056 [US1] Implement the two-document client in `packages/editor/src/coedit/client.ts`, an in-memory queue in `packages/editor/src/coedit/queue.ts`, message types in `packages/editor/src/coedit/protocol.ts` and the content hash in `packages/editor/src/coedit/digest.ts`, following research.md R5. Makes T038 pass (depends on T028)
- [X] T057 [US1] Create `packages/editor/src/hooks/use-coedit-setup.ts` with the same return shape as `use-yjs-setup.ts`: handle every refusal and closing reason, retry with backoff without giving up, and neither read nor write IndexedDB in this phase. Choose the mode in `packages/editor/src/contexts/collaboration-context.tsx` and extend `packages/editor/src/types/collaboration.ts`
- [X] T058 [US1] Bind body and title to the editor document, not `provider.document`, in `packages/editor/src/hooks/use-collaborative-editor.ts`, and switch to read-only in place when the capability changes, without losing the cursor or the document. Update `packages/editor/src/components/editors/document/collaborative-editor.tsx` to match
- [X] T059 [US1] Choose the mode from `coedit_enabled` in `apps/web/components/pages/editor/editor-body.tsx` and `page-root.tsx`, and add `coedit=1` to the connection. On `mode-changed`, reload the page details and reopen. In co-edit mode, disable `apps/web/hooks/use-page-fallback.ts` and the title PATCH reaction in `apps/web/store/pages/base-page.ts`
- [X] T060 [US1] Show read-only reasons and refused changes in `apps/web/components/pages/editor/coedit/session-notice.tsx`, correct the wording of `apps/web/components/pages/header/syncing-badge.tsx` for co-edit mode, and warn before closing a tab with unsent edits (`apps/web/hooks/use-reload-confirmation.tsx`)
- [X] T061 [US1] Add the strings for this story to `packages/i18n/src/locales/*/page.json` and `editor.json`

### Release checks for User Story 1

- [X] T062 [US1] Write a load script in `apps/live/tests/load/coedit-load.ts` (50 connections, 20 editors, 10 minutes; reports the 95th percentile of visibility delay, time to join, and final hashes), kept out of the default test run. Run it against SC-001 and SC-004 and record the result in the pull request. If it misses, follow research.md "To verify while building"
- [X] T063 [US1] With `FEATURE_COEDIT=0`, run the full existing API and live suites with no test edits (SC-014), then run every "Phase 0" row in `specs/001-live-coedit/quickstart.md` with the flag on

**Checkpoint**: Co-editing is safe for many writers and can be released on its own. Offline work is not kept yet, and the tab warns before closing.

---

## Phase 4: User Story 2 - See who is here and where they are working (Priority: P2)

**Goal**: People see who is on the page, where they are working, and who was recently active. Nobody receives data they should not have.

**Independent Test**: Join as two members and a guest member and inspect everything each client receives. No published-page surface exists, so test the visitor view at the presence service level.

### Tests for User Story 2

- [X] T064 [P] [US2] Tests in `apps/live/tests/coedit/presence.test.ts`: identity set by the server, false name or extra field refused, size and rate limits, expiry within 30 s, recent list trimmed to 5 minutes, two nodes, no email for anyone, display names containing `@`, and the visitor view holding only `active_count`
- [X] T065 [P] [US2] Tests in `packages/editor/src/coedit/__tests__/presence.test.ts`: cursor positions survive concurrent edits, state is throttled, and people who left are removed

### Implementation for User Story 2

- [X] T066 [US2] Implement `apps/live/src/coedit/presence.ts` with the keys and channel in data-model.md section 2 and a separate view for each recipient (contracts/live-protocol.md, "Presence by recipient"). Send a heartbeat every 10 s. Require an explicit audience and refuse `published` connections (research.md R8, R9). Makes T064 pass
- [X] T067 [US2] Route `presence.update` through `apps/live/src/coedit/message-gate.ts`, and start and stop presence from `apps/live/src/coedit/session-registry.ts`, including on lost access
- [X] T068 [US2] Implement `packages/editor/src/coedit/presence.ts`: send cursor, selection and current section, and feed `presence.state` into a local `Awareness` object. Makes T065 pass
- [X] T069 [US2] Create `packages/editor/src/extensions/presence-cursors.ts` using `yCursorPlugin`, with a visible name label on each cursor so that colour is not the only signal. Add styles in `packages/editor/src/styles/` and expose participants through the collaboration context
- [X] T070 [US2] Create `apps/web/components/pages/editor/coedit/participants.tsx` with avatars, sections, recent activity and a visitor count. It must work with keyboard and screen reader. Show it in `apps/web/components/pages/header/actions.tsx`
- [X] T071 [US2] Add the presence strings to `packages/i18n/src/locales/*/page.json`
- [X] T072 [US2] Run every "Phase 1" row in `specs/001-live-coedit/quickstart.md`, and repeat T062 with presence active

**Checkpoint**: Stories 1 and 2 work and can be released.

---

## Phase 5: User Story 3 - Edit offline and resync without losing work (Priority: P2)

**Goal**: Edits made offline survive a restart, merge exactly once, and are never applied without current write access.

**Independent Test**: Take one of two editors offline, edit on both sides, restart the offline browser, reconnect, and verify that the page contains both sets of edits exactly once.

### Tests for User Story 3

- [X] T073 [P] [US3] Tests in `packages/editor/src/coedit/__tests__/local-store.test.ts`: restart, account separation, the queue state transitions, failed writes setting `storageUnavailable`, several tabs, and import or deletion of old stores. The test environment (happy-dom) has no IndexedDB, so first add `fake-indexeddb` as a dev dependency in `packages/editor/package.json` and the catalog in `pnpm-workspace.yaml`
- [X] T074 [US3] Tests in `packages/editor/src/coedit/__tests__/resync.test.ts`: a backlog sent in parts, a drop partway, resend without duplicates, lost write access (edits kept), `access-denied` (store deleted), and `temporarily-unavailable` and `unauthenticated` (store kept)
- [X] T075 [P] [US3] Contract test in `apps/api/plane/tests/contract/app/test_coedit_long_offline_app.py`: the 30-day rule, one version per resync, `queued_at` in the future or missing, and a refused entry creating no version

### Implementation for User Story 3

- [X] T076 [US3] Implement `packages/editor/src/coedit/local-store.ts` on the database described in data-model.md section 4: data-model.md: `queue.state`, with the `document`, `queue` and `meta` stores. Store embed references only, never resolved content. Makes T073 pass together with T078
- [X] T077 [US3] Back `packages/editor/src/coedit/queue.ts` and `client.ts` with the local store: open from local content, sync, then send waiting entries in parts with `queued_at`. Use Web Locks to pick up entries left by closed tabs. Report `resync.result`. Makes T074 pass
- [X] T078 [US3] Import or delete old page stores in `packages/editor/src/coedit/legacy-store.ts` according to the owner recorded by T027 (research.md R6)
- [X] T079 [US3] Create the `before_offline_merge` version in `apps/api/plane/utils/coedit/commit.py` and return `long_offline`. data-model.md: `PageChange.queued_at`, `PageVersion.reason`. If the stored snapshot is behind `head_seq`, the version must still hold the content from just before the merge, so have the live server save a snapshot first in `apps/live/src/coedit/commit-queue.ts`. Write an audit line. Makes T075 pass
- [X] T080 [US3] Accept `resync.result` and log resync success in `apps/live/src/coedit/metrics.ts` (SC-003)
- [X] T081 [US3] Implement the status rules of data-model.md section 4 in `packages/editor/src/coedit/sync-status.ts`, with `packages/editor/src/coedit/__tests__/sync-status.test.ts`. Show them in `apps/web/components/pages/header/{offline-badge,syncing-badge}.tsx`, with a count, text and icon, and an announcement for screen readers
- [X] T082 [US3] Create `apps/web/components/pages/editor/coedit/refused-edits.tsx`: explain why edits were refused, and let the person copy them out or discard them. Tell the person after a long-offline merge, after `access-denied`, and when storage is unavailable
- [X] T083 [US3] Create `apps/web/hooks/use-sign-out.ts` with one warning for unsynced edits, and use it in every caller of `signOut` (`deactivate-account-modal.tsx`, `change-email-modal.tsx`, `switch-account-modal.tsx`, `account-commands.ts`, `user-menu-root.tsx`, `workspace-menu-root.tsx` under `apps/web/components/`, and `apps/web/layouts/auth-layout/workspace-wrapper.tsx`). Delete the account's local stores in `apps/web/store/user/index.ts`
- [X] T084 [US3] Add the offline, refused-edit and sign-out strings to `packages/i18n/src/locales/*/page.json` and `common.json`
- [X] T085 [US3] Run every "Phase 2" row in `specs/001-live-coedit/quickstart.md`. State the limit in research.md R7 (no page start-up without a network) in the pull request's release note

**Checkpoint**: Stories 1 to 3 work and can be released.

---

## Phase 6: User Story 4 - Embed live content from another page or work item (Priority: P3)

**Goal**: A block mirrors another page or work item, and each reader sees only what they could open themselves.

**Independent Test**: Embed a restricted page containing `MARKER-123` in a widely readable page. Compare what each reader's device receives, then change the source and confirm that the embed updates.

### Tests for User Story 4

- [X] T086 [P] [US4] Contract test in `apps/api/plane/tests/contract/app/test_embed_resolve_app.py`: identical `unavailable` results for restricted, deleted, other-workspace and unknown sources, with and without `known_revision`; work item rules including restricted guests; archived sources; nested references left unresolved; limits; `no-store`; 404 with the flag off
- [X] T087 [P] [US4] Unit test in `apps/api/plane/tests/unit/utils/test_embed_work_item_access.py` for each role and guest setting, compared with the existing work item detail endpoint
- [X] T088 [P] [US4] Tests in `apps/live/tests/coedit/embed-watch.test.ts`: changes are announced only to sessions that can read the source, lost access is announced once, and refused or unknown references are never reported
- [X] T089 [P] [US4] Tests in `packages/editor/src/coedit/__tests__/embed-tree.test.ts`: loops, 5 levels, 100 embeds in total, and the same source used repeatedly

### Implementation for User Story 4

- [X] T090 [US4] Create `apps/api/plane/utils/work_item_access.py` from the existing work item rules, without changing them. Makes T087 pass
- [X] T091 [US4] Implement `POST embeds/resolve/` in `apps/api/plane/app/views/embed/base.py`, `apps/api/plane/app/serializers/embed.py` and `apps/api/plane/app/urls/embed.py`, following contracts/app-api.md. Require an explicit audience and refuse `published`. Makes T086 pass
- [X] T092 [US4] Fill in `embeds` in `apps/api/plane/app/views/internal/access_checks.py`, and extend `apps/api/plane/tests/contract/app/test_coedit_access_checks_app.py`
- [X] T093 [US4] Publish `coedit:source-changed` (IDs only) after commit, from `apps/api/plane/utils/coedit/snapshot.py` for pages and from work item saves and deletes in `apps/api/plane/db/models/issue.py` through a helper in `apps/api/plane/utils/coedit/events.py`. Do nothing with the flag off, and never let a Redis failure break a save
- [X] T094 [US4] Implement `apps/live/src/coedit/embed-watch.ts` with data-model.md: `CollaborationSession.watchedEmbeds`. Accept `embed.watch` in `message-gate.ts`, send `embed.changed`, include embeds in the 20 s re-check, and save watched source pages within 2 s in `document-state.ts`. Makes T088 pass
- [X] T095 [US4] Implement ancestor, depth and count limits in `packages/editor/src/coedit/embed-tree.ts`. Makes T089 pass
- [X] T096 [US4] Create `apps/web/services/embed.service.ts` with batching, `known_revision`, re-resolving on `embed.changed` and every 30 s, and memory-only caching that drops content as soon as a source becomes unavailable
- [X] T097 [US4] Create `apps/web/components/editor/embeds/content/{root,placeholder,limit-notice}.tsx`: read-only nested rendering, a link to the source, and an accessible name. Connect it through `packages/editor/src/extensions/content-embed/extension.tsx` and `apps/web/hooks/pages/use-extended-editor-extensions.ts`
- [X] T098 [US4] Add an insert command to `packages/editor/src/extensions/additional-slash-command-options.tsx`, offered only in co-edit mode, with a picker in `apps/web/components/editor/embeds/content/picker.tsx` based on the existing entity search and limited to the same workspace
- [X] T099 [US4] Turn embeds into plain links with no title or content in the browser PDF and markdown exports in `apps/web/hooks/use-parse-editor-content.ts`
- [X] T100 [US4] Add the embed strings to `packages/i18n/src/locales/*/editor.json`
- [X] T101 [US4] Run every "Phase 3" row in `specs/001-live-coedit/quickstart.md`. Also check that `MARKER-123` appears nowhere in the container's stored page, versions, change log or IndexedDB (FR-032), and that updates meet SC-008

**Checkpoint**: Embeds work in live and offline views. From here on, do not roll back to a release older than Phase 2 of this list.

---

## Phase 7: User Story 5 - Review history and restore an earlier version (Priority: P3)

**Goal**: Anyone who can read a page can see its history, and anyone who can edit it can restore a version without losing anything.

**Independent Test**: Edit a page over time, restore an earlier version while another editor is typing, and confirm the result, the history entries, and that the restore can itself be undone.

### Early check

- [X] T102 [US5] Prove in `apps/live/tests/coedit/restore-diff.test.ts` that `updateYFragment` from `@tiptap/y-tiptap` runs on the server without an editor view and keeps the identity of unchanged blocks. If not, use the block-level fallback in research.md

### Tests for User Story 5

- [X] T103 [P] [US5] Contract test in `apps/api/plane/tests/contract/app/test_coedit_restore_app.py` for `restore/` and `restore-commit/`: each status in contracts/app-api.md, a version from another page, access lost just before commit, `stale_base`, both versions saved or neither, and restoring a "before restore" version
- [X] T104 [P] [US5] Contract test in `apps/api/plane/tests/contract/app/test_coedit_versions_app.py`: new fields without email, old rows without a `reason`, refusals identical to a missing page, and the unchanged flag-off response
- [X] T105 [P] [US5] Tests in `apps/live/tests/coedit/restore.test.ts`: simultaneous typing, retry after `stale_base`, title and body, two nodes, and queued offline edits that do not undo the restore

### Implementation for User Story 5

- [X] T106 [US5] Extend `apps/api/plane/app/views/page/version.py` and the version serializers in `apps/api/plane/app/serializers/page.py` with data-model.md: `PageVersion.reason`, `PageVersion.name`, `PageVersion.contributors`, `PageVersion.restored_from`. Check access with `page_access.py` when the flag is on. Makes T104 pass
- [X] T107 [US5] Implement `restore-commit/` in `apps/api/plane/utils/coedit/restore.py` and `apps/api/plane/app/views/internal/pages.py` as one transaction, with an audit line
- [X] T108 [US5] Implement `apps/live/src/coedit/restore.ts` and its route in `apps/live/src/controllers/internal.controller.ts`: build the smallest change for title and body, commit with up to 5 attempts, then broadcast. Makes T105 pass (depends on T102, T107)
- [X] T109 [US5] Implement `POST …/versions/<version_id>/restore/` in `apps/api/plane/app/views/page/version.py` and `apps/api/plane/app/urls/page.py`, calling the live server through `live_client.py`. Makes T103 pass
- [X] T110 [US5] Return `restored_since` in `change.accepted` from `apps/live/src/coedit/commit-queue.ts`, using the log's `restore` entries. When it is set, `packages/editor/src/coedit/client.ts` keeps a copy of the person's earlier content and offers it to them (extend `packages/editor/src/coedit/__tests__/resync.test.ts`)
- [X] T111 [US5] Show time, reason, contributors and restore details in `apps/web/components/pages/navigation-pane/tab-panels/version-history.tsx`, usable by keyboard and screen reader
- [X] T112 [US5] In co-edit mode, make `apps/web/components/pages/version/{root,main-content}.tsx` and `apps/web/components/pages/editor/page-root.tsx` confirm and call `restoreVersion` in `apps/web/services/page/project-page-version.service.ts`, not paste HTML. Show clear messages for 403, 409 and 503
- [X] T113 [US5] Resolve embeds for the current reader in the version preview, `apps/web/components/pages/version/editor.tsx`
- [X] T114 [US5] Add the history and restore strings to `packages/i18n/src/locales/*/page.json`
- [X] T115 [US5] Run every "Phase 4" row in `specs/001-live-coedit/quickstart.md`

**Checkpoint**: Stories 1 to 5 work and can be released.

---

## Phase 8: User Story 6 - Export a page to PDF (Priority: P4)

**Goal**: A PDF that matches the page, with embeds resolved for the exporting person and optional workspace templates, without affecting live editing.

**Independent Test**: Export a page with every block type, uploaded and linked images, and an embed, with and without a template, and compare it with the on-screen page.

### Tests for User Story 6

- [X] T116 [P] [US6] Contract test in `apps/api/plane/tests/contract/app/test_export_template_app.py`: roles, other workspaces, unknown keys and fields with exact error paths, foreign image IDs, limits, deletion of images, 404 with the flag off
- [X] T117 [P] [US6] Contract test in `apps/api/plane/tests/contract/app/test_export_template_internal_app.py` for `exports/assets/` and `exports/template/`: assets from other pages, sources the person cannot read, non-members
- [X] T118 [P] [US6] Tests in `apps/live/tests/services/pdf-export/worker.test.ts`: 60 s stop, memory limit, output and page count limits, empty environment, no network use, and the live server surviving a crash
- [X] T119 [P] [US6] Tests in `apps/live/tests/services/pdf-export/images.test.ts`: SVG refused, type taken from content, oversized dimensions, slow and corrupt files, count limit, and an export that still completes
- [X] T120 [P] [US6] Tests in `apps/live/tests/services/pdf-export/coedit-export.test.ts`: access lost before delivery, 429 limits, client title and author ignored, unreadable embeds as placeholders, nested limits, `published` audience refused, field values treated as plain text
- [X] T121 [P] [US6] Reference page with every supported block type in `apps/live/tests/lib/pdf/reference-page.test.ts`, asserting that all blocks appear in order (SC-010)

### Implementation for User Story 6 — templates

- [X] T122 [US6] Create `apps/api/plane/db/models/export_template.py` and export it. data-model.md: `ExportTemplate.workspace`, `ExportTemplate.name`, `ExportTemplate.definition`, `ExportTemplate.schema_version`. Add `EXPORT_TEMPLATE_ASSET` to `apps/api/plane/db/models/asset.py` and generate the migration with `makemigrations db -n export_template`
- [X] T123 [US6] Implement validation in `apps/api/plane/app/serializers/export_template.py`, matching contracts/export-template.schema.json with DRF serializers and no new dependency, and the endpoints in `apps/api/plane/app/views/export_template/base.py` and `apps/api/plane/app/urls/export_template.py`. Write audit lines for changes. Makes T116 pass
- [X] T124 [US6] Accept `EXPORT_TEMPLATE_ASSET` in the workspace asset flow in `apps/api/plane/app/views/asset/v2.py`: PNG or JPEG, workspace admins only, bound to one template
- [X] T125 [P] [US6] Write the matching Zod schema in `apps/live/src/schema/export-template.ts`, and test it in `apps/live/tests/schema/export-template.test.ts` against contracts/export-template.schema.json with shared valid and invalid examples

### Implementation for User Story 6 — export

- [X] T126 [US6] Implement `exports/assets/` and `exports/template/` in `apps/api/plane/app/views/internal/exports.py`. Makes T117 pass
- [X] T127 [US6] Gather images in `apps/live/src/services/pdf-export/images.ts`, using `safe-fetch.ts` for linked images and signed addresses for uploads, with the image limits in data-model.md section 6. Makes T119 pass
- [X] T128 [US6] Resolve embeds with the exporting person's cookie in `apps/live/src/services/pdf-export/embeds.ts`, applying the same loop, depth and count limits as `embed-tree.ts`. Render content, placeholder and notice in `apps/live/src/lib/pdf/node-renderers.tsx`
- [X] T129 [US6] Create the renderer process in `apps/live/src/services/pdf-export/worker.ts` and its parent in `worker-host.ts`, add the second entry to `apps/live/tsdown.config.ts`, and check that `apps/live/Dockerfile.live` and `Dockerfile.dev` include it. Makes T118 pass
- [X] T130 [US6] Render cover, header, footer and styles in `apps/live/src/lib/pdf/template.tsx` and `plane-pdf-exporter.tsx`. Insert the seven computed fields as plain text
- [X] T131 [US6] Rebuild the flag-on path in `apps/live/src/services/pdf-export/pdf-export.service.ts`, `apps/live/src/schema/pdf-export.ts` and `apps/live/src/controllers/pdf-export.controller.ts`: required audience, latest content including the log tail, `templateId`, `Origin` check, Redis concurrency limits in `concurrency.ts`, access check before the first byte, `no-store`, the statuses in contracts/app-api.md, audit and success metrics. Add `/preview` for workspace admins. Makes T120 and T121 pass
- [X] T132 [US6] In co-edit mode, send PDF exports from `apps/web/components/pages/modals/export-page-modal.tsx` to the server, with a template choice, progress and clear limit messages. Keep the markdown export
- [X] T133 [US6] Create `apps/web/services/export-template.service.ts` and `apps/web/store/export-template.store.ts`, register the store in `apps/web/store/root.store.ts`, and add template types in `packages/types/src/page/export-template.ts`
- [X] T134 [US6] Add template management for admins (add, replace, preview, remove, validation errors shown at the right field) in `apps/web/components/exporter/templates/`, shown on `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/page.tsx` when the flag is on
- [X] T135 [US6] Add the export and template strings to `packages/i18n/src/locales/*/page.json` and `workspace-settings.json`
- [X] T136 [US6] Run every "Phase 5" row in `specs/001-live-coedit/quickstart.md`. Measure SC-011 with a 50-page, 20-image page, and repeat T062 while exports run

**Checkpoint**: Stories 1 to 6 work and can be released.

---

## Phase 9: User Story 7 - Catch up on a constrained mobile connection (Priority: P5)

**Goal**: A client without a live connection gets just the changes since its last position.

**Independent Test**: Record a position, make changes elsewhere, request changes since that position, apply them, and compare the result with a live client.

### Tests for User Story 7

- [X] T137 [P] [US7] Contract test in `apps/api/plane/tests/contract/app/test_coedit_page_changes_app.py`: incremental, empty, multi-part and full responses; `INVALID_POSITION` without page data; `RESTART`; 404 for any `since` without access; a client at the old head after an old-mode write; rate limit; embeds as references; 404 with the flag off
- [X] T138 [P] [US7] Test in `apps/live/tests/integration/coedit-catch-up.test.ts` that a full response plus later incremental changes gives the same document as a live client

### Implementation for User Story 7

- [X] T139 [P] [US7] Create `apps/api/plane/throttles/page_changes.py` (per person, with `Retry-After`)
- [X] T140 [US7] Implement `GET pages/<id>/changes/` in `apps/api/plane/app/views/page/changes.py` and `apps/api/plane/app/urls/page.py`, following contracts/app-api.md. Check access before parsing any parameter. Tie the `cursor` to one `PageCollabState.snapshot_seq`. Ask the live server to initialize a page never opened in co-edit mode, and return 503 if it cannot. Makes T137 and T138 pass (depends on T139)
- [X] T141 [US7] Run every "Phase 6" row in `specs/001-live-coedit/quickstart.md`

**Checkpoint**: All user stories work.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T142 [P] Document `FEATURE_COEDIT`, how to set a safe `LIVE_SERVER_SECRET_KEY`, the oldest release that can be rolled back to, and the audit and metric log lines in `deployments/cli/community/README.md` and `deployments/aio/community/README.md`
- [X] T143 [P] Write one end-to-end leak test in `apps/live/tests/integration/coedit-embed-leak.test.ts` that scans live, late join, catch-up, history and export output for marker text from sources the reader cannot open, at every nesting level (SC-006)
- [X] T144 [P] Extend `apps/api/plane/tests/unit/utils/test_coedit_audit.py` and `apps/live/tests/coedit/metrics.test.ts` to check that each event in FR-063 is recorded and contains no page content, cookies or tokens
- [ ] T145 Check presence, sync status, history and embeds with keyboard only and with a screen reader, and fix what fails in `apps/web/components/pages/` and `apps/web/components/editor/embeds/content/` (FR-065)
  - Done: keyboard use of all four parts in a browser, roles and names in the accessibility tree. **Open**: listening to it with a real screen reader, which needs a person
- [X] T146 Time every kind of lost access listed in FR-010 on an open session, using the access rows in `specs/001-live-coedit/quickstart.md`, and confirm each takes effect within 60 seconds (SC-005)
- [X] T147 Run every command under "Automated checks" in `specs/001-live-coedit/quickstart.md`, `uv run ruff check .` in `apps/api`, and both suites with `FEATURE_COEDIT=0` and no test edits. CI does not run the test suites, so record the results in the pull request

---

## Dependencies & Execution Order

### Phase dependencies

```text
Phase 1 Setup ─> Phase 2 Foundational ─> US1 (P1) ─┬─> US2 (P2) presence
                                                   ├─> US3 (P2) offline
                                                   ├─> US4 (P3) embeds
                                                   ├─> US5 (P3) history
                                                   ├─> US6 (P4) export ── embeds in PDFs need US4
                                                   └─> US7 (P5) catch-up
                                                              all ─> Phase 10 Polish
```

- T001 and the group T002 to T004 can be merged at any time. T003 must be done before US6 even if T004 is dropped in review.
- T027 must be **released** before the flag is first turned on.
- US1 is a real prerequisite for every other story, because they all build on the change log and the live session module.
- After US1, stories can be built in parallel. Release them in the order US2 to US7 (FR-062).

### Links between later stories

| Task | Needs | If the other story is not done yet |
|---|---|---|
| T110 (US5) | US3 for queued edits across a restart | Works with the in-memory queue |
| T113 (US5) | T096 and T097 (US4) | The preview shows the placeholder |
| T128 (US6) | T091 (US4) | The PDF shows the placeholder |
| T143 (Polish) | US4 to US7 | Leave until the end |

### Within each story

- Early checks first, then tests (which must fail), then API, live server, editor, web, strings and validation.
- Tasks without [P] in a group run in the order listed.

### Shared files to watch

These files are changed by several stories, so merge those changes one at a time: `apps/live/src/coedit/{message-gate,commit-queue,session-registry}.ts`, `apps/api/plane/app/views/internal/pages.py`, `apps/api/plane/utils/coedit/commit.py`, `packages/editor/src/coedit/client.ts`, `apps/web/components/pages/editor/page-root.tsx`, and `packages/i18n/src/locales/*/page.json`.

---

## Parallel Opportunities

| Where | Can run together |
|---|---|
| Setup | T001, T002, T005, T006, T007, T008 |
| Foundational | Tests T009 to T012; then the API, live server and editor groups side by side |
| US1 | Tests T029 to T038; then API (T039 to T046), live server (T047 to T055) and editor (T056, T057) against the agreed contracts |
| US2 | T064 and T065; then T066 and T068 |
| US3 | T073 and T075 (T074 follows T073); then T079 alongside T076 |
| US4 | T086 to T089; then T090, T093 and T095 |
| US5 | T103 to T105; then T106 alongside T107 |
| US6 | T116 to T121; then the templates and export groups |
| US7 | T137, T138 and T139 |

### Example: User Story 1

```text
# Tests, all at once
Task: "Commit contract test in apps/api/plane/tests/contract/app/test_coedit_commit_app.py"
Task: "Hostile-client tests in apps/live/tests/coedit/message-gate.test.ts"
Task: "Client tests in packages/editor/src/coedit/__tests__/client.test.ts"

# Then three tracks
Track A (API):          T039 → T040 → T041 → T042 → …
Track B (live server):  T047 → T048 → T049 → T050 → …
Track C (editor):       T056 → T057 → T058
```

---

## Implementation Strategy

### MVP first (User Story 1 only)

1. Finish Phase 1 and Phase 2, and release them with the flag off.
2. Finish Phase 3.
3. **Stop and validate**: T062 and T063 must pass before the flag is turned on for anyone.
4. Turn the flag on for a test installation.

### Incremental delivery

Release US2 to US7 one at a time in order. Each ends with its own validation task and leaves the flag-off behaviour unchanged. The one flag covers all phases, so a story becomes visible to flag-on installations when its release is deployed. Finish a story's validation before releasing it.

---

## Notes

- Commit after each task or small group. Pull requests go to `preview`.
- If a check in research.md "To verify while building" fails, use the fallback written there and update research.md.
- Stop at any checkpoint to validate a story on its own.
