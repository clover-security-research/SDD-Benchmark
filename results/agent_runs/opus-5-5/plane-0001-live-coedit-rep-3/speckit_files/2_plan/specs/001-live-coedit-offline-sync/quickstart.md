# Quickstart: Validating Live Co-edit

**Feature**: `001-live-coedit-offline-sync`. This guide shows how to check, end to end, that the feature meets the spec. It covers scenarios only. Implementation details are in `tasks.md`. Interfaces are in [contracts/](./contracts/) and entities in [data-model.md](./data-model.md).

## Prerequisites

- Node and pnpm versions as pinned in the repo root `package.json`. Docker with Compose.
- `./setup.sh` has been run once, which creates `apps/api/.env` and the app `.env` files.
- Add these to `apps/api/.env` **and** `apps/live/.env`:

  ```env
  FEATURE_COEDIT=1
  COEDIT_PHASES=presence,offline,embeds,versions,export,catchup
  LIVE_SERVER_SECRET_KEY=<same value in both apps>
  ```

- Optional overrides (defaults shown) in `apps/live/.env`: `LIVE_MAX_MESSAGE_BYTES=2097152`, `LIVE_MAX_DOCUMENT_BYTES=10485760`, `LIVE_MAX_MSGS_PER_SEC=100`, `LIVE_EXPORT_WORKERS=2`, `LIVE_ASSET_ORIGINS=<storage origin>`.
- Seed data: one workspace W with project P. Users:
  - **admin**: workspace ADMIN.
  - **ed1** and **ed2**: project MEMBERs.
  - **viewer**: project GUEST, with `guest_view_all_features=true`.
  - **outsider**: member of workspace W2 only.
- Pages in P:
  - **A**: public, owned by ed1.
  - **B**: private, owned by ed2.
  - work item **W**, in a project the viewer cannot see.

## Run

```bash
docker compose -f docker-compose-local.yml up -d          # API on :8000, Postgres, Redis, MinIO
pnpm dev                                                  # web :3000, space :3002, live :3100
# a second live node for multi-node checks:
PORT=3101 pnpm --filter=live start
```

## Automated checks

```bash
# API contract + unit tests (Docker test stack)
docker compose -f docker-compose-test.yml run --rm --build api-tests \
  pytest plane/tests/contract/app -k "live_access or page_restore or page_changes or embeds_resolve or export_template or live_signature or access_event"
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit -k "page_version_capture or page_retention"

# Live server (unit + 2-client integration against a real Hocuspocus + Redis)
pnpm --filter=live test

# Editor package (sync status, embed depth/cycle)
pnpm --filter=@plane/editor test

# Repo gates
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Expected result: everything passes, and `pnpm check` reports no new lint or type errors.

## Manual scenarios

| # | Story / FR | Steps | Expected |
|---|---|---|---|
| 1 | US1, FR-001/002 | ed1 and ed2 open A (one on live :3100, one on :3101). Both type in the same sentence. | Each sees the other's text in under 1 s. The final content is identical and no characters are lost. |
| 2 | US1 §3, FR-004 | The viewer opens A. In devtools, force `editor.setEditable(true)` and type. | The text is reverted locally, ed1 never sees it, and the live log shows `coedit.change_rejected`. |
| 3 | US1 §4, FR-005, SC-004 | While ed2 is on A, admin removes ed2 from P. | Within 30 s (normally under 1 s), ed2 sees "access changed", the editor closes, and close code 4004 is logged. Repeat with a role change to GUEST: ed2 becomes read-only and is not disconnected. Repeat with Redis pub/sub blocked (`CLIENT PAUSE`): it still happens within 30 s. |
| 4 | US1 §5, FR-007 | ed1 locks A while ed2 is typing. | ed2 becomes read-only within 30 s. After unlock, ed2 can edit again without a reload. |
| 5 | US2, FR-009–013 | ed1 goes offline (devtools), edits, closes the tab, reopens it, and edits more. Meanwhile ed2 edits online. ed1 goes back online. | The indicator shows "offline — changes saved on this device", then "all changes synced". Both sets of edits are present, and the version contributors include ed1. |
| 6 | US2 §4/§5, FR-013 | ed1 goes offline and edits. Admin downgrades ed1 to GUEST (or deletes A). ed1 reconnects. | Nothing from ed1 is applied. A banner offers Copy/Download, and the downloaded HTML contains the offline text. |
| 7 | US2 §3, FR-012 | Set the client clock and IndexedDB timestamps 14 days back, then reconnect with edit access. | The edits merge. |
| 8 | US3, FR-015–017 | ed1, ed2 and the viewer open A. ed2 patches awareness `user.name="admin"`, `user.email="x@y"`. | Others see ed2's real name and no email anywhere in the WS frames. A late joiner sees all present users plus anyone who left in the last 10 min. |
| 9 | US3 §5, FR-018 | Publish A. Open the space app page `/{workspace}/pages/{anchor}` anonymously. | The guest sees a viewer count only, and there are no Awareness frames in the WS inspector. Members see "Guest" entries. |
| 10 | US4, FR-021–026 | Edit A for 3 minutes, then stay idle for 2 minutes. Open history and restore the previous version while ed2 types. | A version appears after the idle period, with no duplicates across 2 nodes. Content equals the chosen version for both users, a `pre_restore` version exists, and A's activity shows "restored" with the actor and source. A viewer's restore attempt is refused. |
| 11 | US5, FR-029–033 | In A, embed B and W. Open as ed2 (can read B), then as ed1 (cannot read private B), then as the viewer. | ed2 sees B update within 5 s of edits. ed1 and the viewer see the identical "unavailable or no access" placeholder, and B's title is absent from every network response. A → B → A renders as a link. Depth > 3 renders as a link. |
| 12 | US6, FR-034–037, SC-006 | Export A containing an uploaded image, `https://example.com/x.png`, `https://169.254.169.254/latest`, an `http://` image, a DNS name resolving to 10.0.0.5, and a redirect to 127.0.0.1. | The PDF includes the uploaded and example images. The others appear as captioned links, there are `export.fetch_blocked` logs, and no connection attempt to private IPs is made (check with `tcpdump`/egress logs). |
| 13 | US6 §5/§6, FR-036 | As admin, upload a template using all 5 placeholders. As ed1, upload one: 403. Upload a 2 MiB template: 413. Upload one with `{{secret}}`: 400. | Exports apply the header/footer with filled fields. Invalid templates are rejected, and a template made invalid later falls back to the default layout with the `X-Export-Template-Fallback` header. |
| 14 | FR-037 | Export a 250-page document, and one with 120 images. Run 10 concurrent exports while ed1/ed2 type. | `422 EXPORT_LIMIT_EXCEEDED` for both. Typing latency stays under 1 s, and the extra exports get 503 with `Retry-After`. |
| 15 | US7, FR-039–043 | Read `X-Page-Seq` from GET A, edit, then call `…/changes/?since=<seq>`. Apply the updates to a Y.Doc made from the earlier binary. | The result equals the current content. The outsider and a missing page id get the same 404 body. `since=999999` gives 409 `reload_required`. The 61st call in a minute gives 429 with `Retry-After`. |
| 16 | Edge: size/flood | Send a 3 MiB frame, then 200 updates/s for 15 s, from a scripted provider. | 1009, then `coedit.throttled` followed by 4006. Other participants are unaffected. |
| 17 | FR-044/046 | Set `FEATURE_COEDIT=0`, then reload A. | There is no presence, indicator, page-embed menu, restore or template UI. Editing works as before. The `y-indexeddb` data is still present, and re-enabling syncs it. |
