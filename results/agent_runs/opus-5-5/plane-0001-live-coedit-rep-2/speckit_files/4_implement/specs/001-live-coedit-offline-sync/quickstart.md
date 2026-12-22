# Quickstart / Validation Guide: Live Co-edit

This guide proves each user story end-to-end. Interfaces are defined in [contracts/](./contracts/), and entities in [data-model.md](./data-model.md). The guide gives no implementation code.

## Prerequisites

1. Generate the env once: `./setup.sh` creates `apps/api/.env` and `apps/live/.env`.
   - Set the **same** `LIVE_SERVER_SECRET_KEY` in both files.
   - Set `COEDIT_ENABLED=1` in `apps/api/.env`.
2. Start the API stack (Postgres, Redis, MinIO, API, worker, beat): `docker compose -f docker-compose-local.yml up -d`.
   - Redis must run with `appendonly yes` for the WAL durability guarantee (research §3).
3. Run the migrations: `docker compose -f docker-compose-local.yml exec api uv run python manage.py migrate`.
4. Start the frontends and live: `pnpm dev`. This serves web :3000, admin :3001, space :3002 and live :3100.
5. Create the test data:
   - a workspace `acme` with users **alice** (ADMIN), **bob** (MEMBER), **gina** (GUEST, project has `guest_view_all_features=true`) and **mallory** (not in project P2);
   - project **P1** with pages A, B, C and D; project **P2** with page S;
   - a work item W in P1.
6. Enable the flags. `django.contrib.admin` is not installed, so use either:
   - the management command: `docker compose -f docker-compose-local.yml exec api uv run python manage.py coedit_flags --workspace acme --enable all` (`--disable <key|all>` turns flags off again); or
   - the instance-admin (God-mode) API, signed in as an instance admin: `PUT /api/instances/workspaces/acme/feature-flags/` with a body such as `{"FEATURE_COEDIT": true, "FEATURE_COEDIT_PRESENCE": true}`; `GET` on the same path lists the stored values.

   Verify with `GET /api/workspaces/acme/feature-flags/`, which should return all `true` (effective values also require `COEDIT_ENABLED=1`).

## Path notes

Some paths in plan.md differ from this checkout. The implementation uses:
- web components in `apps/web/components/…` (not `apps/web/core/components/…`);
- editor co-edit logic in `packages/editor/src/coedit/…` and the embed node in `packages/editor/src/extensions/coedit-embed/`;
- web API services in `apps/web/services/page/…` and `apps/web/services/workspace-*.service.ts` (not `packages/services/src/page/`);
- Celery beat entries in `apps/api/plane/celery.py`;
- Django signal receivers in `apps/api/plane/signals/`, registered from `AppApiConfig.ready()` in `apps/api/plane/app/apps.py`.

## Automated suites

| Suite | Command | Covers |
|-------|---------|--------|
| Live unit + integration | `pnpm turbo run test --filter=live` | SessionGuard, MessageGuard, roster, WAL/flusher, snapshotter, restore, safe-fetch, template zod schema, export limits, the 25-client latency test |
| Editor package | `pnpm turbo run test --filter=@plane/editor` | offline meta store, sync-state machine, 30-day rule, purge, coeditEmbed serialization (no content), presence render filter |
| API (Docker) | `docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m "unit or contract" plane/tests -k coedit` | capabilities adapter, revocation signals → Redis publish, internal HMAC auth, change-log idempotency, catch-up pagination/full mode/uniform 404, resolver access matrix, template validation, restore permissions, flag gating, audit events, retention tasks |
| Whole repo checks | `pnpm check` and `cd apps/api && uv run ruff check .` | lint, format, types |
| i18n | `pnpm --filter=@plane/i18n sync:check` | new UI strings present in every locale |

**Expected result**: all suites pass. The latency test reports p95 ≤ 500 ms and p99 ≤ 1 s with 25 clients (SC-001).

## Manual scenarios

### S1: Multi-writer and read-only enforcement (US1, FR-003/004)
1. Open page A as alice in browser 1, as bob in browser 2, and as gina (read-only) in browser 3.
2. Have alice and bob type into the same paragraph at the same time. **Expect**: all three views converge, and no characters are lost.
3. As gina, run the crafted-update script in `apps/live/tests/fixtures/send-crafted-update.ts`, which uses gina's cookie. **Expect**:
   - the change is not seen by alice or bob;
   - the `PageUpdate` table has no row from gina;
   - a `CoeditAuditEvent(change_rejected_readonly)` row exists.
4. In project settings, change bob's role to GUEST. **Expect**: within 60 s (typically under 1 s through the Redis push), bob's editor becomes read-only with an explanation, and `session_downgraded` is audited.
5. Deactivate bob's workspace membership. **Expect**: bob's socket closes with code 4005 within 60 s, and the "access removed" message is shown.
6. **Fallback check**: stop the Django → Redis publish (`docker compose … stop worker`), revoke again, and confirm the change still applies within 60 s through periodic re-validation.

