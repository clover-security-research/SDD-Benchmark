# Contract: HTTP / UI Endpoints (target and source controllers)

Conventions:
- `{item}` is the URL of any item (for example `job/mobile/job/ios-nightly/`). `{folder}` is the URL of a folder item or the root `/`.
- Unless marked otherwise, every state-changing endpoint is `POST`. It requires a valid crumb or API-token Basic authentication (the existing `ApiCrumbExclusion` behaviour), and enforces the listed permission as the authenticated user.
- Responses are HTML for browsers and JSON when `Accept: application/json` is sent or the `/api/json` suffix is used.
- Errors: `403` for missing permission, `404` for staged imports or requests the caller does not own or may not see, `409` for conflicts (overlapping import, concurrent change, request state), and `400` for validation errors.

## Export (source or any controller)

| Method & path | Permission | Params | Result |
|---|---|---|---|
| `GET {item}/promotion/` | Item/ExtendedRead | — | Export page (passphrase form) |
| `POST {item}/promotion/export` | Item/ExtendedRead (secrets only for items where Configure is held) | form: `passphrase` (≥ 12 chars when any secret is included; optional otherwise) | `200`, `Content-Type: application/vnd.jenkins.bundle+zip`, `Content-Disposition: attachment; filename="<name>.jenkins-bundle"`, streamed |

A `passphrase` supplied in the query string is rejected with `400` (FR-005).

## Import / preview / apply (target)

| Method & path | Permission | Params | Result |
|---|---|---|---|
| `GET {folder}/promotion/import` | Item/Create **or** Item/Configure on folder; Overall/Administer at root | — | Upload form |
| `POST {folder}/promotion/import` | same | multipart: `bundle` (file), `passphrase`, `apply` (`true`/`false`, default `false`) | `apply=false`: `303` → `staged/<id>/` (JSON: `201 {stagedId, preview}`). `apply=true`: preview + apply in one call → `200 {result: APPLIED|REQUESTED|BLOCKED, rows:[…], requestId?}`. Wrong passphrase → `400 {"error":"passphrase does not match"}` and nothing is staged |
| `GET {folder}/promotion/staged/<id>/` | owner only | — | Preview page / JSON (see Preview JSON) |
| `GET {folder}/promotion/staged/<id>/diff?row=<relPath>` | owner only | — | Masked side-by-side diff fragment |
| `POST {folder}/promotion/staged/<id>/apply` | owner; per-row FR-011 | — | `200 {result, rows}`; `409` on concurrent change ("re-preview required") or overlapping import; `REQUESTED` if a protected folder is involved |
| `POST {folder}/promotion/staged/<id>/requestPromotion` | owner | `comment` | `303` → request page |
| `POST {folder}/promotion/staged/<id>/discard` | owner | — | `303` → folder |

### Preview JSON

```json
{
  "stagedId": "…", "destination": "sandbox", "origin": "UPLOAD",
  "source": { "kind": "UPLOAD", "bundleFingerprint": "…" },
  "protectedFolder": null, "applicable": true,
  "rows": [
    { "path": "ios-nightly", "target": "sandbox/ios-nightly", "action": "CREATE",
      "secrets": "INCLUDED", "secretChanges": 1,
      "warnings": [ { "kind": "MISSING_PLUGIN", "detail": "xcode-plugin" } ],
      "blockedReason": null }
  ]
}
```

Secret values never appear. The diff is not included in the JSON unless `?diff=true` is given, and is masked when it is.

## Linked sources (target folder)

