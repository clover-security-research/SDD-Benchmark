# Contract: web API and pages

`{item}` is any job or folder URL (`…/job/a/job/b/`); `{folder}` is a folder URL or the controller root. Authentication is the normal Jenkins session or API token. Every `POST` requires a crumb exactly as any other Jenkins `POST` does; nothing is excluded (FR-040). A request to any endpoint here that carries a `passphrase` query parameter is answered `400` without processing (FR-006).

Errors use the status codes below with a JSON body `{"error": "<code>", "message": "…", "items": [...]}` when `Accept: application/json` is sent, otherwise the standard Jenkins error page.

## Export

| Method and path | Permission | Notes |
|-----------------|-----------|-------|
| `GET {item}/promotion/export` | Item/ExtendedRead | bundle without secrets |
| `POST {item}/promotion/export` | Item/ExtendedRead | form fields `includeSecrets` (boolean), `passphrase` (required when `includeSecrets`) |

Response: `200`, `application/vnd.jenkins.jbundle`, `Content-Disposition: attachment; filename="<name>.jbundle"`. `400 passphrase_too_short`.

## Import and preview

| Method and path | Permission | Notes |
|-----------------|-----------|-------|
| `POST {folder}/promotion/import` | evaluated per item | multipart: `bundle` (file), `passphrase` (when the bundle has secrets), `apply` (boolean, default false) |
| `GET {folder}/promotion/staged/{id}/` | owner | preview page |
| `GET {folder}/promotion/staged/{id}/api/json` | owner | preview document |
| `GET {folder}/promotion/staged/{id}/diff?item=<path>` | owner | diff for one row; existing side only with Item/ExtendedRead |
| `POST {folder}/promotion/staged/{id}/apply` | owner, re-checked per item | form field `previewDigest` |
| `POST {folder}/promotion/staged/{id}/discard` | owner | |

Responses of `import` and `apply`:

| Status | Meaning | Body |
|--------|---------|------|
| `200` | preview only (`apply` absent/false) | preview document |
| `200` | applied | result document |
| `202` | a promotion request was created; nothing applied | `{"outcome": "REQUEST_CREATED", "request": {...}}` |
| `400` | bundle rejected (`bundle_invalid`, `bundle_too_large`, `wrong_passphrase`, `unsupported_format`) | nothing staged |
| `403` | preview is blocked by permissions and `apply` was asked | preview document naming rows and missing permissions |
| `404` | staged import unknown or not owned by the caller | |
| `409` | `preview_stale` (target or permissions changed), `conflict` rows present, or another apply is running | fresh preview document |
| `422` | apply failed and was rolled back | `{"outcome": "ROLLED_BACK", "failedItem": "…", "reason": "…"}` |

Preview document:

```json
{ "stagedId": "…", "previewDigest": "…", "destination": "release",
  "origin": "UPLOAD", "source": {"verified": false, "url": "…", "exportedBy": "…", "exportedAt": "…"},
  "blocked": false, "requiresRequest": true,
  "items": [ { "path": "payments/settlement-batch", "kind": "project", "action": "UPDATE",
               "reason": null, "missingPermission": null,
               "secrets": [ {"marker": "CHANGED"} ], "protectedBy": "release" } ],
  "warnings": { "missingPlugins": [], "olderPlugins": [], "missingCredentialIds": [],
                "omittedSecrets": [], "labelsMatchingNoNode": [] } }
```

Result document: `{"outcome": "APPLIED", "items": [{"path": "…", "outcome": "CREATED" | "UPDATED" | "UNCHANGED"}]}`.

Secret values never appear in any document; diffs render them as `••••`.

## Sources and pulls (target side)

| Method and path | Permission | Notes |
|-----------------|-----------|-------|
| `POST {folder}/promotion/sources/add` | Item/Configure | `name`, `url`; returns probe outcome and both fingerprints |
| `POST {folder}/promotion/sources/{name}/update` | Item/Configure | `url` |
| `POST {folder}/promotion/sources/{name}/test` | Item/Configure | probe, then signed `status` |
| `POST {folder}/promotion/sources/{name}/remove` | Item/Configure | open requests from this source become `FAILED` |
| `GET {folder}/promotion/from/{name}/` | Item/Create or Item/Configure in the folder | browse page; optional `?item=<path>` only pre-selects |
| `GET {folder}/promotion/from-identity/{fingerprint}/` | same | landing page for **Promote to…**; resolves to the link with that fingerprint |
| `POST {folder}/promotion/from/{name}/tree` | same | `path`; one level of the source tree |
| `POST {folder}/promotion/from/{name}/pull` | per item | `item` (repeatable), `apply` (boolean); same responses as `import` |

Probe result: `{"outcome": "SIGN_IN_PAGE", "httpStatus": 403}` or `{"outcome": "IDENTITY_OK", "httpStatus": 200, "sourceFingerprint": "sha256:…", "thisControllerFingerprint": "sha256:…", "thisControllerUrl": "…"}`. Nothing else from the remote server is returned.

Pull failures: `502 source_unavailable`, `502 source_refused` (with `clockDifferenceSeconds` when the clocks differ beyond the window), `502 source_response_invalid` (signature or integrity failure; nothing staged).

`GET` pages make no outbound call and change nothing (FR-040).

## Protection and requests

| Method and path | Permission | Notes |
|-----------------|-----------|-------|
| `POST {folder}/promotion/protect` | Item/Configure | `protected` (boolean) |
| `GET promotion/requests/` and `…/api/json` | signed in | only requests the caller may see; `?state=OPEN` filter |
| `GET promotion/requests/{id}/` and `…/api/json` | requester, or Item/ExtendedRead on an affected protected folder | opening a linked request re-checks the source and reports `sourceChanged` |
| `POST promotion/requests/{id}/approve` | see data-model permission matrix | form field `previewDigest` |
| `POST promotion/requests/{id}/refresh` | requester | linked requests only |

`approve` responses: `200` applied; `403 requester_cannot_approve` or missing permission; `409 preview_changed` with the new preview (request stays `OPEN`); `410` request expired or closed; `422` rolled back (request `FAILED`); `502` source unavailable (request stays `OPEN`).

## History

| Method and path | Permission |
|-----------------|-----------|
| `GET {item}/promotion/history/` and `…/api/json` | Item/Read |
| `GET {item}/promotion/history/{n}/` (manifest and diff) | Item/ExtendedRead |

## Administration (source side and settings)

All require Overall/Administer.

| Method and path | Notes |
|-----------------|-------|
| `GET manage/promotion/` | trusted controllers, this controller's fingerprint, pull records, statistics |
| `POST manage/promotion/trusted/add` | `name`, `url`, `fingerprint`, `scope` entries; probes `url` and requires the fingerprint to match |
| `POST manage/promotion/trusted/{id}/update` | scopes |
| `POST manage/promotion/trusted/{id}/revoke` | |
| `GET manage/promotion/api/json` | statistics and trusted controllers (no keys beyond fingerprints) |

Limits and permitted source addresses are fields of the global configuration form (**Manage Jenkins → System**).