### S2: Offline merge (US2)
1. Open page A as bob in Chrome, then turn on *DevTools → Network → Offline*. Type "OFFLINE-BOB". Close the tab and reopen it while still offline. **Expect**: the text is still there, and the indicator reads "Offline · N pending".
2. Meanwhile, as alice online, type "ONLINE-ALICE".
3. Bring bob back online. **Expect**: both strings appear in both browsers, the indicator reads "Synced", and the new `PageUpdate` rows have `actor=bob`.
4. **Rejected resync**: go offline as bob and edit, then have alice make bob a GUEST, then bring bob back online. **Expect**: a "could not sync, you no longer have edit access" dialog with *Copy content*; the server page has no OFFLINE text.
5. **Deleted page**: same setup, but alice archives the page instead. **Expect**: the reason shown is "page was archived".
6. **30-day rule**: in DevTools, set `firstPendingAt` in `plane-coedit-meta:{bob}` to 31 days ago, then reconnect. **Expect**: a Merge / Discard / Copy prompt, and no automatic merge.
7. **Idempotency**: replay the same WAL batch to the internal updates endpoint twice using `apps/api/plane/tests/contract/app/test_coedit_internal_updates.py`. **Expect**: the row count and the page content are unchanged.
8. **Sign-out**: with pending changes, sign out. **Expect**: a warning listing the pending pages. After confirming, DevTools → Application → IndexedDB shows no `plane-coedit:{bob}:*` databases.

### S3: Presence (US3)
1. Open page A as alice, bob and gina. **Expect**: each sees the other two in the avatar stack, with name, avatar and a colored caret that follows selection within 1 s.
2. Open DevTools → WS frames. **Expect**: the `coedit.roster` payload has no `email` field.
3. In the console, as bob, run `provider.awareness.setLocalStateField("user", {name: "Alice"})`. **Expect**: the socket closes with 4006, and other users never see a spoofed label.
4. Close bob's tab. **Expect**: bob disappears for others within 30 s.

### S4: Version history and restore (US4)
1. Edit page A for at least 3 minutes with a pause of more than 2 minutes. **Expect**: an `idle` version appears in history, listing its contributors.
2. As gina (read-only), open history. **Expect**: preview works, and the Restore button is hidden. A direct `POST …/restore/` returns 403.
3. As alice, restore an older version while bob is typing. **Expect**:
   - all clients show the restored content within 2 s;
   - a "Restored by Alice" toast appears;
   - `pre_restore` and `restore` rows exist;
   - restoring the `pre_restore` row brings the content back (US4-AS5).

### S5: Embeds (US5)
1. In page A, embed page B and work item W. Edit B in another tab. **Expect**: the embed in A updates within 5 s.
2. Make B private to alice, then view A as bob. **Expect**: "You don't have access to this content". In the network tab, the resolver response for that ref is exactly `{"status":"no_access"}`.
3. Create the chain A→B→C→D→E. **Expect**: levels 1–3 render, and level 4 shows a link.
4. Set up the cycle A→B→A. **Expect**: a "Circular embed" placeholder, and the page renders.
5. Delete C. **Expect**: alice (who could read C) sees "Content unavailable", while mallory sees "no access".
6. Embed page S (project P2) and view as bob, who is not in P2. **Expect**: `no_access`. A ref to another workspace's page also gives `no_access`.
7. Inspect the latest `PageVersion.description_html` for A. **Expect**: only `<coedit-embed …></coedit-embed>` elements with no resolved content.

### S6: PDF export and templates (US6)
1. Export page A, which contains headings, lists, a table, images, a workspace image, an external image and embeds. **Expect**: the PDF matches the editor, and embeds follow the exporter's access (repeat as bob to see the placeholder).
2. Add external images pointing to `http://127.0.0.1:8000/`, `http://169.254.169.254/`, a public URL that 302s to `http://10.0.0.1/`, and a 15 MB image. **Expect**: all four render as placeholders, the export succeeds, and the `export_completed` audit shows `images_refused=4`.
3. As alice, upload `specs/001-live-coedit-offline-sync/contracts/export-template.schema.json`-conformant sample templates. Use the valid and invalid fixtures in `apps/api/plane/tests/unit/coedit/fixtures/templates/`. **Expect**: the valid one is accepted; the invalid ones (with `<script>`, `{{user_email}}`, `"css": "…"`, `"url"`) are rejected with path-level reasons.
4. As bob, export with the template. **Expect**: the header and footer show the title, today's date, the authors and the workspace name exactly as plain text. A page titled `<b>x</b>{{workspace_name}}` prints literally.
5. **Limits**: export the fixture page with 250 images. **Expect**: 200 are fetched and the rest are placeholders. Export the timeout fixture. **Expect**: 504 after 60 s, and while it runs, alice's typing latency in another tab stays normal because rendering happens in a worker thread.
6. As mallory, call `POST /live/pdf-export/` for page A. **Expect**: 404.

### S7: Mobile catch-up (US7)
1. Note `current_version` from `GET /api/workspaces/acme/pages/{A}/coedit/changes/?since=0&limit=1`, then make edits as alice.
2. Call `GET …/coedit/changes/?since={noted}`. Apply the updates to a `Y.Doc` loaded at the noted version using the script `apps/live/tests/fixtures/apply-catchup.ts`. **Expect**: the result is byte-equal to the server state at `current_version`.
3. Call with `since=0` after running the compaction task with a 0-day override in the test settings. **Expect**: `mode:"full"`.
4. Call as mallory, unauthenticated, and with a random page UUID. **Expect**: an identical 404 body for all three.
5. Generate 1,200 updates and fetch with `limit=500`. **Expect**: 3 pages linked by `next_cursor`, and `has_more=false` on the last.

### S8: Feature flag off (FR-080)
Disable `FEATURE_COEDIT` for `acme`. **Expect**:
- all new endpoints return 404;
- no `coedit.*` stateless messages are sent;
- versions follow the legacy 20-cap per-user behavior;
- the editor behaves as before.

Existing contract tests `plane/tests/contract/app/test_page_live_access_app.py` still pass.