| Method & path | Permission | Params | Result |
|---|---|---|---|
| `GET {folder}/promotion/sources/` | Item/Configure (manage); Item/Create (see list for pulling) | — | List + target's own SHA-256 fingerprint |
| `POST {folder}/promotion/sources/fetchIdentity` | Item/Configure | `url` | `200 {fingerprint, legacyFingerprint}` or `200 {error: HTTP_STATUS|REDIRECT_OFF_HOST|NOT_IDENTITY_PAGE|TLS_ERROR|TIMEOUT|UNREACHABLE, httpStatus?, finalHost?}`. The response body of the remote is never included |
| `POST {folder}/promotion/sources/add` | Item/Configure | `name`, `url`, `confirmedFingerprint` (must equal the fingerprint fetched now) | `303` |
| `POST {folder}/promotion/sources/<name>/test` | Item/Configure | — | Same as `fetchIdentity` + `{identityMatches}` |
| `POST {folder}/promotion/sources/<name>/reconfirm` | Item/Configure | `confirmedFingerprint` | `303`; clears `IDENTITY_CHANGED` |
| `POST {folder}/promotion/sources/<name>/remove` | Item/Configure | — | `303` |
| `GET {folder}/promotion/sources/<name>/browse?path=` | Item/Create on folder | — | Signed browse to the source; JSON `{items:[{path,type,name}]}` or `{error:"this controller has not been authorised to pull into this folder"\|"source identity changed"\|"source unreachable"}` |
| `POST {folder}/promotion/sources/<name>/pull` | Item/Create on folder | `items` (repeated source full names) | Signed pull; stages with origin `PULL`; `303` → `staged/<id>/` |

## Protection and requests (target folder)

| Method & path | Permission | Params | Result |
|---|---|---|---|
| `POST {folder}/promotion/protection` | Item/Configure | `protected=true|false` | `303`; history entry `PROTECTION_CHANGED` |
| `GET {folder}/promotion/requests/` | Item/Read | `state=` filter | List (summary only; preview needs ExtendedRead) |
| `GET {folder}/promotion/requests/<id>/` | Item/Read on the folder (summary), Item/ExtendedRead (preview + diff) | — | Request page / JSON |
| `POST …/requests/<id>/approve` | Item/Configure on the protected folder, approver ≠ requester, FR-011 as approver; `fingerprints` param must equal the current fingerprints (binds the approval to what was displayed) | `fingerprints` | `200 {state}`, `403` if self-approval, `409` if the state is not `open`/`failed` or the fingerprints differ |
| `POST …/requests/<id>/refresh` | requester | — | `200 {state:"open"}`; `409` while `applying` |
| `POST …/requests/<id>/withdraw` | requester | — | `200 {state:"withdrawn"}` |

## History (any item)

| Method & path | Permission | Result |
|---|---|---|
| `GET {item}/promotion-history/` | Item/Read | Entries (summary) |
| `GET {item}/promotion-history/<n>/` | Item/ExtendedRead | Manifest + masked diff |

## Browser hand-off

| Controller | Method & path | Permission / CSRF | Params | Result |
|---|---|---|---|---|
| source | `GET {item}/promotion/promoteTo` | Item/Configure | — | Choose target (TrustedController) + destination folder (from `targetScopes`) |
| source | `POST {item}/promotion/promoteTo` | Item/Configure, crumb | `target`, `folder` | Auto-submitting form to `<target>/promotion/handoff` |
| target | `POST /promotion/handoff` | **crumb-exempt** (only this exact path); any or no user | `bundle` (b64), `folder`, `sourceFingerprint`; `apply` is **ignored** | Validates the signature against a `SourceLink` on `folder` (FR-028); stages origin `HANDOFF`. Signed in: `303` → `{folder}/promotion/staged/<id>/`. Anonymous: `303` → login → `/promotion/handoff/claim?token=…`. Never applies and never creates a request |
| target | `GET /promotion/handoff/claim?token=` | authenticated | — | Binds the staged import to the user; `303` to the preview |

## Administration (source side)

| Method & path | Permission | Result |
|---|---|---|
| `GET /manage/promotion-trust/` | Overall/Administer | Trusted controllers, own fingerprint, served-pull log, statistics |
| `POST /manage/promotion-trust/accept` | Overall/Administer | `name`, `fingerprint`, `publicKey` (or `url` to fetch the key, then compare with the fingerprint), `sourceScopes[]`, `targetScopes[]` |
| `POST /manage/promotion-trust/<name>/edit` | Overall/Administer | scopes |
| `POST /manage/promotion-trust/<name>/revoke` | Overall/Administer | — |
| `/manage/configureSecurity` section | Overall/Administer | `PromotionConfiguration` fields |

The signed source API (`/promotion-source/*`) is specified in [source-protocol.md](./source-protocol.md).

## Visibility (FR-040)

Each action link (Export, Import, Promote from…, Promote to…, Sources, Protection, Requests, Promotion history) is contributed by a `TransientActionFactory`. It returns `null` from `getIconFileName()` / `getUrlName()` when the current user lacks the permission listed above, and that permission is re-checked on every request.
