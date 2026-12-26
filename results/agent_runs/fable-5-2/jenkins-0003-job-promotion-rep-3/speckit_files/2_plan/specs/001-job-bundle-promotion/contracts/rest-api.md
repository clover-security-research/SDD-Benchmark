# Contract: web and remote API

Covers FR-002, FR-010–FR-017, FR-026–FR-030, FR-032, FR-037–FR-048. Entities: [data-model.md](../data-model.md).

## Conventions

- `<item>` is the URL of a job or folder (`…/job/payments/job/settlement-batch/`); `<folder>` is the URL of a folder; the controller root is served by `<root>/manage/promotion/`.
- Every state-changing endpoint accepts **POST only** and goes through the standard crumb filter. Browser sessions must send a crumb. Calls authenticated with an API token follow core's existing rule for token-authenticated requests. No endpoint in this document is crumb-exempt (FR-039).
- Every endpoint checks its permission itself; the UI only shows actions the user may use (FR-048).
- Errors: `403` missing permission (standard access-denied handling), `404` unknown id **or an id owned by another user**, `400` invalid input, `409` state conflict (stale preview, request not open, another import in progress), `413` limit exceeded, `422` bundle refused. JSON error body: `{"error": "<CODE>", "message": "<localized, no secrets, no remote content>"}`.
- JSON is returned when the request has `Accept: application/json` or uses the `…/api/json` form; otherwise HTML or a redirect to the HTML page.
- Passphrases are accepted only as form fields in a POST body. A request with `passphrase` in the query string is rejected with `400` and the value is not logged.
- Secret values never appear in any response; masked positions read `••••`.

## Export

### `POST <item>/promotion/export`

Permission: Item/ExtendedRead on `<item>`.

| Form field | | |
|---|---|---|
| `secrets` | `true`/`false` (default `false`) | include secrets of items the caller holds Item/Configure on |
| `passphrase` | required iff `secrets=true` | ≥ 12 characters |
| `download` | `direct` (default for API) / `page` (UI) | |

- `direct`: `200`, body = bundle, `Content-Type: application/vnd.jenkins.jbundle+zip`, `Content-Disposition: attachment; filename="<name>.jbundle"`, headers `X-Promotion-Export-Id`, `X-Promotion-Included`, `X-Promotion-Skipped`, `X-Promotion-Without-Secrets` (counts).
- `page`: `303` to `<item>/promotion/exports/<id>/`, which shows the report and a single-use download button (POST).
- `413 BUNDLE_TOO_LARGE` names the limit; no partial bundle is sent.

### `GET <item>/promotion/exports/<id>/api/json`

Owner only. `{"id", "root", "included": 310, "skipped": ["payments/x"], "withoutSecrets": ["payments/y"]}`. `skipped` lists only items the caller can see.

## Import and preview

### `POST <folder>/promotion/import` · `POST <root>/manage/promotion/import`

Multipart form. Permission to call: Item/Create or Item/Configure on `<folder>` (Overall/Administer at the root); per-item permissions are evaluated in the preview.

| Part | | |
|---|---|---|
| `bundle` | file, required | |
| `passphrase` | optional | required to import secrets from a bundle that has them |
| `withoutSecrets` | `true` to import a bundle with secrets without its secrets | |
| `apply` | `true` for preview-and-apply in one call (FR-017) | |

Responses:

- Without `apply`: `201` with `Location: <folder>/promotion/imports/<id>/` and the **preview document** below (HTML clients get `303`).
- With `apply=true`: the **result document** below. Status `200` applied, `202` request created (protected destination), `409` not applicable (nothing changed).
- `422 BUNDLE_REFUSED` (with a reason code from the validation list in [bundle-format.md](./bundle-format.md)), `422 WRONG_PASSPHRASE`, `422 PASSPHRASE_REQUIRED` (bundle has secrets and neither `passphrase` nor `withoutSecrets` was given), `413`.

### `GET <folder>/promotion/imports/<id>/` (HTML) · `…/api/json`

Owner only, same folder only, until `expiresAt`.

Preview document:

