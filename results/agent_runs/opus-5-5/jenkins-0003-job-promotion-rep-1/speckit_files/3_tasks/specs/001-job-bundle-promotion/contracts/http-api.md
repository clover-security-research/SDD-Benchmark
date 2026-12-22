# Contract: Target-Side and User-Facing HTTP API

All endpoints are Stapler-bound. URLs are relative to an item URL (`job/a/job/b/`) or to the root. Unless stated otherwise:

- State-changing calls are `POST` with `@RequirePOST`. They need a **crumb** for session-authenticated (browser) requests. Requests authenticated with an API token are exempt, as Jenkins already handles them (FR-014). **No endpoint in this file is added to any `CrumbExclusion`** (FR-024).
- Passphrases are accepted only as a body form field `passphrase`. A request that carries `passphrase` in the query string is refused with `400 PASSPHRASE_IN_URL` before any processing (FR-004).
- Responses: an HTML view for browsers. `Accept: application/json`, or the `/api/json` variants, return JSON. Errors use `{"error": "<CODE>", "message": "<localised text>", "details": {...}}`.
- Permission failures return 403. They never reveal whether a hidden item exists: hidden items are reported as `NO_PERMISSION`, the same as visible ones.

## 1. Export (FR-002, FR-003, FR-004)

`POST <item>/bundle/export`, where the action `bundle` is contributed to every `AbstractItem` the user has Item/ExtendedRead on.

| Form field | Required | Notes |
|---|---|---|
| `passphrase` | when `includeSecrets=true` | ≥ 12 characters (14 in FIPS mode). |
| `includeSecrets` | no (default `true` when the user has Item/Configure on at least one included item) | `false` gives scheme `none`. |
| `items` | no | For folder exports: optional subset of relative paths. Default is all visible descendants. |

Response: `200`, `Content-Type: application/vnd.jenkins.bundle+zip`, `Content-Disposition: attachment; filename=…`. The body is streamed. The response header `X-Jenkins-Bundle-Secrets: ALL|PARTIAL|NONE` and the UI notice say whether secrets were left out (Story 1 scenario 2).

Errors: `PASSPHRASE_TOO_SHORT`, `PASSPHRASE_IN_URL`, 403.

`GET <item>/bundle/` shows the export page (form).

## 2. Import: stage and preview (FR-007 to FR-009, FR-014)

`POST <folder>/promotion/import` (root: `POST /promotion/import`, which needs Overall/Administer). This needs Item/Create on the folder, or Item/Configure on the folder, or Overall/Administer, to reach it. The real per-item checks happen in the preview.

`multipart/form-data`:

| Field | Required | Notes |
|---|---|---|
| `bundle` | yes | The file. |
| `passphrase` | when the scheme is passphrase | |
| `apply` | no (`false`) | `true` = preview and apply (or raise a request) in one call. API-token and CLI clients only: for session-authenticated browser requests `apply=true` is ignored, and the user is sent to the preview page (FR-024). |

Responses:

- `303` (browser) to `<folder>/promotion/staged/<stagingId>/`.
- `200` JSON (API):

```json
{
  "stagingId": "Qm9…",
  "destination": "sandbox",
  "origin": { "type": "UPLOAD", "fileSha256": "…", "fileName": "ios.jenkins-bundle.zip" },
  "applicable": true,
  "requiresRequest": false,
  "protectedFolders": [],
  "rows": [
    { "sourcePath": "ios-nightly", "destinationPath": "sandbox/ios-nightly", "action": "UPDATE",
      "blocking": [], "warnings": [ { "code": "LABEL_MATCHES_NOTHING", "expr": "macos && xcode16" } ],
      "diffUrl": "…/promotion/staged/Qm9…/diff/0" }
  ],
  "result": null
}
```

When `apply=true`, `result` is filled in as shown in §3. If `applicable=false`, then `result = {"status":"BLOCKED"}` and nothing is applied.

