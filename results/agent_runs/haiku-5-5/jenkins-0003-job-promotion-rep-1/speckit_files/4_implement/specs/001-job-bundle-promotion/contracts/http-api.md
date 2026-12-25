# Contract: HTTP Interface

Covers FR-008 to FR-010, FR-018, FR-020 to FR-024, FR-029, FR-030, FR-039, FR-045, FR-046. Routes are relative to the controller root URL (`/`), and the item or folder is addressed by its full name path, shown as `{item}` (for example `payments/settlement-batch`).

All routes are Stapler `doXxx` actions served under the item (`/{item}/bundle/...`) or under the root (`/bundle/...`, administrators only for root imports, FR-008). Mutating routes are POST and require a crumb (Jenkins CSRF protection) unless listed under *Handoff*.

## Common

- Authentication: the signed-in user or an API token (Basic auth with user and token, as for every Jenkins API). Scripts act as the token's user (FR-033).
- Errors: JSON `{"error": "<code>", "message": "<text>"}` with an HTTP status. Codes used: `bad-passphrase`, `bad-bundle`, `too-large`, `forbidden`, `preview-stale`, `request-not-approved`, `request-expired`, `source-unreachable`, `source-untrusted`, `not-found`.
- Nothing on the target changes for any error response (FR-011, FR-016).

## Export

### `POST /{item}/bundle/export` (or `POST /bundle/export` for the root)

Permission: `Item.EXTENDED_READ` on each item exported (FR-003). Items the user cannot read are omitted (FR-003, User Story 7).

Form fields:

| Field | Required | Notes |
|---|---|---|
| `passphrase` | yes | Minimum length 12 characters. Not stored. |
| `passphraseConfirm` | yes | Must equal `passphrase`. |
| `recursive` | no | `true` to include nested items (default `true` for folders). |

Response: `200 OK`, `Content-Type: application/zip`, `Content-Disposition: attachment; filename="<item-name>.jenkins-bundle.zip"`. The body is streamed (R11). If the size limit is reached the stream ends and the error is the trailing `too-large` JSON only when the response has not started; otherwise the download is marked failed by the connection close, and the controller logs the limit.

Errors: `400` (passphrase missing or too short), `403` (no `Item.EXTENDED_READ` on the requested root).

## Preview (upload)

### `POST /{item-or-root}/bundle/preview`

Target: an existing folder (or the root). Permission: `Item.CREATE` on the target folder for each new item and `Item.CONFIGURE` on each existing item that the import would update (FR-031). If the user lacks permission on any row, the preview still lists the row, marked `forbidden` (no apply is offered for that row).

Multipart form:

| Part | Required | Notes |
|---|---|---|
| `bundle` | yes | The ZIP file. |
| `passphrase` | yes for passphrase bundles | |

Response: `201 Created` with `Location: /{target}/bundle/previews/{previewId}`, body:

```json
{
  "previewId": "f3c2...",
  "targetFolder": "payments",
  "protectedTarget": false,
  "rows": [
    { "path": "payments/settlement-batch", "action": "update",
      "diff": [ { "line": 12, "before": "<scm>...</scm>", "after": "<scm>...</scm>" } ] },
    { "path": "payments/new-job", "action": "create", "diff": [] },
    { "path": "payments/legacy", "action": "unchanged", "diff": [] }
  ],
  "warnings": [
    { "kind": "missingPlugin", "path": "payments/new-job", "detail": "cucumber-reports" },
    { "kind": "labelNoNode", "path": "payments/settlement-batch", "detail": "linux-arm64" },
    { "kind": "missingCredential", "path": "payments/settlement-batch", "detail": "deploy-key" }
  ],
  "applyUrl": "/payments/bundle/previews/f3c2.../apply"
}
```

- `diff` values for secret fields are the literal string `********` on both sides (FR-009).
- A wrong passphrase or unreadable ZIP returns `400` with `bad-passphrase` or `bad-bundle`; no staging record is created.
- A bundle larger than the maximum returns `413` with `too-large` and the limit in bytes.
- Staging is removed after the retention period (default 24 h, FR-046).

### `GET /{target}/bundle/previews/{previewId}`

Returns the same JSON as above. Permission: the same user who created the preview, or any user with the permissions in the preview's rows. Preview IDs are not guessable (random 128-bit).

## Apply

### `POST /{target}/bundle/previews/{previewId}/apply`

Permission: `Item.CREATE` for create rows and `Item.CONFIGURE` for update rows, checked again at apply (FR-031). Requires a crumb.

Response on success: `200 OK`:

```json
{ "created": ["payments/new-job"], "updated": ["payments/settlement-batch"], "unchanged": ["payments/legacy"] }
```

Errors:

- `409 preview-stale`: an item changed on the target since the preview (FR-017). Nothing changed; the response includes the paths that changed. Client must re-preview.
- `500`: an item failed during apply. Response lists `rolledBack` (paths restored or deleted) and the failing path. No partial change remains (FR-016).
- If the target folder is protected (or the item is inside one), apply does not write. It creates a promotion request and returns `202 Accepted` with `Location: /promotion/requests/{requestId}` (FR-035).

