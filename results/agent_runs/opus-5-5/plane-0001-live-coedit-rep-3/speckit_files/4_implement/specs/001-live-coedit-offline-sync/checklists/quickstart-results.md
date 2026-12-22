# Quickstart Results: Live Co-edit

**Date**: 2026-11-27 | **Run by**: automated `/speckit-implement` session (no reviewer available)

## Status

The manual scenarios in `quickstart.md` need a full stack: browsers, two live nodes behind a load balancer, the API, the web/space apps and Postgres/Redis. That stack was **not** brought up in this session, so **no scenario was run manually**. Instead, each scenario is mapped below to the automated tests that cover its server and client behavior. Those tests were run.

Scenarios marked "Pending manual" still need a person to run them against two live nodes before rollout. That is especially true for the UI wording and for browser behavior such as devtools offline mode and tab close.

## Automated checks run

| Check | Result |
|---|---|
| API: `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests --ignore=plane/tests/smoke` | 1831 passed, 0 failed (feature files re-run after `ruff format`: 149 passed) |
| Live: `pnpm --filter=live test` with `TEST_REDIS_URL` (real Redis 7) | 214 passed, 1 failed. The failure is `hocuspocus-v3.test.ts` › "preserves a v2 body and title…". It also fails on the unmodified base commit `18bdefae3`, so this feature did not cause it. |
| Editor: `pnpm --filter=@plane/editor test` | 64 passed |
| `pnpm turbo run check` (format, lint, types; all packages) | 56/56 tasks successful |
| `pnpm --filter=@plane/i18n check:sync` | 22 locales in sync |
| `X-Plane-Live-Signature` cross-check | The Node `signLivePayload` and Python `compute_live_signature` produce the same HMAC for a shared vector |

## Scenario mapping

| # | Scenario | Automated coverage | Result |
|---|---|---|---|
| 1 | Two editors on two nodes converge | `apps/live/tests/integration/coedit.test.ts` (two providers, real Redis) | Automated pass; pending manual |
| 2 | Read-only forced edit is rejected and reverted | `coedit.test.ts`, `access-guard.test.ts`, editor `use-yjs-setup.test.ts` (edit_rejected resync) | Automated pass; pending manual |
| 3 | Member removal → access changed ≤ 30 s | `access-guard.test.ts` (revalidation timing, Redis events), `coedit.test.ts` (4004), `test_access_event_app.py` | Automated pass; pending manual |
| 4 | Lock → read-only, unlock → editable | `test_page_live_access_app.py` (read_only on lock/archive), `access-guard.test.ts` (read_only flip both ways) | Automated pass; pending manual |
| 5 | Offline edits survive and merge | `offline-replay.test.ts`, `sync-status.test.ts`, `test_page_description_signed_app.py` (contributors) | Automated pass; pending manual (browser tab close) |
| 6 | Downgrade/delete while offline → quarantine | `quarantine.test.ts`, `use-yjs-setup.test.ts`, `offline-replay.test.ts` (read-only reconnect stores nothing) | Automated pass; pending manual |
| 7 | 14-day-old edits merge | No age cutoff exists in the code (by design, FR-012); `offline-replay.test.ts` | Automated pass; pending manual |
| 8 | Presence identity rewrite, no email | `presence.test.ts` | Automated pass; pending manual |
| 9 | Guest on published page: viewer count only | `guest-socket-filter.test.ts`, `presence.test.ts`, `test_public_page_live_access_app.py` | Automated pass; pending manual (space UI) |
| 10 | Version capture, restore while typing | `test_page_version_capture.py`, `test_page_restore_app.py`, `restore.test.ts` (concurrent typist converges) | Automated pass; pending manual |
| 11 | Embeds: identical restricted placeholder, depth/cycle | `test_embeds_resolve_app.py`, editor `resolver.test.ts` | Automated pass; pending manual |
| 12 | Export SSRF guard | `safe-fetch.test.ts` | Automated pass; pending manual |
| 13 | Template admin-only / size / schema | `test_page_export_template_app.py`, `template.test.ts` | Automated pass; pending manual |
| 14 | Export limits, queue, no typing slowdown | `worker-pool.test.ts` | Automated pass; pending manual (load) |
| 15 | Catch-up changes, 404/409/429 | `test_page_changes_app.py`, `database-change-update.test.ts` | Automated pass; pending manual |
| 16 | 3 MiB frame → 1009; flood → throttled → 4006 | `access-guard.test.ts` (size, flood with fake timers); `maxPayload` set in `server.ts` | Automated pass; pending manual |
| 17 | `FEATURE_COEDIT=0` → old behavior | editor `use-yjs-setup.test.ts` (flag gating, no IndexedDB clearing), instance-config contract | Automated pass; pending manual (UI) |

## Known gaps recorded during implementation

- OSS has no endpoint that moves a page between projects, so the `page_deleted`-on-move emitter has nothing to attach to. All other emitters are wired.
- OSS has no page publish view. `deploy_board_changed` is published from `DeployBoard` post-save/post-delete signals, so it fires on every code path that creates or removes a page board.
- Presence leave events cross nodes on a dedicated Redis pub/sub channel `plane:live:presence` instead of `broadcastToDocument`, and nothing is persisted. Viewer counts are per node.