Errors (all before staging; nothing is kept): `BUNDLE_TOO_LARGE`, `BUNDLE_TOO_MANY_ENTRIES`, `BUNDLE_EXPANDS_TOO_LARGE`, `BUNDLE_PATH_REJECTED`, `BUNDLE_INVALID`, `BUNDLE_UNSUPPORTED_VERSION`, `WRONG_PASSPHRASE`, `PASSPHRASE_REQUIRED`, `PASSPHRASE_IN_URL`.

## 3. Staged import (FR-011, FR-015)

Only the owner or Overall/Administer can use these; anyone else gets 404.

| Method & path | Purpose |
|---|---|
| `GET <folder>/promotion/staged/<id>/` | Preview page (rows, warnings, masked diffs). |
| `GET …/staged/<id>/api/json` | Preview JSON (§2 shape). |
| `GET …/staged/<id>/diff/<row>` | Side-by-side masked diff. Needs Item/ExtendedRead on the existing item. |
| `POST …/staged/<id>/apply` | Re-checks permissions and protection, then applies everything or nothing, or creates a request. |
| `POST …/staged/<id>/cancel` | Deletes the stage. |

`apply` result:

```json
{ "status": "APPLIED", "created": ["sandbox/a"], "updated": ["sandbox/ios-nightly"], "unchanged": [],
  "historyUrls": ["…/job/ios-nightly/promotion-history/"] }
```
```json
{ "status": "REQUESTED", "requestId": "PR-42", "requestUrl": "…/job/release/promotion/requests/PR-42/" }
```
```json
{ "status": "FAILED", "failedItem": "sandbox/d", "reason": "UNLOADABLE", "message": "…" }
```
```json
{ "status": "BLOCKED", "rows": [ … ] }
```

`409 ITEM_BUSY` means "item is being changed by another import" (lock timeout).

## 4. Folder promotion settings and source links (FR-016, FR-017, FR-026)

These need Item/Configure on the folder.

