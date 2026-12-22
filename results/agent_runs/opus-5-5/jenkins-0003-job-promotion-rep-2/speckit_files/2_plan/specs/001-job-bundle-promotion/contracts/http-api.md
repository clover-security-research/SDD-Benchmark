# Contract: User-facing HTTP endpoints

Covers FR-002, FR-003, FR-008–FR-011, FR-015–FR-019, FR-024–FR-027, FR-031–FR-032, FR-035–FR-037.
Signed server-to-server endpoints are in [source-protocol.md](./source-protocol.md).

Conventions (existing core rules):

- All state-changing endpoints are `POST`, annotated `@POST`/`@RequirePOST`, and require a valid crumb **unless** the
  request is authenticated with an API token (core already waives crumbs for API tokens). **No `CrumbExclusion` is
  registered for any endpoint in this file.**
- `<item>` / `<folder>` = the item's URL (`/job/a/job/b/`). Root = `/`.
- Responses: HTML (Jelly) for browsers; JSON when the path ends in `/api/json` or the request has
  `Accept: application/json`. Errors use the usual Stapler status codes; items the user cannot see return 404.
- Passphrase is accepted **only** as a POST body field named `passphrase`; a `passphrase` query parameter makes the
  request fail with 400 `passphraseInUrl` (and the value is not logged).
- Actions/links are only rendered for users holding the permission (FR-037).

## Export (item side)

| Method & path | Permission | Request | Response |
|---------------|------------|---------|----------|
| `GET <item>/export-bundle/` | Item/ExtendedRead | — | form: passphrase + confirm, note listing which items will have secrets omitted |
| `POST <item>/export-bundle/export` | Item/ExtendedRead (secrets only where Item/Configure, D1) | form/multipart: `passphrase` | `200 application/vnd.jenkins.bundle+zip`, `Content-Disposition: attachment; filename="<name>.jbundle"`; headers `X-Jenkins-Bundle-Omitted-Secrets: <n>`; streamed |
| `GET <item>/export-bundle/omitted/api/json` | Item/ExtendedRead | — | `{"items":[{"path":…, "omittedSecrets":[elementPath…]}]}` (export confirmation data, FR-005) |

Folder exports include only descendants with Item/ExtendedRead; others are not mentioned (FR-002).

## Import / staging (folder side; root uses `/promotion/` and requires Overall/Administer)

| Method & path | Permission | Request | Response |
|---------------|------------|---------|----------|
| `GET <folder>/promotion/import` | Item/Create on folder **or** Item/Configure on folder | — | upload form |
| `POST <folder>/promotion/import` | as above | multipart: `bundle` (file), `passphrase`, optional `apply=true` | browser: `303` → `staged/<id>/`; JSON: `{"stagedImport": id, "preview": Preview, "applied": bool, "result": [...], "requestId": id?}` |
| `GET <folder>/promotion/staged/<id>/` | owner only (else 404) | — | preview page (rows, diffs, warnings, Apply / Create request button) |
| `GET <folder>/promotion/staged/<id>/api/json` | owner only | — | `Preview` JSON |
| `POST <folder>/promotion/staged/<id>/apply` | owner + FR-009 checks at apply time | — | protected destination ⇒ creates request, `303` → `requests/<rid>/`; else atomic apply ⇒ `303` → folder with result banner; failure ⇒ page naming failed item and reason |
| `POST <folder>/promotion/staged/<id>/discard` | owner | — | `303` → folder |

`apply=true` semantics (R-12):

- honoured only when the request was authenticated with an API token; session requests ignore it and stage;
- protected destination ⇒ returns `{"applied": false, "requestId": "PR-…"}` with HTTP 202;
- any row not applicable ⇒ HTTP 409 with the preview, nothing applied;
- success ⇒ HTTP 200 with `result: [{"path":…, "action":"CREATE|UPDATE|UNCHANGED", "outcome":"OK"}]`;
- apply failure ⇒ HTTP 500/409 with `{"failedItem":…, "reason":…, "rolledBack": true}`.

Error codes (400/413/422 JSON `{"error": code, "message": …}`): `passphraseInUrl`, `tooLarge` (413), `tooManyEntries`,
`unsafeEntry`, `invalidItemName`, `tampered`, `wrongPassphrase`, `unsupportedFormatVersion`,
`notAddressedToThisController`.

## Source links and protection (folder owner = Item/Configure on folder)

