# Quickstart: Validating Live Co-edit

Scenarios that prove the feature works. Commands marked *(new)* are delivered by this feature. Details are in
[contracts/](contracts/) and [data-model.md](data-model.md).

## Setup

```bash
./setup.sh
docker compose -f docker-compose-local.yml up -d
pnpm install
pnpm dev                      # web :3000, live :3100, API in Docker :8000
```

- Set `FEATURE_COEDIT=1` for the API and the same `LIVE_SERVER_SECRET_KEY` for API and live.
- Enable a workspace *(new)*: `python manage.py coedit_stage --workspace <slug> --stage <1-7>`
- Accounts: admin A, member B, workspace guest G (project with "guests can view all features" on), and outsider X.
- For two replicas, start a second live server on another port against the same Redis and point one browser at it.

## Automated checks

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k "page or coedit or embed or export_template"
pnpm turbo run test --filter=live --filter=@plane/editor
pnpm check
pnpm --filter=@plane/i18n sync:check
```

## Scenarios

### 0. Prerequisites (flag off)
1. Edit a page, wait for the save → a version appears (it does not before the fix).
2. Edit in one tab while locking and unlocking from another → no text is lost.
3. Export through `/live/pdf-export/` a page whose image points to `http://127.0.0.1:8000/` → no request reaches the API.

### 1. Live editing (stage 1)
1. A and B type in one paragraph on different replicas → same text on both; "Saved" appears after typing.
2. G has the page open → sees changes, cannot type. Send an update frame from G with a script → nothing changes, nothing is logged in `page_updates`.
3. Change B to guest → read-only within 60 s. Remove B → page closes within 60 s. Sign B out elsewhere → same.
4. Repeat 3 with Redis notifications disabled → still within 60 s.
5. Lock, then unlock → editing stops and resumes without a reload.
6. Kill one live server with `SIGKILL` while typing → everything shown as "Saved" is present after reconnecting.
7. Stop the API → new sessions are refused with a retry message; open ones close within 5 minutes; text typed meanwhile arrives after the API returns.
8. X opens the page ID and a random UUID → identical answers.

### 2. Presence (stage 2)
1. A and B see each other's cursor, name and section.
2. Record G's socket traffic → no `@` address and no `email` key anywhere.
3. Send awareness with a `user` key, or for another client ID → dropped; others see the real identity.
4. Cut B's network → B disappears within 30 s. C joins → sees B's departure; after 5 minutes it is gone from Redis.

### 3. Offline (stage 3)
1. Open a page, go offline, edit, close and reopen the browser → page opens, edits present, state "Offline".
2. Edit from B, reconnect A → both sets present, "Synchronized".
3. Interrupt a resync of about 5 MB several times → no loss or duplication.
4. Set `oldest_queued_at` back 8 days → a `before_late_merge` version exists.
5. While offline: demote A → edits not applied, copy and discard offered. Remove A → local copy deleted.
6. Sign out with unsent edits → warning, then the database is gone. Sign in as B on that browser → nothing of A's is visible.
7. Fill the storage quota → warning; no edit is marked as stored.

### 4. Embeds (stage 4)
1. Embed a private page of A in a shared page; open as B → placeholder. Search B's network traffic, the page row, versions, `page_updates` and IndexedDB for the source title → no match.
2. A edits the source → the embed updates within 5 s. Remove B's access to a shared source → placeholder within 60 s.
3. Compare responses for an inaccessible, a deleted and a random ID → identical apart from the ID.
4. A↔B cycle, 4 levels, 101 embeds → prompt display, links beyond the limits.
5. A page with an old work item embed → still displayed and kept after saving.

### 5. Versions and restore (stage 5)
1. Restore yesterday's version while B types in a changed section → both screens identical; B's text is in the page or in a `recovered_edits` version.
2. Restore the `before_restore` version → original content returns.
3. Reconnect an offline client whose edits predate the restore → restored text intact, author told where the edits are.
4. Restore as G, on a locked page, with another page's version ID, twice at once → 403, 409, 404, and two ordered restores.

### 6. Export (stage 6)
1. Export the reference page with every block type and compare with the screen.
2. As B with an inaccessible embed → placeholder in the PDF.
3. Hostile images: loopback, link-local, a name resolving to a private address, a public URL redirecting to one, SVG, 60 megapixels, 11 MB → no private connection, placeholders, omitted count shown.
4. Save templates with an unknown key, an unknown field, an `http` image → rejected with a path.
5. Start 4 exports → the fourth gets 429. An export forced past 2 minutes → 504, while typing latency elsewhere is unaffected.

### 7. Catch-up (stage 7)
1. Request from an old position with `limit=5` until `has_more` is false → result equals the page.
2. Use a pruned, unknown and future position → `kind: "state"` each time.
3. Remove access → 404, as for a random ID.

### 8. Turning the flag off
With sessions open and one client offline with edits, set stage 0 → pages stay readable and editable, versions remain, the offline edits stay on the device.

## Load and failure tests *(new)*

They start their own live servers from the build, and create their own workspace and accounts. Never use a database with
real data. They need a running API with `FEATURE_COEDIT=1`, a Celery worker, and in the environment the API's own
settings (its database is seeded directly) plus `API_BASE_URL`, `REDIS_URL` and `LIVE_SERVER_SECRET_KEY`.

```bash
pnpm turbo run build --filter=live
pnpm --filter=live exec tsx tests/load/coedit.ts --editors 25 --minutes 1 --replicas 2
pnpm --filter=live exec tsx tests/load/coedit.ts --editors 25 --minutes 1 --replicas 2 --kill-replica
pnpm --filter=live exec tsx tests/load/export.ts --exports 8 --parallel 2
```

- `coedit.ts` reports propagation percentiles (SC-001), divergence and missing edits (SC-002, SC-004), resyncs (SC-003),
  time to open a page of `--words` (SC-007), embed refresh (SC-008) and log entries per second. `--kill-replica` stops
  one server with `SIGKILL` midway. Use `--minutes 10` for a long run; `--opens` and `--resyncs` set the sample sizes.
- `export.ts` times a 50-page document with 20 images (SC-011) and compares typing with and without exports (FR-047).
  It also needs the API's object storage.
- Both exit with 1 when a criterion is not met.
