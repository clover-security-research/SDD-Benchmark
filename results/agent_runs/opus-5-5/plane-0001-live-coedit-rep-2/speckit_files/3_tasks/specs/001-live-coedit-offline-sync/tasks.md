---

description: "Task list for Live Co-edit — Real-time Collaborative Editing & Offline Sync"
---

# Tasks: Live Co-edit — Real-time Collaborative Editing & Offline Sync

**Input**: Design documents from `/specs/001-live-coedit-offline-sync/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (rest-api.md, internal-api.md, live-protocol.md, export-template.schema.json), quickstart.md

**Tests**: Included. The spec does not ask for TDD explicitly, but the repository rules require unit tests for every feature (`AGENTS.md` → "Testing"; plan gate G3), and quickstart.md lists the suites. Test tasks come first in each phase and should fail before their implementation lands.
- API: pytest in Docker, markers `unit` / `contract`.
- `apps/live` and `packages/editor`: vitest.
- `apps/web` has no test runner, so testable client logic goes in `packages/editor`.

**Organization**: Tasks are grouped by user story, in spec priority order (US1 → US7), so each story can be implemented, tested and shipped behind its own sub-flag (plan "Phasing").

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7)
- Every task names exact file paths

## Decisions recorded while generating tasks (no one was available to confirm)

1. **Path corrections**: plan.md uses some paths that don't exist in this checkout. These tasks use the real locations:
   - `apps/web/core/components/…` → `apps/web/components/…`
   - `packages/editor/src/core/coedit/…` → `packages/editor/src/coedit/…`
   - `packages/editor/src/core/extensions/coedit-embed/` → `packages/editor/src/extensions/coedit-embed/`
   - `packages/services/src/page/` → `apps/web/services/page/` (the existing page/version services live there)
   - Celery beat schedule → `apps/api/plane/celery.py` (not `settings/common.py`)
2. **Signals**: `apps/api/plane/signals/` doesn't exist yet. It is created as a package and imported from a new `ready()` in `apps/api/plane/app/apps.py` (`AppApiConfig`).
3. **Flag toggling**: `django.contrib.admin` is not installed, so the quickstart's "Django admin → Workspace feature flags" step isn't available. Flags are toggled instead by:
   - an instance-admin (God-mode) API endpoint under `apps/api/plane/license/api/`;
   - a management command `coedit_flags`.

   There is no admin UI in v1 (research §11: "No end-user UI in v1"). T137 updates quickstart.md to match.
4. **Migrations per story**: each story generates its own migration (`makemigrations db -n coedit_<story>`), so each phase can ship on its own (FR-081). This replaces the plan's "one migration set".
5. **Phase order**: phases follow spec priority (US2 offline before US3 presence). The plan's rollout table lists presence first. The stories are independent, so both orders work.
6. **`jsonschema`**: already in `apps/api/uv.lock` as a transitive dependency. It is promoted to a direct dependency at the locked version (plan gate G7).
7. **Change-log compaction** is part of US1, because it is the retention lifecycle of the US1 change log. US7 relies on the `min_retained_seq` it maintains.

## Path Conventions

- API: `apps/api/plane/…`; API tests: `apps/api/plane/tests/{unit,contract}/…`
- Live: `apps/live/src/…`; live tests: `apps/live/tests/…`
- Editor package: `packages/editor/src/…`; tests in `__tests__/` next to the code
- Web: `apps/web/{components,store,services}/…`
- Shared types: `packages/types/src/coedit/…`; strings: `packages/i18n/src/locales/<lang>/{editor,page}.json`
- Every new `.py/.ts/.tsx` file starts with the `COPYRIGHT.txt` header (AGENTS.md; plan gate G9)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: dependencies, settings, env and empty module skeletons

- [ ] T001 Add `@tiptap/extension-collaboration-caret` to the `catalog:` section of `pnpm-workspace.yaml`, matching the installed `@tiptap/*` 3.31 line. Add it as `"catalog:"` to `packages/editor/package.json` and run `pnpm install` to update `pnpm-lock.yaml`
- [ ] T002 [P] Promote `jsonschema` to a direct dependency of `apps/api/pyproject.toml` at the version already pinned in `apps/api/uv.lock` (`cd apps/api && uv add jsonschema==<locked version>`), and commit both files
- [ ] T003 [P] Add these settings to `apps/api/plane/settings/common.py`, read from env:
  - `LIVE_SERVER_SECRET_KEY` (no default)
  - `COEDIT_ENABLED` (default `0`)
  - `COEDIT_VERSION_RETENTION_DAYS` (default 90, clamped to ≥90)
  - `COEDIT_CHANGELOG_RETENTION_DAYS` (default 30, clamped to ≥30)
  - `LIVE_INTERNAL_BASE_URL` (Django → live internal calls)

  Document all of them in `apps/api/.env.example`. In `apps/api/plane/settings/test.py`, set a test secret and `COEDIT_ENABLED=1`
- [ ] T004 [P] Extend the zod env schema in `apps/live/src/env.ts`, and document the variables in `apps/live/.env.example`:
  - `COEDIT_MAX_UPDATE_BYTES`, `COEDIT_MAX_SYNC_BYTES`, `COEDIT_MAX_AWARENESS_BYTES`
  - `COEDIT_UPDATE_RATE`, `COEDIT_UPDATE_BURST`, `COEDIT_BYTE_RATE`, `COEDIT_AWARENESS_RATE`
  - `COEDIT_REVALIDATE_INTERVAL_MS` (default 45000, max 55000)
  - `PDF_EXPORT_MAX_CONCURRENCY` (default 2), `PDF_EXPORT_MAX_OLD_GEN_MB` (default 512), `PDF_EXPORT_QUEUE_MAX` (default 20)
  - `STORAGE_ORIGIN_ALLOWLIST`

  Defaults and names are in contracts/live-protocol.md §5 and research §9
- [ ] T005 [P] Create empty packages under `apps/api/plane/`, `apps/live/src/`, `packages/editor/src/coedit/` and `packages/types/src/coedit/`, each with the COPYRIGHT header:
  - `apps/api/plane/utils/coedit/__init__.py`
  - `apps/api/plane/signals/__init__.py`
  - `apps/api/plane/app/views/coedit/__init__.py`
  - `apps/api/plane/tests/unit/coedit/__init__.py`
  - `apps/live/src/lib/coedit/`, `apps/live/src/services/coedit/`
  - `packages/editor/src/coedit/index.ts`
  - `packages/types/src/coedit/index.ts`, re-exported from `packages/types/src/index.ts`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: the plan's P0 work, which every story needs: flags, Grants adapter, audit, HMAC internal API, close codes, shared types and the live-access extension

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for Foundational ⚠️

- [ ] T006 [P] Unit tests in `apps/api/plane/tests/unit/coedit/test_feature_flags.py` for `is_enabled()`:
  - the effective value is env `COEDIT_ENABLED` AND `FEATURE_COEDIT` AND the sub-flag;
  - a sub-flag is ignored when the base flag is off;
  - the 30 s Redis cache is invalidated on save;
  - `@coedit_feature_required` returns 404 when the flag is off
- [ ] T007 [P] Unit tests in `apps/api/plane/tests/unit/coedit/test_page_capabilities.py` asserting that `get_page_capabilities()` reproduces the current `PageLiveAccessEndpoint` read/write matrix for: admin, member, guest with and without `guest_view_all_features`, private page owner/non-owner, archived page, non-member, and other workspace
- [ ] T008 [P] Unit tests in `apps/api/plane/tests/unit/coedit/test_live_hmac.py` for `LiveServerHMACAuthentication` (contracts/internal-api.md "Authentication"). It returns 401 for:
  - timestamp skew over 60 s;
  - a bad signature;
  - a missing secret;
  - a tampered body hash.

  It accepts a correct signature, compared with `hmac.compare_digest`
- [ ] T009 [P] Contract tests in `apps/api/plane/tests/contract/app/test_coedit_feature_flags_app.py`:
  - `GET /api/workspaces/{slug}/feature-flags/` returns all seven keys with effective values and is always reachable;
  - the internal `GET /api/internal/coedit/workspaces/{slug}/feature-flags/` requires HMAC;
  - the internal audit batch (contracts/internal-api.md §4) drops unknown `event_type`s and caps metadata at 4 KiB.

  Also extend `apps/api/plane/tests/contract/app/test_page_live_access_app.py` to assert the new `coedit_enabled`, `coedit_features` and `user{id,display_name,avatar_url}` fields, that no `email` key is present, and that existing assertions still pass
- [ ] T010 [P] Vitest tests in `apps/live/tests/lib/coedit/token-bucket.test.ts`, `apps/live/tests/lib/coedit/limits.test.ts` and `apps/live/tests/lib/coedit/hmac.test.ts`:
  - token bucket: refill and burst;
  - limits: env override and clamping;
  - hmac: the signature string matches the Python implementation on a shared fixture vector
- [ ] T011 [P] Vitest tests in `packages/editor/src/coedit/__tests__/stateless.test.ts` for the typed `coedit.*` stateless parser: it accepts every server→client type in contracts/live-protocol.md §3 and ignores unknown or invalid payloads. Extend `packages/editor/src/hooks/__tests__/use-yjs-setup.test.ts` so that 4000–4099 are forced-close codes and `clientCapabilities=coedit-v1` is sent

### Implementation for Foundational

- [ ] T012 [P] Create the `WorkspaceFeatureFlag` model in `apps/api/plane/db/models/feature_flag.py` with fields `data-model.md` `WorkspaceFeatureFlag.workspace`, `WorkspaceFeatureFlag.key` and `WorkspaceFeatureFlag.is_enabled`, plus the per-workspace unique constraint from data-model §1.5. Take the key choices from the enum in T015
- [ ] T013 [P] Create the `CoeditAuditEvent` model in `apps/api/plane/db/models/coedit_audit.py` with these fields and both indexes from data-model §1.6:
  - `data-model.md` `CoeditAuditEvent.workspace`, `CoeditAuditEvent.actor`, `CoeditAuditEvent.event_type`
  - `CoeditAuditEvent.page_id`, `CoeditAuditEvent.entity_type`, `CoeditAuditEvent.entity_id`
  - `CoeditAuditEvent.metadata`, `CoeditAuditEvent.ip_address`, `CoeditAuditEvent.user_agent`, `CoeditAuditEvent.source`
- [ ] T014 Export both models from `apps/api/plane/db/models/__init__.py`. Then run `cd apps/api && uv run python manage.py makemigrations db -n coedit_flags_audit` and commit the migration together with `apps/api/migrations_lockfile.txt` (depends on T012, T013)
- [ ] T015 Implement `apps/api/plane/utils/feature_flags.py` (depends on T012):
  - the `FeatureFlag` enum (seven keys);
  - `is_enabled(workspace_id, flag)` and `get_effective_flags(workspace_id)`, with the effective-value rule and 30 s cache under the Redis key `coedit:ff:{workspace_id}` (data-model §1.5, §2.3);
  - a `post_save`/`post_delete` cache invalidation;
  - `@coedit_feature_required(flag)`, which returns `404 {"error":"Not found"}` when the flag is off
- [ ] T016 Implement `get_page_capabilities(user, page_id, workspace_slug) -> PageCapabilities(read, write, project_id)` in `apps/api/plane/utils/permissions/page_capabilities.py`, with a Grants hook stub that falls back to the current rules (research §13). Refactor `apps/api/plane/app/views/page/live.py` (`PageLiveAccessEndpoint`) to call it. Also add the response fields from contracts/rest-api.md §2: `coedit_enabled`, `coedit_features[]` and `user{id, display_name, avatar_url}` (no email) (depends on T015)
- [ ] T017 [P] Implement `record_audit_event(...)` and `record_audit_events_bulk(...)` in `apps/api/plane/utils/coedit/audit.py` (depends on T013):
  - write `CoeditAuditEvent` rows;
  - validate `data-model.md` `CoeditAuditEvent.event_type` against its choices;
  - truncate `CoeditAuditEvent.metadata` to 4 KiB, never storing page content (contracts/internal-api.md §4);
  - take `ip_address`/`user_agent` from the request when present
- [ ] T018 [P] Implement `LiveServerHMACAuthentication` in `apps/api/plane/authentication/live_hmac.py` per contracts/internal-api.md "Authentication". Exempt it from user throttles
- [ ] T019 Create `apps/api/plane/app/urls/coedit_internal.py` and include it under `/api/internal/coedit/` from `apps/api/plane/urls.py`, only when `settings.LIVE_SERVER_SECRET_KEY` is set. In `apps/api/plane/app/views/coedit/internal.py`, implement the feature-flag lookup (§5) and audit-batch (§4) endpoints from contracts/internal-api.md, using T017 and T018 (depends on T015, T017, T018)
- [ ] T020 [P] Implement `GET /api/workspaces/{slug}/feature-flags/` in `apps/api/plane/app/views/workspace/feature_flag.py` (any active member; returns `get_effective_flags`) and route it in `apps/api/plane/app/urls/workspace.py` (depends on T015)
- [ ] T021 [P] Add the instance-admin flag toggle (decision 3) in `apps/api/plane/license/api/views/coedit_feature_flag.py` and `apps/api/plane/db/management/commands/coedit_flags.py` (depends on T015):
  - `GET/PUT /api/instances/workspaces/{slug}/feature-flags/` in `apps/api/plane/license/api/views/coedit_feature_flag.py`, routed in `apps/api/plane/license/urls.py`, restricted to instance admins;
  - the management command `apps/api/plane/db/management/commands/coedit_flags.py` (`--workspace <slug> --enable/--disable <key|all>`)
- [ ] T022 [P] Define the shared TS types in `packages/types/src/coedit/`:
  - `stateless.ts`: every `coedit.*` message in contracts/live-protocol.md §3;
  - `roster.ts`;
  - `close-codes.ts`: 4005/4006/4007;
  - `flags.ts`;
  - `resolver.ts`: request and result union keyed by `data-model.md` resolution result `status`;
  - `catchup.ts`;
  - `export-template.ts`;
  - `versions.ts`.

  Export them all from `packages/types/src/coedit/index.ts`
- [ ] T023 [P] Extend `apps/live/src/types/admin-commands.ts` with `AdminCommand.REVALIDATE`, the revalidate payload type and the `isRevalidateCommand()` validator (contracts/live-protocol.md §6), plus close codes `4005 ACCESS_REVOKED`, `4006 MESSAGE_REJECTED` and `4007 RATE_LIMITED`. Extend the `HocusPocusServerContext` in `apps/live/src/types/index.ts` with the live-session fields from data-model §2.1:
  - `CoeditSession.userId`, `CoeditSession.displayName`, `CoeditSession.avatarUrl`, `CoeditSession.color`
  - `CoeditSession.access`, `CoeditSession.lastValidatedAt`, `CoeditSession.serverName`
  - `CoeditSession.coeditFeatures`, `CoeditSession.buckets`, `CoeditSession.ownedAwarenessIds`, `CoeditSession.embedWatches`
  - plus `clientCapabilities`
- [ ] T024 [P] Implement `apps/live/src/lib/coedit/limits.ts` (reads T004 env), `apps/live/src/lib/coedit/token-bucket.ts` and `apps/live/src/lib/coedit/hmac.ts` (signing per contracts/internal-api.md) (depends on T004)
- [ ] T025 Implement the HMAC client in `apps/live/src/services/coedit/internal-api.service.ts` for the endpoints in contracts/internal-api.md §1–§5: `appendUpdates`, `createVersion`, `getState`, `postAuditBatch`, `getFeatureFlags`. Add `apps/live/src/services/coedit/audit-batcher.ts`, which batches up to 200 events and flushes every 2 s (depends on T024)
- [ ] T026 Update `apps/live/src/lib/auth.ts` (`onAuthenticate`) (depends on T016, T023):
  - store `user` identity, `coedit_enabled`/`coedit_features` and `project_id` from live-access into the context;
  - compute `CoeditSession.color` as `palette[hash(userId) % n]`;
  - read the `clientCapabilities=coedit-v1` query param;
  - on denial, record a `session_denied` audit event through the batcher
- [ ] T027 [P] Implement the typed `coedit.*` stateless send/parse helpers in `packages/editor/src/coedit/stateless.ts`. In `packages/editor/src/hooks/use-yjs-setup.ts`, widen `isForcedCloseCode` to 4000–4099 and append `clientCapabilities=coedit-v1` to the provider params (depends on T022)
- [ ] T028 [P] Add `apps/web/services/workspace-feature-flag.service.ts` and the MobX store `apps/web/store/workspace/feature-flags.store.ts` (per-workspace effective flags, `isEnabled(slug, key)`), and register the store in `apps/web/store/root.store.ts` (depends on T020, T022)

**Checkpoint**: Flags, the capabilities adapter, audit, internal auth and shared types are ready. User stories can begin.

---

## Phase 3: User Story 1 - Multiple editors work on the same page at the same time (Priority: P1) 🎯 MVP

**Goal**: concurrent multi-writer editing with:
- server-side read-only enforcement;
- re-validation every ≤60 s and on push revocation;
- validated, rate-limited messages;
- a durable, attributed change log (WAL → `PageUpdate`).

**Independent Test**: quickstart S1. Alice and bob type concurrently while gina (read-only) watches; all three converge. Gina's crafted update is rejected and audited. A role downgrade turns bob read-only within 60 s, and deactivation closes his socket with 4005.

### Tests for User Story 1 ⚠️

- [ ] T029 [P] [US1] Vitest `apps/live/tests/extensions/session-guard.test.ts`:
  - periodic re-check fires within 45 s ± 10 s;
  - `read_only` flips `connection.readOnly` both ways and sends `coedit.access_changed`;
  - 404/401 closes with 4005 after sending `access:"none"`;
  - a REVALIDATE push for a matching user/page/project/workspace re-checks immediately and bypasses the 15 s coalescing cache;
  - audit events are emitted
- [ ] T030 [P] [US1] Vitest `apps/live/tests/extensions/message-guard.test.ts`. It covers:
  - size caps: update 512 KiB, SyncStep2 8 MiB, awareness 4 KiB → 4006;
  - an unparseable update → 4006, with the doc untouched;
  - doc updates from a read-only session are dropped and audited `change_rejected_readonly`;
  - token buckets: the `coedit.throttled` warning, and 4007 after 10 s over the limit;
  - an accepted update is `XADD`-ed to `coedit:page:{id}:wal` *before* the hook resolves, with `actor_id` from the context and not the payload
- [ ] T031 [P] [US1] Vitest `apps/live/tests/extensions/change-log.test.ts`:
  - the flusher batches every 1 s or 200 entries;
  - entries are `XTRIM`-ed only after Django acknowledges them;
  - on a 404, entries are dropped and audited;
  - on load, the doc is rebuilt as snapshot → `PageUpdate` after `snapshot_seq` → pending WAL;
  - applying the same updates twice is idempotent;
  - the seq counter is seeded from `PageDocumentState.version`
- [ ] T032 [P] [US1] Vitest integration `apps/live/tests/integration/coedit-multiwriter.test.ts`: two editors plus one read-only viewer across two server instances sharing Redis converge. A read-only crafted update never reaches the others or the WAL. Add the reusable script `apps/live/tests/fixtures/send-crafted-update.ts` (quickstart S1.3)
- [ ] T033 [P] [US1] Vitest integration `apps/live/tests/integration/coedit-revocation.test.ts`. It covers:
  - role downgrade → read-only;
  - membership removal, user deactivation and page delete/archive → close 4005 within 60 s;
  - the same within 60 s with the Redis push disabled (periodic fallback, SC-004)
- [ ] T034 [P] [US1] Vitest integration `apps/live/tests/integration/coedit-load.test.ts`: 25 `HocuspocusProvider` clients; assert edit propagation p95 ≤500 ms and p99 ≤1 s (SC-001)
- [ ] T035 [P] [US1] Pytest unit `apps/api/plane/tests/unit/coedit/test_revocation_signals.py`. Each source in research §1 publishes the right `revalidate` scope, ids and reason on `hocuspocus:admin`:
  - `ProjectMember` and `WorkspaceMember` role change, deactivate and delete;
  - `Page` access change, archive, delete and project move;
  - `ProjectPage` unlink;
  - `User.is_active=False`;
  - sign-out
- [ ] T036 [P] [US1] Pytest contract `apps/api/plane/tests/contract/app/test_coedit_internal_updates.py`:
  - the HMAC is required;
  - duplicate `(page, seq)` batches are ignored, so the same batch posted twice leaves the row count unchanged (FR-022, quickstart S2.7);
  - `PageDocumentState.version = max(...)`, and it never decreases;
  - a page in another workspace → 404;
  - `GET …/state/` returns `version`, `snapshot_seq`, `min_retained_seq` and `updates_after_snapshot`
- [ ] T037 [P] [US1] Pytest unit `apps/api/plane/tests/unit/coedit/test_compaction_task.py`:
  - only rows with `accepted_at` older than the retention period **and** `seq <= snapshot_seq` are deleted;
  - `min_retained_seq` is advanced

### Implementation for User Story 1

- [ ] T038 [P] [US1] Add the `PageDocumentState` model to `apps/api/plane/db/models/page.py` with these fields, the validation rules from data-model §1.1 (enforced in `clean()` and with `CheckConstraint`s) and the write rules:
  - `data-model.md` `PageDocumentState.page`, `PageDocumentState.workspace`, `PageDocumentState.version`
  - `PageDocumentState.snapshot_seq`, `PageDocumentState.min_retained_seq`, `PageDocumentState.last_activity_at`
- [ ] T039 [P] [US1] Add the `PageUpdate` model to `apps/api/plane/db/models/page.py`. It is a plain `models.Model` with a UUID pk (data-model §1.2), with these fields and the unique constraint and indexes from §1.2:
  - `data-model.md` `PageUpdate.page`, `PageUpdate.workspace`, `PageUpdate.seq`, `PageUpdate.actor`
  - `PageUpdate.update`, `PageUpdate.byte_size`, `PageUpdate.accepted_at`, `PageUpdate.origin`
- [ ] T040 [US1] Export both models from `apps/api/plane/db/models/__init__.py`, run `uv run python manage.py makemigrations db -n coedit_change_log`, and commit the migration with `apps/api/migrations_lockfile.txt` (depends on T038, T039)
- [ ] T041 [US1] In `apps/api/plane/app/views/coedit/internal.py`, implement `POST /api/internal/coedit/pages/{page_id}/updates/` and `GET /api/internal/coedit/pages/{page_id}/state/` per contracts/internal-api.md §1 and §3. Route them in `apps/api/plane/app/urls/coedit_internal.py` (depends on T019, T040):
  - insert with `bulk_create(ignore_conflicts=True)`;
  - set `PageUpdate.actor` only from the body's `actor_id`, and only if that user is a workspace member;
  - set `PageUpdate.byte_size` from the decoded length;
  - reject an update larger than `PageUpdate.update`'s 8 MiB cap;
  - update `PageDocumentState.version`/`last_activity_at` under `select_for_update` with `F()`, never decreasing `version`
- [ ] T042 [P] [US1] Implement `publish_revalidate(scope, ids, reason)` in `apps/api/plane/utils/coedit/revocation.py`, which sends the payload from contracts/live-protocol.md §6 to the existing `hocuspocus:admin` Redis channel through `transaction.on_commit`
- [ ] T043 [US1] Create `apps/api/plane/signals/coedit_revocation.py` with `post_save`/`post_delete` receivers for `ProjectMember`, `WorkspaceMember`, `Page` (access, `archived_at`, `deleted_at`, project move), `ProjectPage` and `User` (`is_active`). Call `publish_revalidate` from `SignOutAuthEndpoint` in `apps/api/plane/authentication/views/app/signout.py`, and register the receivers from a new `ready()` in `apps/api/plane/app/apps.py` (depends on T042)
- [ ] T044 [P] [US1] Implement the daily `coedit_compact_change_log` task in `apps/api/plane/bgtasks/coedit_compaction_task.py`. It applies the `PageUpdate` retention rule from data-model §1.2 using `COEDIT_CHANGELOG_RETENTION_DAYS` and advances `data-model.md` `PageDocumentState.min_retained_seq`. Register it in `apps/api/plane/celery.py` `beat_schedule` (depends on T040)
- [ ] T045 [US1] Implement the `SessionGuard` extension in `apps/live/src/extensions/session-guard.ts` per research §1 (depends on T023, T025, T026):
  - a per-connection jittered timer;
  - a call to live-access with the connection cookie;
  - a 15 s `(cookie hash, pageId)` coalescing cache;
  - setting `CoeditSession.access`/`lastValidatedAt` and `connection.readOnly`;
  - `coedit.access_changed` (only to `coedit-v1` clients) before downgrade or close;
  - close 4005;
  - `session_downgraded`/`session_closed_revoked` audits;
  - refreshing roster identity fields on each re-validation
- [ ] T046 [US1] Handle `AdminCommand.REVALIDATE` in `apps/live/src/extensions/redis.ts` (next to the existing `FORCE_CLOSE` handling in `apps/live/src/extensions/force-close-handler.ts`), dispatching matching local connections to `SessionGuard.revalidateNow()` within 1 s. Ignore invalid payloads (depends on T045)
- [ ] T047 [US1] Implement the `MessageGuard` extension (`beforeHandleMessage`) in `apps/live/src/extensions/message-guard.ts` per research §2/§3 and contracts/live-protocol.md §5 (depends on T024, T045):
  - `lib0/decoding` of the message type;
  - size caps;
  - `Y.decodeUpdate` well-formedness;
  - per-session token buckets (`CoeditSession.buckets`);
  - dropping doc updates from `access:"read"` sessions;
  - allocating `seq` with `INCR coedit:page:{id}:seq`;
  - `XADD` to `coedit:page:{id}:wal` with `{seq, actor_id: context.userId, ts, origin:"live", update}` before resolving;
  - closes 4006/4007 with audits
- [ ] T048 [US1] Implement the `ChangeLog` extension in `apps/live/src/extensions/change-log.ts` (WAL → `internalApi.appendUpdates` flusher, trimming after ack, seq seeding from `getState`). Update `apps/live/src/extensions/database.ts` `fetchDocument` to replay `updates_after_snapshot` and then pending WAL entries after loading the snapshot, and to report the stored `snapshot_seq` on store (depends on T025, T047)
- [ ] T049 [US1] Register `SessionGuard`, `MessageGuard` and `ChangeLog` in `apps/live/src/extensions/index.ts`, and set ws `maxPayload` to 8 MiB in `apps/live/src/hocuspocus.ts`. The guards are always on (research §11). Coedit stateless messages are sent only when `coedit_enabled` is true and the client sent `coedit-v1` (depends on T045–T048)
- [ ] T050 [US1] In `packages/editor/src/hooks/use-yjs-setup.ts` and `packages/editor/src/hooks/use-collaborative-editor.ts`, handle the following and expose `onAccessChanged` and `onForcedClose(code, reason)` callbacks (depends on T027):
  - `coedit.access_changed`: toggle editor `editable` and surface the reason;
  - 4005: stop reconnecting and keep local data;
  - 4006: stop and offer reload;
  - 4007: back off ≥30 s, then reconnect
- [ ] T051 [US1] In `apps/web/components/pages/editor/page-root.tsx`, wire `onAccessChanged`/`onForcedClose` to an access banner component `apps/web/components/pages/editor/coedit-access-banner.tsx`, built from propel primitives with `@plane/blocks/toast`. Add the strings (access removed, downgraded to read-only, change could not be applied, reconnecting) to `packages/i18n/src/locales/*/editor.json` using the `translate` skill (depends on T050)

**Checkpoint**: US1 is fully functional. Quickstart S1 passes, and the T029–T037 suites pass.

---

## Phase 4: User Story 2 - Offline editing that merges cleanly on reconnect (Priority: P1)

**Goal**: offline edits are kept per account on the device and merge on reconnect. Resync is authorized against current access. The phase adds a sync indicator, rejected-sync copy-out, the 30-day prompt, a storage-full warning and sign-out purge. Sub-flag `FEATURE_COEDIT_OFFLINE`.

**Independent Test**: quickstart S2. Bob edits offline while alice edits online; after reconnect both edits are present, the indicator shows "Synced", and the `PageUpdate` rows have `actor=bob`. Rejected, archived, 30-day and sign-out variants behave as specified.

### Tests for User Story 2 ⚠️

- [ ] T052 [P] [US2] Vitest `packages/editor/src/coedit/offline/__tests__/meta-store.test.ts`:
  - per-account DB naming (`plane-coedit-meta:{userId}`);
  - CRUD of page records;
  - `pendingCount`/`firstPendingAt` bookkeeping;
  - migration of a legacy `docId` DB into `plane-coedit:{userId}:{pageId}`.

  Use `fake-indexeddb`, adding it as a `catalog:` devDependency if missing
- [ ] T053 [P] [US2] Vitest `packages/editor/src/coedit/offline/__tests__/sync-state.test.ts`: every transition in data-model §3, including that the 30-day threshold is strictly "older than 30 days"
- [ ] T054 [P] [US2] Vitest `packages/editor/src/coedit/offline/__tests__/purge.test.ts` and `packages/editor/src/coedit/offline/__tests__/quota.test.ts`:
  - purge deletes only `userId`'s databases and reports pending pages first;
  - the quota check warns at 90 % and maps `QuotaExceededError` to `storage-full`
- [ ] T055 [P] [US2] Pytest contract `apps/api/plane/tests/contract/app/test_coedit_status_app.py` for `GET …/pages/{id}/coedit-status/` (contracts/rest-api.md §3):
  - `active`/`archived`/`deleted` for a prior reader;
  - an identical 404 for never-existed, other-workspace and never-readable pages;
  - 404 when `FEATURE_COEDIT_OFFLINE` is off
- [ ] T056 [P] [US2] Extend `apps/live/tests/extensions/message-guard.test.ts` so that a read-only `coedit-v1` session whose dropped update is a resync gets `coedit.sync_rejected {reason:"no_edit_access"}` once and an `offline_resync_rejected` audit event

### Implementation for User Story 2

- [ ] T057 [US2] Implement the `coedit-status` endpoint in `apps/api/plane/app/views/page/coedit.py` (new file), using `get_page_capabilities` evaluated over soft-deleted rows and `@coedit_feature_required("FEATURE_COEDIT_OFFLINE")`. Route it in `apps/api/plane/app/urls/page.py`
- [ ] T058 [US2] Emit `coedit.sync_rejected` and the `offline_resync_rejected` audit in `apps/live/src/extensions/message-guard.ts` when a read-only session sends a SyncStep2/update (once per connection), gated on the offline feature (depends on T047)
- [ ] T059 [P] [US2] Implement the meta store in `packages/editor/src/coedit/offline/meta-store.ts`. Its record shape is the data-model §3 Meta store record:
  - `data-model.md` Meta `pageId`, `workspaceSlug`, `projectId`, `pendingCount`, `firstPendingAt`
  - Meta `lastSyncedAt`, `lastServerVersion`, `state`, `rejectReason`

  Include the legacy-DB migration helper
- [ ] T060 [P] [US2] Implement the pure state machine for the data-model §3 sync-state transitions in `packages/editor/src/coedit/offline/sync-state.ts` (`synced | pending | rejected | stale | storage-full`, plus `purged`), with the 30-day threshold as an exported constant
- [ ] T061 [P] [US2] Implement `purgeAccount(userId)` and `listPendingPages(userId)` in `packages/editor/src/coedit/offline/purge.ts`. Implement the `navigator.storage.estimate()` check and the `QuotaExceededError` wrapper in `packages/editor/src/coedit/offline/quota.ts`
- [ ] T062 [US2] Integrate offline handling into `packages/editor/src/hooks/use-yjs-setup.ts` when the offline feature is on, keeping the old naming when it is off (depends on T059–T061):
  - name the IndexedDB DB `plane-coedit:{userId}:{pageId}`, migrating the legacy DB;
  - track pending changes from non-provider-origin `update` events;
  - clear on `unsyncedChanges === 0`;
  - before connecting, if Meta `firstPendingAt` is >30 days old, create the provider with `connect:false` and set state `stale`;
  - on `coedit.sync_rejected` or an `AUTH_PAGE_ACCESS_DENIED` close, mark the page `rejected`, stop the provider and keep the local doc
- [ ] T063 [US2] Add the `useCoeditSyncStatus()` hook in `packages/editor/src/hooks/use-coedit-sync-status.ts`, returning `synced | offline(n) | failed(reason) | stale(date) | storage-full`, plus `mergeStale()`, `discardLocal()` and `exportLocalContent(format: "markdown"|"html")` actions. Export it from `packages/editor/src/index.ts` (depends on T062)
- [ ] T064 [P] [US2] Add `getCoeditStatus(workspaceSlug, pageId)` to `apps/web/services/page/project-page.service.ts`, typed with `packages/types/src/coedit/`
- [ ] T065 [US2] Add `syncStatus`, `offlineRejectReason` and the resolve-reason action (calls `getCoeditStatus` to tell `no_edit_access`, `archived` and `deleted` apart) to `apps/web/store/pages/base-page.ts` (depends on T063, T064)
- [ ] T066 [US2] Create these components and mount them in `apps/web/components/pages/editor/page-root.tsx` (depends on T065):
  - `apps/web/components/pages/editor/coedit-sync-indicator.tsx`: synced / offline · N pending / sync failed (FR-025);
  - `apps/web/components/pages/editor/coedit-offline-rejected-modal.tsx`: reason plus read-only local view plus *Copy content*;
  - `apps/web/components/pages/editor/coedit-stale-changes-modal.tsx`: Merge / Discard / Copy;
  - a storage-full banner
- [ ] T067 [US2] Update `signOut` in `apps/web/store/user/index.ts`. When the offline flag is on, call `listPendingPages(userId)` first; if any are pending, show the confirm modal `apps/web/components/pages/modals/coedit-unsynced-signout-modal.tsx`. After the user confirms, call `purgeAccount(userId)` and then sign out (FR-026) (depends on T061)
- [ ] T068 [US2] Add all US2 strings to `packages/i18n/src/locales/*/editor.json` and `page.json` using the `translate` skill: indicator states, rejected reasons, 30-day prompt, storage full and sign-out warning

**Checkpoint**: US1 and US2 both work. Quickstart S2 passes.

---

## Phase 5: User Story 3 - See who else is on the page (Priority: P2)

**Goal**: carets, selections and an avatar stack for the people on the page. Identity comes from the server roster (no email, can't be spoofed). Presence is kept in memory only. Sub-flag `FEATURE_COEDIT_PRESENCE`.

**Independent Test**: quickstart S3. Three members see each other with name, avatar and a colored caret. The roster frames contain no email. A spoofed awareness `user` field closes the socket with 4006. A departed member disappears within 30 s.

### Tests for User Story 3 ⚠️

- [ ] T069 [P] [US3] Vitest `apps/live/tests/lib/coedit/awareness-schema.test.ts` (contracts/live-protocol.md §4):
  - only the `v`, `cursor`, `selection` and `section` keys are allowed;
  - `section` is limited to 64 chars;
  - over 4 KiB is rejected;
  - `user`/`name`/`email` are rejected;
  - a `null` leave is allowed
- [ ] T070 [P] [US3] Vitest `apps/live/tests/extensions/presence-roster.test.ts`:
  - a clientID is bound to its first connection, and announcements from others are dropped;
  - `coedit.roster` contains `full:true` for late joiners and deltas otherwise, and has no email;
  - `coedit.roster_leave` is sent on disconnect;
  - stale entries are swept after 30 s and after 15 min idle;
  - cross-node deltas merge by `serverName`;
  - nothing is written to Redis keys
- [ ] T071 [P] [US3] Vitest `packages/editor/src/coedit/presence/__tests__/roster-store.test.ts`. The editor renders carets only for clientIds present in the roster; full and delta merge; leave handling

### Implementation for User Story 3

- [ ] T072 [P] [US3] Implement the awareness validator in `apps/live/src/lib/coedit/awareness-schema.ts` for the data-model §2.2 awareness state, `data-model.md` Awareness `v`, `cursor`, `selection` and `section`
- [ ] T073 [US3] Validate awareness messages in `apps/live/src/extensions/message-guard.ts` with T072, applying the awareness token bucket, and drop updates whose clientID is owned by another connection (`CoeditSession.ownedAwarenessIds`) (depends on T047, T072)
- [ ] T074 [US3] Implement the `PresenceRoster` extension in `apps/live/src/extensions/presence-roster.ts` (depends on T073):
  - per-document `Map<clientId, RosterEntry>` with `data-model.md` `RosterEntry.userId`, `RosterEntry.displayName`, `RosterEntry.avatarUrl`, `RosterEntry.color`, `RosterEntry.serverName` and `RosterEntry.lastActiveAt`, taken from `CoeditSession`;
  - `coedit.roster` and `coedit.roster_leave` broadcasts;
  - cross-node deltas through the Redis extension's `broadcastToDocument`;
  - a 15-minute idle sweep;
  - gated on the presence feature and `coedit-v1`.

  Register it in `apps/live/src/extensions/index.ts`
- [ ] T075 [P] [US3] Implement the client roster store in `packages/editor/src/coedit/presence/roster-store.ts`, fed by `coedit.roster` and `coedit.roster_leave`
- [ ] T076 [US3] Implement the `CoeditPresence` extension in `packages/editor/src/coedit/presence/presence-extension.ts`, built on `@tiptap/extension-collaboration-caret` (depends on T001, T075):
  - local awareness holds only `{v:1, cursor, selection, section}`;
  - the `render` function looks up the roster and skips unknown clientIds.

  Register it where the collaborative document editor sets up its extensions (`packages/editor/src/hooks/use-collaborative-editor.ts`) when presence is enabled, and expose the roster via `packages/editor/src/contexts/collaboration-context.tsx`
- [ ] T077 [US3] Create the presence avatar stack `apps/web/components/pages/editor/header/coedit-presence-stack.tsx` (propel avatar primitives; display name and avatar only) and mount it in the page editor header. Add strings to `packages/i18n/src/locales/*/editor.json` with the `translate` skill (depends on T076)

**Checkpoint**: US1–US3 work independently. Quickstart S3 passes.

---

## Phase 6: User Story 4 - Version history and restore (Priority: P2)

**Goal**: periodic (10 min) and idle (2 min) versions that list their contributors, restore applied as a new change with a pre-restore safety version, and ≥90-day retention. Sub-flag `FEATURE_COEDIT_VERSIONS`.

**Independent Test**: quickstart S4. An idle version appears with its contributors. A reader can preview but gets 403 on restore. Alice restores while bob types; everyone converges within 2 s and sees a "Restored by Alice" notice. The `pre_restore` version can itself be restored.

### Tests for User Story 4 ⚠️

- [ ] T078 [P] [US4] Pytest contract `apps/api/plane/tests/contract/app/test_coedit_version_restore_app.py` (mock the live client):
  - a reader → 403;
  - archived or locked → 400 with `ERROR_CODES`;
  - success → 202 with `pre_restore` and `restore` rows, `restored_from`/`restored_by`, and a `version_restored` audit;
  - live failure → 503, the `pre_restore` row is deleted and nothing changes;
  - flag off → 404;
  - the list includes `kind`, `seq`, expanded `contributors` (no email), `restored_from` and `restored_by`
- [ ] T079 [P] [US4] Pytest contract `apps/api/plane/tests/contract/app/test_coedit_internal_versions.py`:
  - the HMAC is required;
  - non-member `contributor_ids` are filtered out;
  - `owned_by` follows data-model §1.3;
  - `description_stripped` is derived;
  - each `kind` is accepted
- [ ] T080 [P] [US4] Pytest unit `apps/api/plane/tests/unit/coedit/test_version_tasks.py`:
  - `track_page_version` is skipped when `FEATURE_COEDIT` is on for the workspace and unchanged when it is off;
  - `coedit_prune_page_versions` deletes only versions older than `COEDIT_VERSION_RETENTION_DAYS` (floor 90) and skips the 20-cap for flagged workspaces
- [ ] T081 [P] [US4] Vitest `apps/live/tests/extensions/version-snapshotter.test.ts`:
  - idle after 2 min without changes;
  - periodic after 10 min of activity;
  - contributors are distinct `actor_id`s since the previous version;
  - the Redlock `coedit:page:{id}:snapshot-lock` keeps a second node from snapshotting
- [ ] T082 [P] [US4] Vitest `apps/live/tests/lib/coedit/restore.test.ts`: the Yjs → ProseMirror → Yjs round-trip preserves unique ids and marks across the editor fixture corpus, and the restore runs as a single transaction. Also add the integration test `apps/live/tests/integration/coedit-restore.test.ts`: a concurrent editor and the restore converge, `coedit.restored` is broadcast, and a WAL entry with `origin:"restore"` is attributed to `restoredBy`

### Implementation for User Story 4

- [ ] T083 [US4] Extend `PageVersion` in `apps/api/plane/db/models/page.py` with `data-model.md` `PageVersion.kind`, `PageVersion.seq`, `PageVersion.contributors`, `PageVersion.restored_from` and `PageVersion.restored_by`, plus the index `(page, -last_saved_at)`. Run `uv run python manage.py makemigrations db -n coedit_page_version` and commit it with `apps/api/migrations_lockfile.txt`
- [ ] T084 [US4] Implement `POST /api/internal/coedit/pages/{page_id}/versions/` in `apps/api/plane/app/views/coedit/internal.py` per contracts/internal-api.md §2 and route it in `apps/api/plane/app/urls/coedit_internal.py` (depends on T019, T083):
  - filter `PageVersion.contributors` to workspace members;
  - set `owned_by` per the data-model §1.3 rules;
  - derive `description_stripped` the same way `PageBinaryUpdateSerializer` does
- [ ] T085 [P] [US4] Skip `track_page_version` in `apps/api/plane/bgtasks/page_version_task.py` when `is_enabled(workspace, FEATURE_COEDIT)`. Add `coedit_prune_page_versions` in `apps/api/plane/bgtasks/coedit_version_prune_task.py` (FR-045) and register it in the `beat_schedule` in `apps/api/plane/celery.py` (depends on T083)
- [ ] T086 [P] [US4] Implement the Django → live client `flush(page_id)` and `restore(page_id, payload)` in `apps/api/plane/utils/coedit/live_client.py`, using the `live-server-secret-key` header and `LIVE_INTERNAL_BASE_URL` with a 5 s timeout
- [ ] T087 [US4] Make two changes in `apps/api/plane/app/views/page/version.py` and route them in `apps/api/plane/app/urls/page.py` (depends on T016, T083, T086):
  - expand the list/detail serializers with the new fields, contributors resolved to `{id, display_name, avatar_url}`;
  - add the `restore` action per contracts/rest-api.md §4, in the research §7 order: require `page.write` via `get_page_capabilities`, flush, create `pre_restore`, call restore, record `restore`, audit; on failure, roll back and return 503
- [ ] T088 [P] [US4] Implement `restoreVersion(doc, versionBinary)` in `apps/live/src/lib/coedit/restore.ts`. It decodes the version into a temporary `Y.Doc`, converts it to ProseMirror JSON with `@tiptap/y-tiptap`, and replaces the `default` fragment in one transaction
- [ ] T089 [US4] Implement `POST /internal/coedit/pages/:pageId/restore` and `POST /internal/coedit/pages/:pageId/flush` (`requireSecretKey`) per contracts/live-protocol.md §7.3–§7.4 in `apps/live/src/controllers/coedit-internal.controller.ts`, and register it in `apps/live/src/controllers/index.ts` (depends on T048, T088):
  - `openDirectConnection`;
  - a WAL append with `origin:"restore"`;
  - the `coedit.restored` broadcast;
  - flush forces a store plus a WAL flush
- [ ] T090 [US4] Implement the `VersionSnapshotter` extension in `apps/live/src/extensions/version-snapshotter.ts` and register it in `apps/live/src/extensions/index.ts`, gated on the versions feature (depends on T025, T048):
  - per-document `lastChangeAt`, `lastVersionAt`, `firstSeqSinceVersion` and contributors;
  - the idle and periodic triggers;
  - the Redlock lock;
  - `internalApi.createVersion` with all formats from `getAllDocumentFormatsFromDocumentEditorBinaryData`
- [ ] T091 [US4] Handle `coedit.restored` in `packages/editor/src/hooks/use-yjs-setup.ts` by exposing an `onRestored` callback (depends on T027)
- [ ] T092 [US4] Add `restoreVersion(workspaceSlug, projectId, pageId, versionId)` to `apps/web/services/page/project-page-version.service.ts` and a `restoreVersion` action to `apps/web/store/pages/base-page.ts` (depends on T087)
- [ ] T093 [US4] Make these UI changes and add their strings to `packages/i18n/src/locales/*/page.json` with the `translate` skill (depends on T091, T092):
  - in `apps/web/components/pages/version/main-content.tsx` and `apps/web/components/pages/version/root.tsx`: show contributors and a kind badge (periodic, idle, restore, pre_restore);
  - add a restore confirm dialog, `apps/web/components/pages/version/restore-confirm-modal.tsx`, shown only when the user can edit;
  - in `apps/web/components/pages/editor/page-root.tsx`: show a "Restored by {name}" toast on `onRestored`

**Checkpoint**: US1–US4 work. Quickstart S4 passes.

---

## Phase 7: User Story 5 - Live embeds of other pages and work items (Priority: P3)

**Goal**: a reference-only `coeditEmbed` node, resolved per viewer by one resolver. Unreadable sources get a uniform `no_access`, depth is capped at 3, cycles are detected, at most 50 embeds resolve per render, and content stays fresh within 5 s. Sub-flag `FEATURE_COEDIT_EMBEDS`.

**Independent Test**: quickstart S5. Embed B and W in A and edit B; A updates within 5 s. A viewer without access to B gets exactly `{"status":"no_access"}`. Depth, cycle, deleted-source and cross-project cases behave as specified. Stored versions contain only `<coedit-embed>` references.

### Tests for User Story 5 ⚠️

- [ ] T094 [P] [US5] Pytest unit `apps/api/plane/tests/unit/coedit/test_embed_resolver.py`:
  - the access matrix for page and work_item across admin, member, guest and non-member;
  - `no_access` is byte-identical for missing, forbidden, other-workspace and invalid attributes;
  - `unavailable` only for prior readers of a soft-deleted source;
  - `depth_limit` when `len(path) >= 3`, with a `url` only if readable;
  - `cycle` for an id already in `path`;
  - more than 50 refs → 400 at the endpoint;
  - section extraction runs until the next heading of the same or higher level;
  - public mode resolves only DeployBoard-published sources
- [ ] T095 [P] [US5] Pytest contract `apps/api/plane/tests/contract/app/test_coedit_embeds_resolve_app.py`:
  - `results[i]` maps to `refs[i]`;
  - non-`ok` results carry no `entity_id` or title;
  - nested `coedit-embed` elements in `html` stay unresolved;
  - flag off → 404;
  - the public anchor endpoint is throttled and published-only.

  Add an assertion that `PageVersion.description_html` and `description_json` for a page with embeds contain only reference elements (FR-044, FR-052)
- [ ] T096 [P] [US5] Vitest `packages/editor/src/extensions/coedit-embed/__tests__/coedit-embed.test.ts`:
  - `renderHTML` and the JSON contain only attributes and no content;
  - attribute validation (entity type enum, UUID, section id pattern) rejects bad input;
  - the per-render embed counter stops resolving after 50 and shows links;
  - `path` is extended for nested embeds
- [ ] T097 [P] [US5] Vitest `apps/live/tests/extensions/embed-watch.test.ts`:
  - `coedit.embed.watch` registers only refs that resolve to `ok` with the viewer's cookie, replacing the previous set, up to 50;
  - `coedit.embed.changed` goes only to watching connections;
  - page change publications are throttled to 1/s;
  - watches are re-verified on session re-validation

### Implementation for User Story 5

- [ ] T098 [US5] Implement `resolve_embeds(user, workspace_slug, root_page_id, path, refs, mode="member"|"public", anchor=None)` in `apps/api/plane/utils/coedit/embed_resolver.py` (depends on T016):
  - validate `data-model.md` `coeditEmbed.entityType`, `coeditEmbed.entityId` and `coeditEmbed.sectionId`, resolving invalid attributes to `no_access`;
  - produce results per the data-model §4 resolution result (`status` values and what each reveals);
  - page access through `get_page_capabilities`, and work-item access through the existing issue rules;
  - scope to the URL workspace;
  - enforce depth 3, cycles and 50 refs;
  - extract sections by block `id`
- [ ] T099 [US5] Implement `POST /api/workspaces/{slug}/coedit/embeds/resolve/` in `apps/api/plane/app/views/coedit/embeds.py` (`@coedit_feature_required("FEATURE_COEDIT_EMBEDS")`) and route it in `apps/api/plane/app/urls/workspace.py` (depends on T098)
- [ ] T100 [P] [US5] Implement the public-mode `POST /api/public/anchor/{anchor}/coedit/embeds/resolve/` in `apps/api/plane/space/views/page_coedit.py` and route it in `apps/api/plane/space/urls/__init__.py` (or a new `apps/api/plane/space/urls/page.py`). It is active only when a page `DeployBoard` exists for the anchor and uses the existing anon throttle (depends on T098)
- [ ] T101 [P] [US5] Add `apps/api/plane/signals/coedit_embeds.py`, which publishes `coedit:changed:work_item:{id}` on `Issue` `post_save` and on issue description/version updates (through `transaction.on_commit`). Register it in `apps/api/plane/app/apps.py`
- [ ] T102 [US5] Implement the `EmbedWatch` extension in `apps/live/src/extensions/embed-watch.ts` and register it in `apps/live/src/extensions/index.ts`, gated on the embeds feature (depends on T047, T045):
  - handle `coedit.embed.watch` by verifying refs through the resolver with the connection cookie and storing `CoeditSession.embedWatches`;
  - subscribe to `coedit:changed:{type}:{id}`;
  - relay `coedit.embed.changed`;
  - publish `coedit:changed:page:{id}`, throttled to 1/s, from accepted updates in `MessageGuard`/`ChangeLog`;
  - re-verify watches when `SessionGuard` re-validates
- [ ] T103 [US5] Implement the `coeditEmbed` node in `packages/editor/src/extensions/coedit-embed/` (depends on T022):
  - `coedit-embed.ts`: a block atom with `data-model.md` `coeditEmbed.entityType`, `coeditEmbed.entityId` and `coeditEmbed.sectionId`, whose `renderHTML`/`parseHTML` emit an empty `<coedit-embed>` element;
  - `node-view.tsx`: read-only rendering with placeholders for `no_access`, `unavailable`, `cycle`, `depth_limit` and `over_limit`;
  - `use-embed-resolver.ts`: a hook taking an injected resolver, tracking `path` and the per-render 50 cap, re-resolving every 60 s and on `coedit.embed.changed`, and sending `coedit.embed.watch`.

  Register the extension and a slash-command entry in `packages/editor/src/extensions/` when embeds are enabled
- [ ] T104 [P] [US5] Add `resolveEmbeds(workspaceSlug, body)` in `apps/web/services/page/coedit-embed.service.ts`
- [ ] T105 [US5] Wire the resolver and embed flag into the editor from `apps/web/components/pages/editor/editor-body.tsx`, and add an "Embed page / work item" picker reusing the existing entity search. Add the placeholder strings ("You don't have access to this content", "Circular embed", "Content unavailable", "Open source") to `packages/i18n/src/locales/*/editor.json` with the `translate` skill (depends on T103, T104)

**Checkpoint**: US1–US5 work. Quickstart S5 passes.

---

## Phase 8: User Story 6 - Export a page to PDF, optionally with a template (Priority: P3)

**Goal**: faithful PDF export with:
- embeds resolved for the exporter;
- SSRF-safe external images;
- hard limits, with rendering isolated in a worker pool;
- declarative workspace templates, managed by admins and validated at upload.

Sub-flag `FEATURE_COEDIT_EXPORT_TEMPLATES` for templates. The export hardening ships ungated.

**Independent Test**: quickstart S6. Export a rich page and it matches the editor. Internal, metadata and oversized images become placeholders, and `export_completed` records `images_refused=4`. Invalid templates are rejected with path-level reasons. Template fields print as plain text. The 250-image and timeout fixtures hit the limits without hurting typing latency. Mallory gets 404.

### Tests for User Story 6 ⚠️

- [ ] T106 [P] [US6] Vitest `apps/live/tests/lib/net/safe-fetch.test.ts`:
  - blocks loopback, RFC1918, link-local, CGNAT, multicast, ULA, IPv4-mapped v6, `0.0.0.0/8`, `169.254.169.254` and docker ranges;
  - a hostname with any blocked A/AAAA record is blocked;
  - connections are pinned to the validated IP;
  - at most 3 redirects, with each hop re-validated (public → 302 → `10.0.0.1` is refused);
  - only ports 80 and 443;
  - aborts at 10 MB or 5 s;
  - rejects a non-`image/*` content type;
  - re-encodes with `sharp`
- [ ] T107 [P] [US6] Vitest `apps/live/tests/services/pdf-export/template.test.ts`:
  - the zod schema accepts and rejects the same fixtures as `contracts/export-template.schema.json`, in a parity test against the API fixture directory;
  - token substitution inserts plain text, so `<b>x</b>{{workspace_name}}` prints literally;
  - `page_number`/`total_pages` are layout-only
- [ ] T108 [P] [US6] Vitest `apps/live/tests/services/pdf-export/limits.test.ts` and `apps/live/tests/services/pdf-export/embeds.test.ts`:
  - limits: 60 s timeout → 504 and the worker terminated; over 100 MB → 413; more than 20 queued → 503; the 200-image cap turns the rest into placeholders, and 422 only with `strictLimits`; the event loop stays responsive while a heavy render runs;
  - embeds: resolved with the exporter's cookie under the same depth, cycle and 50 rules, with placeholders rendered as text, and `audience:"public"` resolves published sources only
- [ ] T109 [P] [US6] Pytest unit `apps/api/plane/tests/unit/coedit/test_template_validation.py`, with fixtures in `apps/api/plane/tests/unit/coedit/fixtures/templates/`:
  - `valid_full.json` and `valid_minimal.json`;
  - invalid fixtures containing `<script>`, `{{user_email}}`, `"css"`, `"url"`, a bad color, an unknown font, text over 500 chars and a definition over 64 KiB.

  Assert that `[{path, reason}]` errors are returned
- [ ] T110 [P] [US6] Pytest contract `apps/api/plane/tests/contract/app/test_coedit_export_templates_app.py`:
  - members can list and retrieve, and only ADMIN can create, update and delete;
  - multipart `.json` up to 64 KiB is accepted;
  - a duplicate name in the workspace → 400;
  - `logo_asset` must be in the same workspace with `EXPORT_TEMPLATE_LOGO`;
  - `template_*` audits are written;
  - flag off → 404
- [ ] T111 [P] [US6] Pytest contract `apps/api/plane/tests/contract/app/test_coedit_export_context_app.py`:
  - `page.read` is required, with an identical 404 for missing and forbidden pages;
  - a template from another workspace → 404;
  - `purpose=preview` requires ADMIN;
  - `export_started` is audited with `job_id`, and `complete` writes `export_completed`/`export_failed` with the metadata from data-model §1.6.

  Also test the public anchor download endpoint: published pages only, 404 otherwise

### Implementation for User Story 6

- [ ] T112 [US6] Create the `ExportTemplate` model in `apps/api/plane/db/models/export_template.py` with these fields and the per-workspace unique-name constraint from data-model §1.4:
  - `data-model.md` `ExportTemplate.workspace`, `ExportTemplate.name`, `ExportTemplate.description`
  - `ExportTemplate.definition`, `ExportTemplate.logo_asset`, `ExportTemplate.schema_version`

  Add `EXPORT_TEMPLATE_LOGO` to `FileAsset.EntityTypeContext` in `apps/api/plane/db/models/asset.py`. Export the model from `apps/api/plane/db/models/__init__.py`, run `uv run python manage.py makemigrations db -n coedit_export_template`, and commit it with `apps/api/migrations_lockfile.txt`
- [ ] T113 [P] [US6] Implement `validate_template_definition(definition) -> list[{path, reason}]` in `apps/api/plane/utils/coedit/template_validation.py`. It uses `jsonschema` Draft 2020-12, loading the schema copied into `apps/api/plane/utils/coedit/schemas/export-template.schema.json` (kept identical to `contracts/export-template.schema.json`), enforces the `data-model.md` `ExportTemplate.definition` rules, and returns readable reasons
- [ ] T114 [US6] Implement `ExportTemplateSerializer` in `apps/api/plane/app/serializers/export_template.py` (uses T113; validates `data-model.md` `ExportTemplate.name`, `ExportTemplate.definition` and `ExportTemplate.logo_asset` as specified). Implement the CRUD viewset in `apps/api/plane/app/views/workspace/export_template.py` per contracts/rest-api.md §7: ADMIN for writes, members for reads, multipart `file` upload, soft delete, `template_created|updated|deleted` audits, and `@coedit_feature_required("FEATURE_COEDIT_EXPORT_TEMPLATES")`. Route it in `apps/api/plane/app/urls/workspace.py` (depends on T112, T113)
- [ ] T115 [US6] Implement `GET …/pages/{page_id}/export-context/` and `POST …/export-context/{job_id}/complete/` in `apps/api/plane/app/views/page/coedit.py` per contracts/rest-api.md §6 and route them in `apps/api/plane/app/urls/page.py` (depends on T016, T017, T112):
  - authorize with `get_page_capabilities`;
  - check the template workspace;
  - require ADMIN for preview;
  - return a presigned logo URL;
  - audit `export_started`, and `export_completed`/`export_failed` with job metadata
- [ ] T116 [P] [US6] Implement the zod mirror of `contracts/export-template.schema.json` in `apps/live/src/schema/export-template.ts`, and extend `PdfExportRequestBody` in `apps/live/src/schema/pdf-export.ts` with `templateId?`, `audience?` and `anchor?` (contracts/live-protocol.md §7.1)
- [ ] T117 [P] [US6] Implement `safeFetchImage(url, {maxBytes, timeoutMs})` in `apps/live/src/lib/net/safe-fetch.ts` per research §9. It ports `apps/api/plane/utils/url_security.py` using `net.BlockList`, `dns.lookup({all:true})`, a pinned `lookup` and manual redirects, and re-encodes with `sharp`. Add a separate allow-listed storage-origin fetch for workspace assets that uses `STORAGE_ORIGIN_ALLOWLIST`
- [ ] T118 [US6] Implement the worker pool in `apps/live/src/services/pdf-export/worker/pool.ts` and `apps/live/src/services/pdf-export/worker/render.worker.ts` (depends on T004):
  - `worker_threads` with `PDF_EXPORT_MAX_CONCURRENCY` and `resourceLimits.maxOldGenerationSizeMb`;
  - a queue capped at `PDF_EXPORT_QUEUE_MAX` → `PdfExportBusyError`;
  - a 60 s `Effect.timeout` that terminates the worker;
  - an output cap of 100 MB → `PdfLimitExceededError`;
  - react-pdf layout runs only inside the worker
- [ ] T119 [P] [US6] Implement export embed resolution in `apps/live/src/services/pdf-export/embeds.ts`. It walks `coeditEmbed` nodes and calls the member resolver with the exporter's cookie, or the public anchor resolver for `audience:"public"`, applying the same depth, cycle and 50 rules. Placeholders render as text nodes (depends on T099, T100)
- [ ] T120 [P] [US6] Implement template rendering in `apps/live/src/services/pdf-export/template.ts` and `apps/live/src/lib/pdf/template-renderer.tsx` (depends on T116):
  - in `apps/live/src/services/pdf-export/template.ts`: re-validate with zod, substitute tokens as plain strings, and load the logo;
  - in `apps/live/src/lib/pdf/template-renderer.tsx`: header, footer and cover bands, page size/orientation/margins, and section styles.

  Field values are rendered only as react-pdf `<Text>` children
- [ ] T121 [US6] Integrate everything into `apps/live/src/services/pdf-export/pdf-export.service.ts` (depends on T115, T117–T120):
  - call export-context first (404 passthrough);
  - fetch external images through `safeFetchImage` under a 200-image cap, with placeholders for refused images and counters for fetched and refused;
  - resolve embeds;
  - apply the template;
  - render in the worker pool;
  - report `complete` with `limit_hit`.

  Update `apps/live/src/lib/pdf/node-renderers.tsx` with `coeditEmbed`/placeholder renderers and image sizing to fit the page
- [ ] T122 [US6] Extend `apps/live/src/controllers/pdf-export.controller.ts` (depends on T121):
  - accept `templateId`, `audience` and `anchor`, where `audience:"public"` requires `live-server-secret-key`;
  - map new errors to 404, 413, 422, 503 and 504 per contracts/live-protocol.md §7.1;
  - add `POST /pdf-export/template-preview`, which renders a built-in sample doc in `apps/live/src/services/pdf-export/sample-document.ts`
- [ ] T123 [US6] Implement the public portal download `GET /api/public/anchor/{anchor}/pages/download/` in `apps/api/plane/space/views/page_coedit.py`. It proxies to live with `audience:"public"` and the secret header, only when a page `DeployBoard` exists, and is routed next to T100 (depends on T100, T122)
- [ ] T124 [P] [US6] Add `apps/web/services/workspace-export-template.service.ts` (list, get, create, update, delete, preview) and the MobX store `apps/web/store/workspace/export-template.store.ts`, registered in `apps/web/store/root.store.ts`
- [ ] T125 [US6] Add a template picker to `apps/web/components/pages/modals/export-page-modal.tsx`, shown when the templates flag is on, that sends `templateId`. Surface the 413, 422, 503 and 504 messages through `@plane/blocks/toast` (depends on T122, T124)
- [ ] T126 [US6] Build the admin template manager in `apps/web/components/settings/workspace/export-templates/` (`root.tsx`, `template-list.tsx`, `template-form-modal.tsx` with JSON upload and path-level error display, `logo-upload.tsx`, `preview-button.tsx`). Add the route `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/export-templates/page.tsx` and a sidebar entry in `apps/web/components/settings/workspace/sidebar/`, visible to ADMIN when the flag is on (depends on T124)
- [ ] T127 [US6] Add the US6 strings to `packages/i18n/src/locales/*/workspace-settings.json` and `page.json` with the `translate` skill: template manager, picker, export errors and the image placeholder

**Checkpoint**: US1–US6 work. Quickstart S6 passes.

---

## Phase 9: User Story 7 - Catch-up for constrained mobile clients (Priority: P3)

**Goal**: a read-only, paginated `changes?since=` endpoint over the change log, which falls back to a full snapshot. Sub-flag `FEATURE_COEDIT_CATCHUP`.

**Independent Test**: quickstart S7. Applying the incremental updates from a noted version reproduces the server state byte for byte. A compacted `since` returns `mode:"full"`. Mallory, an unauthenticated caller and a random UUID get identical 404 bodies. 1,200 updates at `limit=500` arrive as 3 linked pages.

### Tests for User Story 7 ⚠️

- [ ] T128 [P] [US7] Pytest contract `apps/api/plane/tests/contract/app/test_coedit_catchup_app.py`:
  - incremental mode is ordered by seq with signed `next_cursor` and `has_more`;
  - `current_version` is captured on the first page and echoed;
  - each page is bounded by `limit ≤ 500` and 2 MiB;
  - `since < min_retained_seq` or `since > current_version` → `mode:"full"`;
  - a negative or non-integer `since` → 400;
  - a tampered cursor → 400;
  - identical 404 bodies for missing and forbidden pages, and 401 when unauthenticated;
  - `catchup_denied` is audited;
  - flag off → 404
- [ ] T129 [P] [US7] Pytest unit `apps/api/plane/tests/unit/coedit/test_changelog.py`: cursor sign/verify, byte-bounded paging, and the Redis WAL top-up appending unflushed entries with `seq > last PageUpdate seq`. Add the vitest fixture script `apps/live/tests/fixtures/apply-catchup.ts`, which applies a catch-up response to a `Y.Doc` and compares it with the server state (quickstart S7.2)

### Implementation for User Story 7

- [ ] T130 [US7] Implement `get_changes(page, since, cursor, limit)` in `apps/api/plane/utils/coedit/changelog.py`:
  - read `data-model.md` `PageUpdate.seq`, `PageUpdate.update` and `PageUpdate.byte_size`, and `PageDocumentState.version` and `PageDocumentState.min_retained_seq`;
  - choose the incremental or full mode, where full is the snapshot from `Page.description_binary` at `snapshot_seq` plus later updates;
  - page by row and byte limits;
  - sign the cursor with `django.core.signing`;
  - top up from the `coedit:page:{id}:wal` stream
- [ ] T131 [US7] Implement `GET /api/workspaces/{slug}/pages/{page_id}/coedit/changes/` in `apps/api/plane/app/views/page/coedit.py` per contracts/rest-api.md §8 and route it in `apps/api/plane/app/urls/page.py` (depends on T130, T016):
  - `@coedit_feature_required("FEATURE_COEDIT_CATCHUP")`;
  - authorize with `get_page_capabilities`, returning a uniform 404 and the `catchup_denied` audit;
  - read-only (FR-074);
  - token auth works for mobile
- [ ] T132 [US7] Document the catch-up and live-protocol contracts for the mobile team by linking them from the `packages/types/src/coedit/catchup.ts` doc comments. Confirm that the `CatchupResponse` type matches contracts/rest-api.md §8 (depends on T022)

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: flag-off regression, docs, repo-wide checks and final validation

- [ ] T133 [P] Pytest contract `apps/api/plane/tests/contract/app/test_coedit_flag_off_app.py` (quickstart S8, FR-080):
  - with `FEATURE_COEDIT` off, every new public endpoint returns 404;
  - versions follow the legacy 20-cap per-user behavior;
  - `test_page_live_access_app.py` still passes.

  Add a live vitest case in `apps/live/tests/integration/coedit-flag-off.test.ts`: no `coedit.*` stateless messages are sent, and the old IndexedDB naming is used
- [ ] T134 [P] Pytest unit `apps/api/plane/tests/unit/coedit/test_audit_coverage.py`: every FR-007 event type is written by its producer (session denied, downgraded or closed, rejected change, restore, export, template CRUD, catch-up denied), and no event's `metadata` contains page content
- [ ] T135 [P] Add the deployment notes to `apps/live/.env.example` comments and `deployments/` (or the nearest existing self-hosting doc):
  - Redis `appendonly yes` is required for the WAL guarantee, and the window is ≤1 s without it;
  - `LIVE_SERVER_SECRET_KEY` must be shared by api and live;
  - `COEDIT_ENABLED`;
  - the export worker limits
- [ ] T136 Verify that every new `.py/.ts/.tsx` file has the `COPYRIGHT.txt` header (see `COPYRIGHT_CHECK.md`), and run `pnpm fix` and `cd apps/api && uv run ruff check .`
- [ ] T137 Update `specs/001-live-coedit-offline-sync/quickstart.md` step 6 to enable flags through `uv run python manage.py coedit_flags --workspace acme --enable all` or the instance-admin endpoint (decision 3), and add the real path corrections from the decisions above
- [ ] T138 Run `pnpm check`, `pnpm --filter=@plane/i18n sync:check`, `pnpm turbo run test --filter=live`, `pnpm turbo run test --filter=@plane/editor`, and `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m "unit or contract" plane/tests -k coedit`. Fix any failures
- [ ] T139 Run the manual scenarios S1–S8 in `specs/001-live-coedit-offline-sync/quickstart.md` against `pnpm dev` plus `docker-compose-local.yml`, and record the results and the SC-001 load-test p95/p99 in the PR description
- [ ] T140 Security pass using the `security-review` skill. Focus on:
  - the uniform 404 and `no_access` responses;
  - the HMAC boundary;
  - SSRF in safe-fetch;
  - template sandboxing;
  - presence leaks no email;
  - offline purge on sign-out

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: has no dependencies.
- **Foundational (Phase 2)**: depends on Setup and blocks every story.
- **US1 (Phase 3)**: depends on Foundational. This is the MVP.
- **US2–US7 (Phases 4–9)**: each depends on Foundational. Several also reuse US1 live infrastructure (`MessageGuard`, `ChangeLog`, `SessionGuard`); see the table below.
- **Polish (Phase 10)**: after the stories you plan to ship.

### User Story Dependencies

| Story | Depends on | Why |
|-------|-----------|-----|
| US1 (P1) | Foundational | – |
| US2 (P1) | US1 (T047 `MessageGuard`) | `sync_rejected` is emitted by `MessageGuard`; offline storage is otherwise independent |
| US3 (P2) | US1 (T047) | awareness validation lives in `MessageGuard` |
| US4 (P2) | US1 (T040 change log, T048 `ChangeLog`) | contributors come from attributed WAL entries; restore appends to the WAL |
| US5 (P3) | US1 (T045, T047) for live freshness only | the resolver and node work without US1; only `EmbedWatch` needs the guards |
| US6 (P3) | US5 resolver (T099/T100) for embeds in export | safe-fetch, limits, worker pool and templates are independent of US5 |
| US7 (P3) | US1 (T040, T044, T048) | reads the `PageUpdate` log and `min_retained_seq` |

### Within Each User Story

- Tests are written first and fail before implementation.
- Models and migrations come before services and utilities, which come before endpoints and extensions, which come before client hooks, which come before web UI and i18n.
- Each migration task runs `makemigrations` only after its model tasks; never hand-edit `migrations_lockfile.txt`.
- Shared files are edited sequentially, so their tasks are not marked [P]:
  - `apps/api/plane/db/models/page.py`: T038, T039, T083
  - `apps/live/src/extensions/message-guard.ts`: T047, T058, T073
  - `apps/live/src/extensions/index.ts`
  - `packages/editor/src/hooks/use-yjs-setup.ts`: T027, T050, T062, T091
  - `apps/web/components/pages/editor/page-root.tsx`: T051, T066, T093
  - `apps/api/plane/app/views/page/coedit.py`: T057, T115, T131
  - `apps/api/plane/app/views/coedit/internal.py`: T019, T041, T084

### Parallel Opportunities

- Setup: T002–T005 together, after or alongside T001.
- Foundational tests T006–T011 all together. Then models T012 and T013 together, and T017, T018, T020–T024 and T027 in parallel once their single dependency is done.
- US1: all tests T029–T037 together, and T038, T039, T042 and T044 in parallel. The live work (T045–T049) and the API work (T040–T044) can proceed on separate tracks.
- US2: T052–T056 together; T059, T060, T061 and T064 together.
- US3: T069–T071 together; T072 and T075 together.
- US4: T078–T082 together; T085, T086 and T088 together.
- US5: T094–T097 together; T100, T101 and T104 together.
- US6: T106–T111 together; T113, T116, T117, T119, T120 and T124 together.
- With separate developers after US1: US2 (editor/web), US3 (live/editor), US4 (api/live), US6 export hardening (live) and US7 (api) can proceed in parallel.

---

## Parallel Example: User Story 1

```bash
# Tests first (all different files):
Task: "Vitest session-guard in apps/live/tests/extensions/session-guard.test.ts"
Task: "Vitest message-guard in apps/live/tests/extensions/message-guard.test.ts"
Task: "Vitest change-log in apps/live/tests/extensions/change-log.test.ts"
Task: "Pytest revocation signals in apps/api/plane/tests/unit/coedit/test_revocation_signals.py"
Task: "Pytest internal updates in apps/api/plane/tests/contract/app/test_coedit_internal_updates.py"