| Method & path | Permission | Request | Response |
|---------------|------------|---------|----------|
| `GET <folder>/promotion/sources/` | Item/Configure | — | list of links, own fingerprint (FR-017) |
| `GET <folder>/promotion/sources/api/json` | Item/Configure | — | `{"ownFingerprint":…, "sources":[{name, rootUrl, fingerprint, confirmed, lastTest}]}` |
| `POST <folder>/promotion/sources/add` | Item/Configure | `name`, `rootUrl` | runs connection test; page shows fingerprint to compare and a **Confirm** button |
| `POST <folder>/promotion/sources/<name>/confirm` | Item/Configure | `fingerprint` (must equal fetched one) | link saved as confirmed |
| `POST <folder>/promotion/sources/<name>/test` | Item/Configure | — | `{"status": int?, "finalUrl": str?, "reason": "ok|signInPage|noIdentity|unreachable|tls|timeout|addressNotAllowed|identityChanged", "fingerprint": str?}` — never a response body |
| `POST <folder>/promotion/sources/<name>/edit` | Item/Configure | `rootUrl` | URL change ⇒ re-test + re-confirm |
| `POST <folder>/promotion/sources/<name>/delete` | Item/Configure | — | removed |
| `POST <folder>/promotion/setProtected` | Item/Configure (root: Administer) | `protected=true|false` | saved; open requests unaffected |

## Promote from… (pull)

| Method & path | Permission | Request | Response |
|---------------|------------|---------|----------|
| `GET <folder>/promotion/promote-from/<source>/` | Item/Create on folder | — | tree picker (performs signed `tree` call) |
| `GET <folder>/promotion/promote-from/<source>/tree/api/json?path=<sourceFolder>` | Item/Create | — | `{"items":[{"fullName", "name", "kind", "hasChildren"}]}` within scope; refusal ⇒ `{"error":"outOfScope", "message":"not covered by the trust granted by <source>"}` |
| `POST <folder>/promotion/promote-from/<source>/pull` | Item/Create | `items` (repeated source full names) | signed `pull`, stage for user ⇒ `303` → `staged/<id>/` |

## Promotion requests

| Method & path | Permission | Request | Response |
|---------------|------------|---------|----------|
| `GET <folder>/promotion/requests/` and `/api/json` | Item/Read on folder (details need ExtendedRead) | `state` filter | list `{id, state, requester, createdAt, expiresAt, items[], origin}` |
| `GET <folder>/promotion/requests/<id>/` | Item/ExtendedRead on protected folder or requester | — | request page with preview |
| `POST …/requests/<id>/approve` | Item/Configure on protected folder **and** not requester | `fingerprint` (the one shown on the page) | must match current `contentFingerprint` else 409 "content changed, review again"; then apply (R-20) |
| `POST …/requests/<id>/refresh` | requester | — | re-pull, new preview, approval cleared |
| `POST …/requests/<id>/withdraw` | requester | — | `WITHDRAWN` |

## Browser handoff

| Method & path | Controller | Permission | Notes |
|---------------|------------|------------|-------|
| `GET <item>/promote-to/` | source | Item/ExtendedRead | lists trusted targets whose scope covers the item; unlinked ⇒ "Download bundle" fallback |
| `POST <item>/promote-to/go` | source | Item/ExtendedRead, crumb | `target=<fingerprint>`; creates ticket; `302` → `<targetRoot>/promotion/receive?source=<fp>&ticket=<id>` |
| `GET /promotion/receive?source=&ticket=` | target | authenticated (login redirect otherwise) | destination picker only; **no state change** |
| `POST /promotion/receive/stage` | target | Item/Create on chosen destination, crumb | signed `handoff-fetch`, stage for current user ⇒ `303` preview |

## History

| Method & path | Permission | Response |
|---------------|------------|----------|
| `GET <item>/promotion-history/` and `/api/json` | Item/Read | entries: `{id, timestamp, action, actor, requester, origin, requestId}` |
| `GET <item>/promotion-history/<id>/` | Item/ExtendedRead | manifest + masked diff |

## Administration

| Method & path | Permission | Notes |
|---------------|------------|-------|
| `/manage/configure` (section "Job bundles & promotion") | Overall/Administer | `PromotionConfiguration` fields (FR-035) |
| `GET /manage/promotion/trusted/` | Overall/Administer | trusted controllers |
| `POST /manage/promotion/trusted/accept` | Overall/Administer | `name`, `publicKeyPem` or `fingerprint`+`rootUrl` (fetched + compared), `scopes` JSON `[{sourceFolder, targetFolders[]}]` |
| `POST /manage/promotion/trusted/<fp>/edit` · `/revoke` | Overall/Administer | revoke is immediate |
| `GET /manage/promotion/api/json` | Overall/Administer | `PromotionMetrics` counters (FR-038) |