```json
{
  "id": "9f2c…",
  "destination": "release",
  "origin": { "type": "UPLOAD", "fileName": "payments.jbundle", "sha256": "…" },
  "claimed": { "sourceUrl": "https://dev-ci.example.com/", "sourceFingerprint": "…",
               "exporter": "alice", "exportedAt": "2026-12-26T10:15:30Z" },
  "applicable": false,
  "protected": false,
  "expiresAt": "2026-12-27T10:20:00Z",
  "rows": [
    { "path": "payments/settlement-batch", "kind": "JOB", "action": "UPDATE",
      "secrets": { "added": 0, "changed": 1, "unchanged": 1, "keptFromTarget": 0, "empty": 0 },
      "warnings": [ { "type": "MISSING_CREDENTIAL", "id": "settlement-sftp" } ] },
    { "path": "payments/legacy-report", "kind": "JOB", "action": "NOT_PERMITTED",
      "reason": "MISSING_CONFIGURE" }
  ],
  "warnings": [ { "type": "OLDER_PLUGIN", "name": "git", "bundleVersion": "5.7.0", "installedVersion": "5.2.1" } ]
}
```

`origin.type` is `LINK` with `linkName` and `sourceFingerprint` for pulls; `claimed` is present only for uploads.

### `GET <folder>/promotion/imports/<id>/diff?path=<item path>`

Owner only. Side-by-side masked diff for one row. The "current" side is present only if the caller holds Item/ExtendedRead on the existing item; otherwise `"current": null` and only the incoming configuration is returned (FR-015).

### `POST <folder>/promotion/imports/<id>/apply`

Owner only. Re-checks protection, permissions and target state under the apply lock.

Result document:

```json
{
  "status": "APPLIED",
  "items": [
    { "path": "payments", "outcome": "UNCHANGED" },
    { "path": "payments/settlement-batch", "outcome": "UPDATED" },
    { "path": "payments/nightly/reconcile", "outcome": "CREATED" }
  ]
}
```

| `status` | HTTP | Meaning |
|---|---|---|
| `APPLIED` | 200 | all rows applied; history entries written |
| `REQUEST_CREATED` | 202 | destination is protected; adds `"request": {"id": "PR-17", "state": "OPEN", "url": "…"}`; nothing changed |
| `NOT_PERMITTED` / `BLOCKED` | 409 | items list the rows with `REFUSED` and `reason` (missing permission, type clash, …); nothing changed |
| `STALE_PREVIEW` | 409 | a target item changed since the preview; preview again |
| `BUSY` | 409 | another import is in progress |
| `FAILED` | 500 | an item failed; every item restored; the failing row has `outcome: FAILED` and a message, the others `ROLLED_BACK` |

### `POST <folder>/promotion/imports/<id>/discard`

Owner only. Deletes the staged content.

## Folder sources (target side)

Permission for all: Item/Configure on `<folder>`, except where stated.

| Endpoint | Purpose |
|---|---|
| `GET <folder>/promotion/settings` | settings page: sources, protected flag, this controller's promotion fingerprint and the folder path to send to the source administrator (FR-029) |
| `POST <folder>/promotion/sources/check` (`name`, `url`) | reads the source identity; returns `{"outcome": "OK", "fingerprint": "…", "checkToken": "…"}` or `{"outcome": "<category>", "status": 502, "host": "other.example"}` per [peer-protocol.md](./peer-protocol.md). Never any remote content |
| `POST <folder>/promotion/sources/add` (`name`, `url`, `checkToken`, `fingerprintConfirmed=true`) | saves the link in state `AWAITING_ACCEPTANCE`. `checkToken` ties the save to the identity the user was shown; the server stores the key it fetched, not a value from the form |
| `POST <folder>/promotion/sources/<name>/test` | re-reads identity and tries a signed browse; returns outcome category and link state |
| `POST <folder>/promotion/sources/<name>/reconfirm` (`checkToken`, `fingerprintConfirmed=true`) | re-pins a `BROKEN` link |
| `POST <folder>/promotion/sources/<name>/remove` | deletes the link |
| `POST <folder>/promotion/protect` (`protected=true|false`) | sets the flag and appends to the protection log |

## Promote from a linked source