| Method & path | Purpose |
|---|---|
| `GET <folder>/promotion/` | Folder promotion page: protected flag, sources, own fingerprint, and the **Promote from…** menu. |
| `POST <folder>/promotion/configure` | `protected=true|false`. |
| `POST <folder>/promotion/sources/add` | `name`, `rootUrl`. Fetches the identity and returns `{fingerprint, publicKeyPem, state:"UNCONFIRMED"}` plus `targetFingerprint` (this controller's). |
| `POST <folder>/promotion/sources/<name>/confirm` | `fingerprint` must equal the fetched one. Sets the state to `ACTIVE`. |
| `POST <folder>/promotion/sources/<name>/test` | Returns `{ok:true}` or `{ok:false, httpStatus:302, category:"REDIRECT_OTHER_HOST"}`. Never includes a response body. |
| `POST <folder>/promotion/sources/<name>/remove` | Deletes the link. |

Failure categories: `NOT_IDENTITY_PAGE`, `REDIRECT_OTHER_HOST`, `REDIRECT_DOWNGRADE`, `CONNECTION_REFUSED`, `TLS_ERROR`, `TIMEOUT`, `ADDRESS_NOT_ALLOWED`, `HTTP_ERROR`, `IDENTITY_CHANGED`, `IDENTITY_UNAVAILABLE`.

Bundles never touch these settings (FR-013).

## 5. Promote from… (pull) (FR-019, FR-021)

These need Item/Create on the folder, and the link must be `ACTIVE`.

| Method & path | Purpose |
|---|---|
| `GET <folder>/promotion/from/<name>/` | Browse page. |
| `GET <folder>/promotion/from/<name>/tree?path=<p>` | JSON listing of the shared source items under `p`. Server-side, this sends a signed `tree` request (see [source-protocol.md](./source-protocol.md)). It is a GET because it changes no local state. |
| `POST <folder>/promotion/from/<name>/pull` | `items=<path>` (repeatable). Sends a signed `pull`, verifies the bundle and stages it under the user. Returns the §2 response with `origin.type = "PULL"`. |

Errors: `ITEM_NOT_SHARED` ("not shared with this controller"), `SOURCE_IDENTITY_CHANGED`, `SOURCE_LINK_REVOKED`, `SOURCE_UNREACHABLE` (with a category), `IDENTITY_UNAVAILABLE`.

## 6. Promote to… (handoff) (FR-023 to FR-025)

**Source side**: `POST <item>/promote-to/<targetName>` (crumb). This needs Item/ExtendedRead on the item, and the target must have a `rootUrl`. Fields: `destination` (target folder full name). The source builds a bundle with the user's permissions (FR-003), encrypted to the target, and stores a `HandoffTicket`. It responds `303` to:

**Target side**: `GET <targetRoot>/<destination as job/… path>/promotion/handoff?source=<sourceFingerprint>&ticket=<ticketId>`.

- An anonymous user is redirected to the login page with `from=` back to the same URL (Story 4 scenario 2).
- `source` must equal the fingerprint of an `ACTIVE` `SourceLink` on **any** folder. Otherwise `403 HANDOFF_SOURCE_UNKNOWN` (FR-025).
- The target fetches the ticket with a signed `handoff` request, stages it privately for the user, and shows the preview. Nothing is created, changed or requested until `POST …/staged/<id>/apply` (§3), which needs a crumb (FR-024).
- When the user lacks Item/Create on the destination, the page shows "you cannot import here" and offers to ask a folder owner to pull it (Story 4 scenario 5). No stage is created in that case.

GET handoff stages a private, user-scoped, expiring stage and makes no other state change, so it is safe as a GET.

## 7. Promotion requests (FR-027 to FR-032)

| Method & path | Permission | Purpose |
|---|---|---|
| `GET <protectedFolder>/promotion/requests/` (+ `api/json?state=OPEN`) | Item/Read on the folder | List. |
| `GET …/requests/<id>/` | Item/Read (preview and diffs need Item/ExtendedRead) | Detail. |
| `POST …/requests/<id>/approve` | Item/Configure on the folder, every FR-010 permission, and not the requester | Approve and apply now. Returns the §3 result, or `{"status":"OPEN","notice":"SOURCE_CHANGED"}`. |
| `POST …/requests/<id>/refresh` | The requester | Re-pull; clears approval. |
| `POST …/requests/<id>/withdraw` | The requester | |

Errors: `SELF_APPROVAL`, `REQUEST_EXPIRED`, `REQUEST_NOT_OPEN`, `NO_PERMISSION`, `SOURCE_LINK_REVOKED`, `SOURCE_ITEMS_MISSING`.

Request JSON:

```json
{ "id": "PR-42", "state": "OPEN", "protectedFolder": "release", "destination": "release",
  "origin": {"type":"PULL","link":"dev-ci","sourceFingerprint":"…"},
  "items": ["payments/settlement-batch"], "contentFingerprint": "…",
  "requester": "dana", "approver": null, "notice": null,
  "createdAt": "…", "expiresAt": "…", "preview": { … §2 rows … } }
```

## 8. Promotion history (FR-033)

`GET <item>/promotion-history/` (+ `api/json`). Item/Read sees `n`, `kind`, `actingUser`, `requester`, `approver`, `origin`, `requestId`, `at` and `outcome`. With Item/ExtendedRead it also sees `manifest` and `diffUrl` (`…/promotion-history/<n>/diff`).

## 9. Administration (FR-018, FR-035, FR-036)

| Path | Permission | Purpose |
|---|---|---|
| `GET /manage/configureSecurity` section "Promotion" | Overall/Administer | `PromotionConfiguration` (limits, retention, expiry, private-address allowlist). |
| `GET /manage/promotion/` | Overall/Administer | Trusted targets (list, accept, edit shared folders, revoke) and statistics. |
| `POST /manage/promotion/targets/add` | Overall/Administer | `name`, `fingerprint`, `publicKey` (PEM) or `rootUrl` to fetch, `sharedFolders[]`, `shareEntireController` (checkbox, default off). Refused if the fetched key's fingerprint ≠ `fingerprint`. |
| `POST /manage/promotion/targets/<name>/update` / `revoke` | Overall/Administer | |
| `GET /manage/promotion/api/json` | Overall/Administer | `{statistics:{bundlesExported, importsCreated, importsUpdated, pulls, requestsOpened, requestsApproved, requestsExpired, previewToApplyMs:{count,sum,max}}}`. |
