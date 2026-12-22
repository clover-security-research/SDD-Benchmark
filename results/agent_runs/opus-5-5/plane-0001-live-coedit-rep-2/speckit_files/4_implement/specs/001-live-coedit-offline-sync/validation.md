# Validation record: Live Co-edit (T139)

Date: 2026-11-26. Recorded for the PR description (quickstart.md scenarios S1–S8).

## Environment

The implementation run had no browser and no `docker-compose-local.yml` stack with seeded users, so the browser-driven
steps of S1–S8 (DevTools offline mode, visual checks, toasts, clicking Restore) were **not** executed by hand. Each
scenario is instead covered by automated tests that drive the same server paths. The manual pass is still to be done by a reviewer
before release.

## SC-001 load test

`apps/live/tests/integration/coedit-load.test.ts`: 25 `HocuspocusProvider` clients across two live nodes sharing Redis
(Valkey 7.2), 4800 deliveries:

| Metric | Result | Target |
|--------|--------|--------|
| p50 | 19.9 ms | – |
| p95 | 33.3 ms | ≤ 500 ms |
| p99 | 37.5 ms | ≤ 1 s |

## Scenario coverage

| Scenario | Automated coverage | Not covered automatically (manual) |
|----------|--------------------|------------------------------------|
| S1 multi-writer, read-only, revocation | `apps/live/tests/integration/coedit-multiwriter.test.ts` (2 nodes, crafted read-only update never reaches peers or the WAL), `coedit-revocation.test.ts` (downgrade, 4005 within 60 s with and without the Redis push), `tests/extensions/session-guard.test.ts`, `message-guard.test.ts`; API `test_revocation_signals.py`, `test_coedit_internal_updates.py` | Banner wording in the browser |
| S2 offline merge | `packages/editor/src/coedit/offline/__tests__/*` (meta store, sync-state incl. 30-day rule, purge, quota), `hooks/__tests__/use-yjs-setup.test.ts`; live `message-guard.test.ts` (`sync_rejected`); API `test_coedit_status_app.py`, idempotent replay in `test_coedit_internal_updates.py` | DevTools offline toggle, indicator, modals, sign-out warning |
| S3 presence | `apps/live/tests/lib/coedit/awareness-schema.test.ts`, `tests/extensions/presence-roster.test.ts` (no email, spoofed `user` → 4006, leave), `packages/editor/src/coedit/presence/__tests__/roster-store.test.ts` | Caret rendering and the avatar stack |
| S4 versions and restore | `apps/live/tests/extensions/version-snapshotter.test.ts`, `tests/lib/coedit/restore.test.ts`, `tests/integration/coedit-restore.test.ts`; API `test_coedit_version_restore_app.py`, `test_coedit_internal_versions.py`, `test_version_tasks.py` | Restore dialog and "Restored by" toast |
| S5 embeds | API `test_embed_resolver.py`, `test_coedit_embeds_resolve_app.py` (byte-identical `no_access`, depth, cycle, deleted, cross-project/workspace, reference-only versions); editor `extensions/coedit-embed/__tests__/coedit-embed.test.ts`; live `tests/extensions/embed-watch.test.ts` | Visual placeholders, 5 s freshness in a browser |
| S6 PDF export and templates | live `tests/lib/net/safe-fetch.test.ts` (loopback, metadata, redirect to 10.0.0.1, size caps), `tests/services/pdf-export/{template,limits,embeds,controller,render-worker}.test.ts`; API `test_template_validation.py`, `test_coedit_export_templates_app.py`, `test_coedit_export_context_app.py` | Visual fidelity of the PDF against the editor (SC-007) |
| S7 catch-up | API `test_coedit_catchup_app.py`, `test_changelog.py`; `apps/live/tests/fixtures/apply-catchup.ts` | – |
| S8 flag off | API `test_coedit_flag_off_app.py`, `test_page_live_access_app.py`; live `tests/integration/coedit-flag-off.test.ts` | Editor behaviour unchanged in the browser |

## Known issue (most likely pre-existing)

`apps/live/tests/integration/hocuspocus-v3.test.ts` › "preserves a v2 body and title…" fails when `TEST_REDIS_URL` is set
(`api.titles` is `undefined`). It still fails with HEAD's `apps/live/src` plus the new editor build, and with the new live code plus
HEAD's editor build. Neither half of this change causes it; the combination of both HEAD versions was not run.
The test is skipped when `TEST_REDIS_URL` is not set.