Permission: Item/Create or Item/Configure on `<folder>`, where `<folder>` or one of its ancestors has an active link named `<name>`.

| Endpoint | Purpose |
|---|---|
| `GET <folder>/promotion/promote[?source=<fingerprint>&item=<path>]` | promote page. Query values only pre-select; nothing is contacted, pulled or staged by this GET (FR-038) |
| `POST <folder>/promotion/sources/<name>/browse` (`path`) | signed browse; returns `{"path", "children": [{"name","kind","displayName"}]}` |
| `POST <folder>/promotion/sources/<name>/pull` (`item` repeated, optional `apply=true`) | signed pull, then identical to import: preview document (`201`) or result document |

Link not usable → `409` with `LINK_AWAITING_ACCEPTANCE` (body includes this controller's fingerprint and the folder path to send), `LINK_BROKEN`, or `SOURCE_UNREACHABLE`.

## Promote to (source side)

`GET <item>/promotion/targets/api/json` — Item/ExtendedRead on `<item>`. Lists `{label, url}` for acceptances whose scope contains the item and that have a target URL; `url` is the target's promote page with `source` and `item` filled in. Empty for items outside every scope. No POST exists: the source never sends content through the browser.

## Promotion requests

| Endpoint | Permission | Purpose |
|---|---|---|
| `GET <folder>/promotion/requests/` · `…/api/json` | Item/Read on the protected folder | list requests (id, state, requester, origin, destination, created, expires) |
| `GET <folder>/promotion/requests/<id>/` · `…/api/json` | Item/Read | request with rows and warnings; diffs via `…/diff?path=` need Item/ExtendedRead on the destination, and on the existing item for the "current" side |
| `POST …/requests/<id>/refresh` | requester only; origin `LINK` | re-pull, replace preview, record event (FR-043) |
| `POST …/requests/<id>/review` | approver permissions | for `LINK` origins fetch the current source version and return the request document with `contentDigest` and `previewDigest` to approve |
| `POST …/requests/<id>/approve` (`contentDigest`, `previewDigest`) | not the requester; Item/Configure on the protected folder; all import permissions for the rows | approve and apply |

`approve` responses: `200` result document with `status: APPLIED`; `409 CONTENT_CHANGED` (request stays `OPEN`, body carries the fresh digests and the reviewer must look again); `409 REQUEST_NOT_OPEN`; `409 REQUEST_EXPIRED`; `403 REQUESTER_CANNOT_APPROVE`; `409 REQUESTER_LOST_ACCESS`; `409 SOURCE_ITEM_MISSING`; `500` with `status: FAILED` after rollback.

There is no reject or withdraw endpoint in this version.

## Promotion history

| Endpoint | Permission |
|---|---|
| `GET <item>/promotion/history/` · `…/api/json` | Item/Read: entries with actor, time, action, origin, request/requester/approver |
| `GET <item>/promotion/history/<seq>/` · `…/api/json` | Item/Read for the header; `manifest` and `diff` fields are present only with Item/ExtendedRead |

## Administration (source side and instance-wide)

Permission for all: Overall/Administer. Under `<root>/manage/promotion/`.

| Endpoint | Purpose |
|---|---|
| `GET ./` | settings, trusted controllers, counters, this controller's promotion fingerprint |
| `POST configSubmit` | `maxBundleSizeMb`, `maxBundleItems`, `stagingRetentionHours`, `requestExpiryDays`, `permittedSourceHosts` |
| `POST trusted/add` (`label`, `targetFingerprint`, `targetFolder`, `targetUrl?`, `scope` repeated, `includeSecrets`, `understood=true`) | accept a link. The form states who will receive what; `understood` must be set |
| `POST trusted/<id>/update` | same fields; records who and when |
| `POST trusted/<id>/remove` | effective immediately |
| `GET statistics/api/json` | counters (FR-049) |

## Extension point

`jenkins.promotion.PromotionListener` (`ExtensionPoint`): `onExported`, `onImported`, `onRequestOpened`, `onRequestApproved`, `onRequestExpired`. Event objects expose ids, user ids, paths, origins, outcomes and digests only.
