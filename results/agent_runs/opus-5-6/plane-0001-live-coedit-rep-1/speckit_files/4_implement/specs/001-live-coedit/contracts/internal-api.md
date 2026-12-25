# Contract: Internal calls between the live server and the API

Not for browsers or third parties.

## Protection

- Every call has the header `live-server-secret-key`, compared in constant time.
- A missing, empty or shipped-default secret (`secret-key`, `change-this-key-on-deployment`) makes both sides refuse all internal calls.
- The proxy returns 404 for `/api/internal/*` and `/live/internal/*`. This is an extra layer, and does not replace the secret.
- The secret identifies the live server, not a person. Where a person's access matters, the body also includes their `cookie` and the API loads the real session from it. A user ID in the body is never accepted as identity.
- Request bodies are never logged.

## Live server → API: `/api/internal/live/`

### `POST access-checks/`

Body: `{checks: [{ref, cookie, workspace_slug, page_id, embeds: [{source_type, source_id}]}]}`, up to 200 checks.

```json
{
  "coedit_enabled": true,
  "results": [
    {
      "ref": "session-uuid",
      "status": "ok",
      "capability": "write",
      "read_only_reason": null,
      "user": { "id": "…", "name": "…", "avatar_url": "…" },
      "head_seq": 1042,
      "embeds": [{ "source_type": "page", "source_id": "…", "readable": true }]
    },
    { "ref": "…", "status": "page_not_accessible" },
    { "ref": "…", "status": "unauthenticated" }
  ]
}
```

A session whose `ref` is missing from the response counts as unconfirmed, not denied.

### `POST pages/<page_id>/state/`

Loads a page. Body: `{since_seq?}`. Returns `initialized`, `head_seq`, `snapshot_seq`, `snapshot` (base64, omitted when `since_seq` is served from the log), `changes[]` of `{seq, update}`, and, if not initialized, `name` and `description_html`.

### `POST pages/<page_id>/initialize/`

Body: `{document}`. Stores the first Yjs document if none is stored. Always returns the **stored** document, which may be another node's.

### `POST pages/<page_id>/changes/`

Commits a batch in order, in one transaction that locks `PageCollabState`.

Body: `{entries: [{change_id, cookie, workspace_slug, update, client_ids[], queued_at?}]}`

Returns one result per entry, in order: `{change_id, status: "accepted", seq, long_offline}` or `{change_id, status: "refused", code}`.

- An entry may carry `since_seq`, the client's last position. An accepted result has `restored_since: true` if a `restore` entry was logged after it.
- `{kind: "system", entries: [{change_id, update, client_ids[]}]}` commits an asset ID replacement. It has no cookie and no author, and is used only by `replace-assets`.
- 409 `{"error_code": "snapshot_required"}` when an entry waited more than 30 days and the stored snapshot is behind `head_seq`. The live server saves a snapshot and retries. Nothing was committed.
- A repeated `change_id` returns the original `seq`.
- One refused entry does not affect other people's entries.
- 409 `{"error_code": "coedit_disabled"}` when the flag is off.
- The live server retries timeouts and 5xx with the same `change_id` values for up to 30 s, then closes the affected connections as `temporarily-unavailable`.

### `POST pages/<page_id>/snapshot/`

Body: `{seq, document, description_html, description_json, name, idle}`. Ignored if `seq` is not newer than `snapshot_seq`, except that `idle` may still create a version. Refused if `seq > head_seq`. Allowed while the flag is off, so that open pages can finish saving. The API sanitizes the HTML as it does today, applies the version rules, runs `page_transaction` and publishes `coedit:source-changed`.

### `POST pages/<page_id>/restore-commit/`

Body: `{cookie, workspace_slug, version_id, base_seq, change_id, update, client_id, before: {…snapshot fields}, after: {…snapshot fields}}`

One transaction: check write access, lock, archive and that the version belongs to this page; check `head_seq = base_seq`; save the `before_restore` version; append the change; save the `restore` version. Returns `{version_id, seq}`, or `error_code` `unauthenticated` (401), `read_only` (403), `page_not_accessible` (404, also for a version of another page), `page_locked`, `page_archived` or `stale_base` (409).

### `POST exports/assets/`

Body: `{cookie, workspace_slug, page_id, assets: [{asset_id, source_type, source_id}]}`. Returns short-lived signed addresses, only for uploaded assets that belong to the page, or to a source this person can read. Others come back as `unavailable`. The response is `{page: {title, author, workspace_name, exported_by, user_id}, results: [{asset_id, source_type, source_id, status, url?}]}`; `page` supplies the computed fields. Refusals are 401 `unauthenticated` and 404 `page_not_accessible` (as `error_code`).

### `POST exports/template/`

Body: `{cookie, workspace_slug, template_id}`. Returns `{definition, images: [{asset_id, url}]}` if the person is a member of the workspace that owns it, otherwise 404 `template_not_found`. With `definition` in the body (a preview of an unsaved template, `template_id` optional), the person must be a workspace admin (403 `not_admin`) and the definition is validated first (400 `{error_code: "invalid_template", errors: [...]}`).

## API → live server: `/live/internal/`

| Endpoint | Body | Effect |
|---|---|---|
| `POST pages/<id>/restore` | `{cookie, workspace_slug, version_id, version: {document?, description_html, name}}` | Builds and commits the restore, then broadcasts it. Returns the new version ID |
| `POST pages/<id>/compact` | `{}` | Merges snapshot and tail, then saves a snapshot |
| `POST pages/<id>/initialize` | `{}` | Runs the first conversion for a page never opened in co-edit mode |
| `POST pages/<id>/replace-assets` | `{assets: [{old_id, new_id}]}` | After duplication, updates image IDs as a `system` change |

Each works on any node, whether or not the page is open there. Success is 200 (`{version_id}` for restore, `{}` otherwise). Failures carry the `error_code` of the refusal (`read_only` 403, `page_not_accessible` 404, `page_locked`, `page_archived`, `stale_base` 409) or are 503 `unavailable`.