### `POST /{target}/bundle/import?apply=true` (apply-on-import, FR-018)

Single-call variant for scripts. Accepts the same multipart form as Preview. Without `apply=true`, the call returns only the preview (FR-018). With `apply=true`, it runs preview then apply in one request and returns the apply result. If the target is protected, the call creates a request and returns `202`, exactly as above.

Permission and identity: the token's user is recorded on every change (FR-033).

## Promotion requests

### `GET /promotion/requests`

Lists requests the user can see (requester, or can configure the target folder). Query: `state=open|approved|applying|applied|failed|expired`.

### `GET /promotion/requests/{requestId}`

Returns the request: target folder, source, items, requester, approver, state, expiry, preview. Visible to the requester and to users who can configure the target folder.

### `POST /promotion/requests/{requestId}/approve`

Permission: `Item.CONFIGURE` on the protected target folder (FR-036). Refused if the caller is the requester (`forbidden`). Sets `approvedItemListHash` (FR-038). Applies the request immediately (FR-036); for a linked source, the items are fetched again at this point (FR-037).

### `POST /promotion/requests/{requestId}/refresh`

Requester only, for requests from a linked source (FR-039). Re-fetches the preview from the source without creating a new request. Returns the refreshed preview.

Errors: `409 request-not-approved` if the item list changed since approval (FR-038); `410 request-expired` after 7 days open (FR-040); `502 source-unreachable` / `403 source-untrusted` on a failed source fetch at apply (FR-041).

## Linked sources (folder owner)

### `POST /{folder}/bundle/links`

Permission: `Item.CONFIGURE` on the folder (FR-031). Form: `name`, `address`.

Behaviour: the controller follows redirects, fetches the source identity (see [controller-protocol.md](controller-protocol.md)), and stores the link as `pending`. Response `201 Created` with the link and the source's fingerprint. If the response is not a valid identity, the response is `422` with the HTTP status and the first 2 KB of the response body (FR-021).

### `POST /{folder}/bundle/links/{name}/test`

Re-fetches the source identity and checks trust. Same error body as above (FR-021). On success returns the link state (`pending` or `accepted`).

### `GET /{folder}/bundle/links/{name}/tree`

Returns the source's item tree (FR-024) as JSON: `[ {"path": "payments", "type": "folder", "children": [...]}, ... ]`, fetched through the signed protocol. Only items the target's trusted identity may see are returned.

### `POST /{folder}/bundle/links/{name}/pull`

Body: `{"items": ["payments/settlement-batch"]}`. Fetches a `pull` bundle from the source and runs the same preview as upload (FR-028). Response is the Preview JSON.

## Protected folders

### `POST /{folder}/bundle/protect` and `POST /{folder}/bundle/unprotect`

Permission: `Item.CONFIGURE` (FR-034). Response `200 OK` with `{"folder": "...", "protected": true|false}`.

## Handoff ("Promote to…", FR-029, FR-030)

### `GET /{target}/bundle/handoff?token={token}`

Loads a bundle staged on the target by the source's `Promote to…` action. The token is single-use, expires within 10 minutes, and is bound to the browser session.

- **Exempt from crumb checks** (FR-030), via a `CrumbExclusion` that matches only this route with method `GET`.
- Requires the signed-in user (redirects to sign-in otherwise, FR-029 scenario 3). The user's own session is used (FR-029).
- Permission: the same as Preview (`Item.CREATE` / `Item.CONFIGURE`). If the user lacks it, the page shows "no permission" and offers no apply (User Story 4, scenario 2).
- The handoff route only **renders a preview**. It never applies. Apply is the crumbed `POST .../apply` above, so the crumb exemption cannot apply a change cross-site.

## Source-side handoff start

### `POST /{item}/bundle/promote-to`

Runs on the source controller, for a signed-in user with `Item.EXTENDED_READ` on the item. Form: `target` (the target controller's root URL) and `targetFolder` (the folder on the target, empty for the root). See [controller-protocol.md](controller-protocol.md), Handoff sequence (decision D3). Behaviour: exports the item to a pull bundle for the target, stages it on the target through `POST {target}/bundle/protocol/handoff` (see controller-protocol.md, Handoff staging), and returns `302 Found` to `{target}/bundle/handoff?token=...` in the user's browser. The user needs no account on the target beyond their own session there (Assumptions).

## Administration

### System configuration (`Manage Jenkins > Configure System`)

Fields: `maxBundleBytes` (default 209715200), `stagingRetention` (default 24 h), `requestExpiry` (default 7 days). Each is validated as a positive value (FR-046).

### Statistics page `GET /manage/bundle/stats` (administrators only)

Counts of exports, imports split into creates and updates, pulls, and request outcomes, plus the median time from preview to apply (FR-044).
