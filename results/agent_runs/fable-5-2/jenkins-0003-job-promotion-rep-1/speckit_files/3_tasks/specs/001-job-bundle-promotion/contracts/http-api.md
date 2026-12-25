# Contract: Web and Scriptable HTTP Interface

`{item}` is any item URL (`…/job/a/job/b`), `{group}` an item that can contain items, or the controller root (where the prefix is `/bundle/` and item-level permissions are replaced by the root's). All paths are relative to the Jenkins root URL.

## Conventions

- Authentication: browser session or API token (HTTP Basic), exactly as elsewhere in Jenkins.
- **Every POST below is checked for a crumb by the standard filter when session-authenticated. None of these addresses has a crumb exclusion.** API-token requests are exempt by the existing rule.
- GET endpoints never stage, apply, contact another controller or change settings.
- Responses are HTML pages by default and JSON when `Accept: application/json` is sent.
- A `passphrase` parameter is read only from the request body. A request whose query string contains `passphrase` is answered `400` and not processed.
- Identifiers in paths (`{stagedId}`, `{requestId}`) must match `[0-9a-f]{32}`; anything else, an unknown id, and an id the caller may not see all give the same `404`.
- A caller lacking the stated permission gets the standard Jenkins `403` (or `404` where the item itself is not visible to them).
- Menu entries and buttons are rendered only for users holding the permission (FR-060).

## Export

| Method | Path | Permission | Body | Result |
|---|---|---|---|---|
| GET | `{item}/bundle/` | `Item.EXTENDED_READ` | | export form and history link |
| GET | `{item}/bundle/export` | `Item.EXTENDED_READ` | | bundle ZIP without secrets |
| POST | `{item}/bundle/export` | `Item.EXTENDED_READ` | form: `includeSecrets` (bool), `passphrase` | bundle ZIP |

- Nested items are included only where the caller has `Item.EXTENDED_READ` on that item; the count of those left out is in the manifest (`omittedItemCount`) and in the `X-Jenkins-Bundle-Omitted-Items` response header.
- Secrets are included only for items on which the caller has `Item.CONFIGURE`; the number of items whose secrets were omitted is in `X-Jenkins-Bundle-Secrets-Omitted`.
- `includeSecrets=true` with no passphrase, or one shorter than 12 characters → `400` with a message offering export without secrets. Disabled by the administrator → `403`.
- Response: `Content-Type: application/zip`, `Content-Disposition: attachment`, `Cache-Control: no-store`.

## Import and preview

| Method | Path | Permission | Body | Result |
|---|---|---|---|---|
| GET | `{group}/bundle/import` | `Item.CREATE` on `{group}` (to see the page) | | upload form |
| POST | `{group}/bundle/import` | authenticated; rows authorised individually | multipart: `bundle` (file), `passphrase` (optional), `apply` (bool, default false) | `303` to the staged preview; with `apply=true` an *import result* |
| GET | `{group}/bundle/staged/{stagedId}/` | owner of the staged import | | preview |
| GET | `{group}/bundle/staged/{stagedId}/diff?row=N` | owner | | masked side-by-side diff of one row |
| POST | `{group}/bundle/staged/{stagedId}/apply` | owner; rows re-authorised | form: `previewDigest` | *import result* |
| POST | `{group}/bundle/staged/{stagedId}/discard` | owner | | staged content deleted |

Preview JSON:

```json
{
  "stagedId": "…", "previewDigest": "…", "applicable": true,
  "origin": { "kind": "UPLOAD", "fileSha256": "…", "claimed": { "sourceUrl": "…", "exportedBy": "…", "exportedAt": "…" } },
  "protectedFolders": [],
  "rows": [
    { "path": "team/build", "action": "UPDATE", "secrets": "included",
      "warnings": [ { "kind": "PLUGIN_OLDER", "text": "git" } ] }
  ]
}
```

Row actions: `CREATE`, `UPDATE`, `UNCHANGED`, `CONFLICT` (with `reason`), `NOT_PERMITTED` (no reason, no diff).

The diff endpoint returns the existing side only when the caller has `Item.EXTENDED_READ` on that item; every secret is rendered as `********`, a changed secret as `******** (secret changed)`.

*Import result* JSON:

```json
{ "outcome": "APPLIED | REQUEST_CREATED | NOT_APPLICABLE | STALE_PREVIEW | BUSY | FAILED",
  "requestId": "… (REQUEST_CREATED only)",
  "previewDigest": "… (STALE_PREVIEW: the new one)",
  "items": [ { "path": "team/build", "result": "CREATED | UPDATED | UNCHANGED | ROLLED_BACK | NOT_PERMITTED | CONFLICT | FAILED", "message": "…" } ],
  "warnings": [ … ] }
```

| Outcome | HTTP status | Meaning |
|---|---|---|
| `APPLIED` | 200 | every item written; history recorded |
| `REQUEST_CREATED` | 202 | a protected folder is involved; nothing applied |
| `NOT_APPLICABLE` | 409 | at least one row is `CONFLICT` or `NOT_PERMITTED`; nothing applied |
| `STALE_PREVIEW` | 409 | digest not current, or the target changed since preview; a new preview was computed |
| `BUSY` | 409 | another apply holds one of the same items |
| `FAILED` | 500 | an item failed; everything was rolled back |

Invalid bundle, wrong passphrase or altered bundle → `400` with a message; nothing is staged.

## Promote from a linked controller

| Method | Path | Permission | Body | Result |
|---|---|---|---|---|
| GET | `{group}/bundle/promote-from?source=NAME&item=PATH` | `Item.CREATE` on `{group}` | | page listing usable sources; if `source`/`item` are given and valid they are preselected in a form. **No request is sent to the source and nothing is staged.** |
| POST | `{group}/bundle/promote-from/browse` | `Item.CREATE` on `{group}` | form: `source`, `path` | listing of the source folder (names, kinds), within the link's scope |
| POST | `{group}/bundle/promote-from/pull` | `Item.CREATE` on `{group}`; rows authorised individually | form: `source`, `item` (repeatable), `apply` (bool) | as `import` |

`source` and `item` query values are untrusted: `source` must equal the name of a source usable from `{group}`, `item` must be a syntactically valid relative path; both are shown as plain text.

Errors from the source are reported in categories only: not accepted for this folder or item not available (one message for both), source unreachable, source identity changed (re-confirm fingerprint), response could not be verified, probable clock difference.

## Promotion requests

| Method | Path | Permission | Body | Result |
|---|---|---|---|---|
| GET | `{group}/bundle/requests/` | authenticated | | requests the caller may see whose destination is `{group}` or below |
| GET | `{group}/bundle/requests/{requestId}/` | requester, or `Item.CONFIGURE` on every protected folder involved | | request with current preview and `previewDigest` |
| GET | `{group}/bundle/requests/{requestId}/diff?row=N` | same | | masked diff |
| POST | `{group}/bundle/requests/{requestId}/approve` | `Item.CONFIGURE` on every protected folder involved, and not the requester | form: `previewDigest` | *import result*, or `409` `PREVIEW_CHANGED` / `SOURCE_CHANGED` / `SOURCE_UNREACHABLE` with the current digest |
| POST | `{group}/bundle/requests/{requestId}/refresh` | requester | | new preview; earlier digest no longer approvable |
| POST | `{group}/bundle/requests/{requestId}/withdraw` | requester | | request closed as failed ("withdrawn"), held content deleted |

A requester calling `approve` gets `403` whatever their permissions.

## Folder promotion settings

| Method | Path | Permission | Body | Result |
|---|---|---|---|---|
| GET | `{group}/bundle/settings` | `Item.CONFIGURE` | | protected flag, sources with state, this controller's fingerprint |
| POST | `{group}/bundle/settings/protect` | `Item.CONFIGURE` | form: `protected` (bool) | flag set; history entry written |
| POST | `{group}/bundle/settings/sources/add` | `Item.CONFIGURE` | form: `name`, `url` | connection check result with fingerprint; source stored unconfirmed |
| POST | `{group}/bundle/settings/sources/{name}/confirm` | `Item.CONFIGURE` | form: `fingerprint` (the one displayed) | identity pinned |
| POST | `{group}/bundle/settings/sources/{name}/test` | `Item.CONFIGURE` | | connection check result |
| POST | `{group}/bundle/settings/sources/{name}/edit` | `Item.CONFIGURE` | form: `name`, `url` | changing the URL returns the source to unconfirmed |
| POST | `{group}/bundle/settings/sources/{name}/remove` | `Item.CONFIGURE` | | removed |
| GET | `{group}/bundle/settings/sources/{name}/link-request` | `Item.CONFIGURE` | | text document for the source administrator |

Connection check result: `{ "result": "CONTROLLER | UNREACHABLE | NOT_JENKINS | REDIRECTED | HTTP_STATUS", "fingerprint": "… (CONTROLLER)", "host": "… (REDIRECTED)", "status": 502, "insecure": true }`. No part of the remote response body is ever included.

## History

| Method | Path | Permission | Result |
|---|---|---|---|
| GET | `{item}/bundle/history/` | `Item.READ` | entries: when, who, kind, origin, approver |
| GET | `{item}/bundle/history/{entryId}/` | `Item.READ`; manifest and diff only with `Item.EXTENDED_READ` | entry detail |

## Promote to (source controller)

| Method | Path | Permission | Result |
|---|---|---|---|
| GET | `{item}/bundle/promote-to` | `Item.READ` | for each accepted link whose scope contains the item: target folder and a link `{targetUrl}/job/…/bundle/promote-from?source=…&item=…` |

The link is an ordinary navigation. No bundle, secret, passphrase or token is placed in it.

## Administration (source controller and instance settings)

| Method | Path | Permission | Body | Result |
|---|---|---|---|---|
| GET | `manage/controller-links/` | `Jenkins.ADMINISTER` | | this controller's fingerprint; accepted links with scope and staleness; statistics |
| POST | `manage/controller-links/inspect` | `Jenkins.ADMINISTER` | form: `linkRequest` (text) | parsed target URL, folder and locally computed fingerprint for comparison; nothing stored |
| POST | `manage/controller-links/accept` | `Jenkins.ADMINISTER` | form: `linkRequest`, `fingerprint` (as compared), `scope` (repeatable, at least one) | accepted link |
| POST | `manage/controller-links/{id}/scope` | `Jenkins.ADMINISTER` | form: `scope` (repeatable) | scope replaced |
| POST | `manage/controller-links/{id}/revoke` | `Jenkins.ADMINISTER` | | link removed |

Instance limits are fields of the standard system configuration form (`BundleConfiguration`), saved with the form by an administrator.