# API track and live track in parallel:
Task: "PageDocumentState + PageUpdate models in apps/api/plane/db/models/page.py"   # then T040 migration, T041 endpoints
Task: "publish_revalidate in apps/api/plane/utils/coedit/revocation.py"            # then T043 signals
Task: "SessionGuard in apps/live/src/extensions/session-guard.ts"                  # then T046, T047, T048
```

## Parallel Example: User Story 6

```bash
Task: "safe-fetch tests in apps/live/tests/lib/net/safe-fetch.test.ts"
Task: "template validation tests in apps/api/plane/tests/unit/coedit/test_template_validation.py"
Task: "safeFetchImage in apps/live/src/lib/net/safe-fetch.ts"
Task: "zod template schema in apps/live/src/schema/export-template.ts"
Task: "validate_template_definition in apps/api/plane/utils/coedit/template_validation.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup → Phase 2 Foundational.
2. Phase 3 (US1): server-enforced multi-writer editing with revocation, validation, rate limits and a durable, attributed change log.
3. **STOP and VALIDATE**: quickstart S1 plus the T029–T037 suites, including the SC-001 load test and the SC-004 revocation test.
4. Ship to `preview` behind `FEATURE_COEDIT`. The guards also harden today's editing for every workspace.

### Incremental Delivery

Each step ships behind its own sub-flag (FR-081):
1. US1, the MVP
2. US2 offline (`_OFFLINE`)
3. US3 presence (`_PRESENCE`)
4. US4 versions (`_VERSIONS`)
5. US5 embeds (`_EMBEDS`)
6. US6 export (hardening ungated, templates behind `_EXPORT_TEMPLATES`)
7. US7 catch-up (`_CATCHUP`)

Each step is validated by its quickstart scenario before the next starts.

### Parallel Team Strategy

1. The whole team completes Setup and Foundational, then US1. The rest depend on its `MessageGuard` and `ChangeLog`.
2. Then work splits:
   - Dev A: US2 (editor/web)
   - Dev B: US3, then US5 (live/editor)
   - Dev C: US4, then US7 (api/live)
   - Dev D: US6 (live export + web settings)

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- Field constraints are canonical in data-model.md. Tasks cite `Entity.field` there instead of restating the constraints.
- Every new endpoint goes through `get_page_capabilities` and `@coedit_feature_required`. Every denial for a missing or forbidden page returns the same response.
- Commit after each task or logical group; open the PR against `preview`.
