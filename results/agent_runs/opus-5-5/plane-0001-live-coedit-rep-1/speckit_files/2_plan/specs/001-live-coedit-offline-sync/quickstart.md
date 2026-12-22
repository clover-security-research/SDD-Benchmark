# Quickstart & Validation Guide: Live Co-edit

This guide shows how to run and validate the feature end to end. Contracts are defined in [contracts/](./contracts/) and entities in [data-model.md](./data-model.md).

## Prerequisites

- Node ≥ 22.22, pnpm, Docker. Run `./setup.sh` once, which generates `apps/api/.env`.
- Use the same secret on both services: set `LIVE_SERVER_SECRET_KEY=<random 32+ chars>` in `apps/api/.env` **and** `apps/live/.env`.
- Enable the flag in `apps/api/.env` (or in Admin → instance configuration): `FEATURE_COEDIT=multiwriter,presence,offline,embeds,versions,export,catchup`. Optionally set `FEATURE_COEDIT_WORKSPACES=<slug>` and `COEDIT_EXPORT_IMAGE_HOSTS=images.example.com`.
- Apply migrations: `docker compose -f docker-compose-local.yml exec api uv run python manage.py migrate`.
- Start everything: `pnpm dev` (web :3000, live :3100, API :8000 through `docker-compose-local.yml`, including Celery worker and beat).
- Test users in one workspace and project: **Alice** (member, page owner), **Bob** (member), **Vic** (project guest, viewer), **Ada** (workspace admin), **Eve** (a different workspace).

## Automated checks

```bash
# Backend contract + unit tests (Docker, isolated stack)
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k "coedit or page_access or export_template or page_updates"
docker compose -f docker-compose-test.yml down -v

# Live server: unit + multi-node integration (needs a local Redis on REDIS_URL)
pnpm turbo run test --filter=live

# Editor package (IndexedDB scoping, pending snapshot, page-embed node)
pnpm turbo run test --filter=@plane/editor

# Repo gates
pnpm check
pnpm --filter=@plane/i18n sync:check
cd apps/api && uv run ruff check . && uv run python manage.py makemigrations --check --dry-run
```

Expected result: everything passes, and `makemigrations --check` reports no changes, because the lockfile is committed with the migration.

## Manual scenarios

| # | Story | Steps | Expected |
|---|---|---|---|
| 1 | US1 converge | Alice and Bob open the same page in two browsers and type in the same paragraph at the same time. | Both views match within 1 s and no characters are lost. "Saved" appears within 5 s (from the `persisted` message). |
| 2 | US1 viewer forge | Vic opens the page and runs `provider.document.getText('x').insert(0,'hack')` from devtools. | Nobody else sees the change. The audit log has `edit_refused`. Repeated attempts close the socket with 4003. |
| 3 | US1 revoke | While Bob is editing, Ada removes Bob from the project. | Within 30 s Bob gets `access_changed` and the socket closes with 4010. Bob's later edits never reach Alice. |
| 4 | US1 lock | Alice locks the page while Bob edits. | Bob is downgraded to read-only within 30 s. After unlock, Bob reconnects and can edit again. |
| 5 | US1 multi-node | Run two live instances on one Redis (`PORT=3100` and `PORT=3101`). Connect Alice to one and Bob to the other. | Same result as #1, and revocation (#3) works across nodes. |
| 6 | US2 offline merge | Bob goes offline (devtools → Offline), edits, and sees the offline badge with an unsynced count. Alice edits online. Bob goes back online. | Both sets of edits appear on both clients. A second replay, triggered by reloading during the sync, adds no duplicate text. |
| 7 | US2 access lost | Bob goes offline and edits. Ada removes Bob from the project. Bob reconnects. | Nothing is applied server-side. Bob sees the "access lost" banner, and Copy/Export of the unsynced changes works. |
| 8 | US2 >30 days | Set Bob's `coedit-meta.lastSyncedSeq` to a seq whose `PageUpdate.created_at` is backdated by more than 30 days, make edits, and reconnect. | `manual_merge_required` is received. A private "(offline copy …)" page owned by Bob is created and linked. The original page is unchanged. |
| 9 | US2 logout | Bob logs out. | `plane:{bobId}:*` IndexedDB databases are gone (devtools → Application). |
| 10 | US3 presence | Alice, Bob and Vic open the page and move their cursors. | Each user sees the others' names, avatars and carets within 1 s. Inspecting the WS frames shows **no email anywhere**. Close Bob's tab and he disappears within 30 s. A late joiner gets an activity trail covering ≤ 10 min. |
| 11 | US3 spoof | From devtools, set awareness `{user:{name:"CEO"}}` or a state for another clientID. | The socket closes with 4003 and other users never see the spoofed name. |
| 12 | US4 restore | Edit for a while, open Version history, preview an older version, and click Restore while Bob is typing. | All clients show the restored content within 2 s. Bob's text typed after the restore is kept. History shows `pre_restore` and `restore` entries with the actor. Vic has no Restore button, and calling the endpoint directly returns 403. |
| 13 | US5 embeds | Page A embeds page B. Edit B. | A updates within 5 s. Make B private to Alice, then view A as Bob: he sees the "Restricted content" placeholder and the resolve response has only `{entity_type, entity_id, status}`. Embed A in B: the cycle renders as a link. Nest four levels: the fourth renders as a link. Use Eve's page id in an embed: it shows as unavailable. |
| 14 | US6 export | Export a page with a table, code, an image, a diagram and an embed. | The PDF arrives in < 30 s. A restricted embed is a placeholder. An image from a non-allow-listed host or `http://169.254.169.254/` is a placeholder. Run 11 exports in one minute and the 11th gets 429. |
| 15 | US6 templates | Ada uploads a template using `{{page_title}}` and the template is accepted. Uploading one with `{{user.email}}` or a `script` block returns 400 `INVALID_TEMPLATE`. Bob trying to POST a template gets 403. | Exports with the template show the header, footer and cover. |
| 16 | US7 catch-up | `curl -b cookie '/api/workspaces/{slug}/pages/{id}/updates/?since=<token>'` | Returns 200 with updates and `current_version`. Applying them to a doc at `<token>` gives the same state as the web. A token from another page gives 400. Eve's cookie gives 404. A compacted seq gives 410. |
| 17 | Flag off | Set `FEATURE_COEDIT=` and restart. | Pages behave as before. New endpoints return 404. There is no presence, no new close codes, and the store debounce is 10 s. |
| 18 | Internal surface | `curl -i https://<host>/api/internal/live/audit/` through the proxy, and the same request directly without the secret. | 404 from the proxy, and 401 direct without the secret. |

## Performance smoke

- `pnpm --filter=live exec vitest run tests/integration/coedit-latency.test.ts`. This simulates 20 writers on one page across 2 nodes and asserts that relay latency p95 is under 1 s, and that authorize p99 is under 10 ms for cached decisions.
- Export isolation: start a 100-page export and type in a page on the same live node at the same time. Keystroke relay must stay under 1 s.
