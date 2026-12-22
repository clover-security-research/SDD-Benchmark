# Contract: Legal Hold OCS API

**App**: `legal_hold` | **Base**: `/ocs/v2.php/apps/legal_hold/api/v1` | **Format**: OCS JSON (`OCS-APIRequest: true`, `?format=json`)

Controllers are `OCSController` subclasses using `#[ApiRoute]` and `#[NoAdminRequired]`. They are documented for `openapi-extractor` and the generated `apps/legal_hold/openapi.json` is the machine-readable form of this contract. Types used in responses are declared in `lib/ResponseDefinitions.php` (`LegalHoldCase`, `LegalHoldCustodian`, …).

## Common rules

- **Authorization runs before the action, on the server** (FR-007). Roles: **V** = owner, member or instance admin; **M** = owner or member; **O** = owner or instance admin; **open** = the case must have status `open`.
- **Uniform denial**: Any failed case check, including a non-existent case, returns `404` with `{"ocs":{"meta":{"status":"failure","statuscode":404,"message":"Not found"},"data":[]}}`. The body is the same whether the resource exists or not (US2-6).
- **Closed case**: For a role-satisfying user calling a write action on a closed case, the response is `409` `{"message":"Case is closed"}`.
- **Validation errors**: `400` with `{"message": "<translated>", "field": "<name>"}`.
- **Secrets**: Secrets are never present in responses (FR-032).
- **Logging**: Every successful action listed in the case-log action list ([data-model.md](../data-model.md#case-log-actions)) writes exactly one log entry.

## Cases

| Method & path | Role | Body / query | Response `data` |
|---|---|---|---|
| `GET /cases` | any user | `?status=open\|closed` | `LegalHoldCase[]`: only cases where the user is owner/member; all cases for admins (FR-005) |
| `POST /cases` | eDiscovery manager or admin | `{name, matterNumber, description?, defaultHoldType?}` | `LegalHoldCase` (201) |
| `GET /cases/{caseId}` | V | | `LegalHoldCase` incl. `role` of the caller (`owner\|member\|admin`) |
| `PUT /cases/{caseId}` | M, open | `{name?, matterNumber?, description?, defaultHoldType?}` | `LegalHoldCase` |
| `POST /cases/{caseId}/close` | O, open | | `LegalHoldCase` |
| `DELETE /cases/{caseId}` | O | | `[]` |
| `POST /cases/{caseId}/handover` | O | `{newOwner, keepAsMember: bool}` | `LegalHoldCase`. `400` if `newOwner` is not an eDiscovery manager or admin (FR-006) |

`LegalHoldCase`: `{id, name, matterNumber, description, owner: {uid, displayName}, status, defaultHoldType, createdAt, closedAt, role}`

## Case team

| Method & path | Role | Body | Response |
|---|---|---|---|
| `GET /cases/{caseId}/members` | V | | `{uid, displayName, isGuest, addedBy, addedAt}[]` |
| `POST /cases/{caseId}/members` | O, open | `{uid}` | member |
| `DELETE /cases/{caseId}/members/{uid}` | O | | `[]` |

## Custodians

| Method & path | Role | Body / query | Response |
|---|---|---|---|
| `GET /cases/{caseId}/custodian-candidates` | M, open | `?search=<term>&limit=25` | `{uid, displayName, email, enabled}[]`. Matches display name, email and UID over **all** accounts, including disabled ones (FR-008). Available only in this case context |
| `GET /cases/{caseId}/custodians` | V | | `LegalHoldCustodian[]` |
| `POST /cases/{caseId}/custodians` | M, open | `{uid, holdType?}` | `LegalHoldCustodian` (201, or 200 if it already existed). The hold is active when the response is returned (FR-013) |
| `PATCH /cases/{caseId}/custodians/{uid}` | M, open | `{holdType}` | `LegalHoldCustodian` |
| `DELETE /cases/{caseId}/custodians/{uid}` | M, open | | `[]` |

`LegalHoldCustodian`: `{id, uid, displayName, enabled, holdType, addedBy, addedAt, noticeSentAt, noticeEmailStatus, acknowledgedAt, nextReminderAt}`

## Hold notices (custodian-facing)

| Method & path | Role | Response |
|---|---|---|
| `GET /notices/{custodianId}` | the custodian only | `{caseName, matterNumber, noticeText, sentAt, acknowledgedAt}`. `404` for anyone else, for silent holds and for closed cases |
| `POST /notices/{custodianId}/acknowledge` | the custodian only | `{acknowledgedAt}`. Idempotent. `404` for anyone else, and nothing is recorded (US1-4) |

## Searches and results

| Method & path | Role | Body / query | Response |
|---|---|---|---|
| `GET /sources` | eDiscovery manager, admin or any case member | | `{id, name, properties: {name, title, type, searchable, selectable, detailOnly, indexed}[]}[]` from the provider registry |
| `GET /cases/{caseId}/searches` | V | | `LegalHoldSearch[]` |
| `POST /cases/{caseId}/searches` | M, open | `{name, scope: {all:true}\|{custodians:[uid]}, sources:[id], filter?: Filter}` | `LegalHoldSearch` (`status: queued`) |
| `GET /cases/{caseId}/searches/{searchId}` | V | | `LegalHoldSearch` incl. `custodians: {uid, status, reason, itemCount}[]` |
| `POST /cases/{caseId}/searches/{searchId}/rerun` | M, open | | `LegalHoldSearch` |
| `DELETE /cases/{caseId}/searches/{searchId}` | M, open | | `[]` |
| `GET /cases/{caseId}/searches/{searchId}/results` | V | `?custodian=&tag=&limit=100&cursor=` | `{items: {itemRef, custodian, source, itemId, title, properties, tags[]}[], nextCursor}` |

### Filter grammar

```json
{ "op": "and" | "or" | "not", "operands": [ Filter, ... ] }
{ "op": "eq" | "gt" | "gte" | "lt" | "lte" | "like" | "in", "property": "<name>", "value": <scalar|array> }
```

- `property` must be `searchable` in **every** selected source that is used with it. Otherwise the server returns `400` with `field: "filter"`.
- Values are type-checked against `SearchPropertyType`. `DateTime` values use ISO 8601. `like` is a case-insensitive "contains" match (the server adds wildcards and escapes user input).
- The tree is converted to `OCP\Files\Search\ISearchOperator`. Depth is ≤ 8 and there are ≤ 50 leaves.

## Items and review tags

| Method & path | Role | Body | Response |
|---|---|---|---|
| `GET /cases/{caseId}/items/{itemRef}` | M, open, custodian check (FR-025) | `itemRef` URL-encoded | `{itemRef, custodian, source, title, state: "current"\|"preserved_deleted", properties, metadataErrors, versions?: {id, mtime, size, preserved: bool}[], sharing?, tags[], previewUrl?}` |
| `GET /cases/{caseId}/tags` | V | | `{key, label, builtIn}[]` |
| `POST /cases/{caseId}/tags` | M, open | `{name}` | tag |
| `PUT /cases/{caseId}/items/{itemRef}/tags/{tag}` | M, open, custodian check | | `{tags[]}` |
| `DELETE /cases/{caseId}/items/{itemRef}/tags/{tag}` | M, open, custodian check | | `{tags[]}` |

An item reference that is malformed returns `400`. One that names a non-custodian, is not found, or does not belong to the named custodian returns `404`; a non-custodian attempt is also logged as `item.access_refused` (US4-3, US4-4).

## Exports

| Method & path | Role | Body | Response |
|---|---|---|---|
| `GET /cases/{caseId}/exports` | V | | `LegalHoldExport[]` (not expired) |
| `POST /cases/{caseId}/exports` | M, open | `{searchId, tag?}` **or** `{references: string}` (newline-separated, ≤ 50 000 non-empty lines; `413`/`400` beyond that, US5-3) | `LegalHoldExport` (`queued`) |
| `GET /cases/{caseId}/exports/{exportId}` | V | | `LegalHoldExport` incl. `rejects: {line, input, reason}[]` (first 1 000) and `deliveries[]` |
| `DELETE /cases/{caseId}/exports/{exportId}` | M | | `[]` |

`LegalHoldExport`: `{id, origin, searchId, tagFilter, status, itemCount, rejectedCount, archiveSize, archiveSha256, createdBy, createdAt, expiresAt, deliveries: LegalHoldDelivery[]}`

## Destinations and deliveries

| Method & path | Role | Body | Response |
|---|---|---|---|
| `GET /cases/{caseId}/destinations` | V | | `LegalHoldDestination[]` |
| `POST /cases/{caseId}/destinations` | M, open | `{type, name, endpoint, options, username?\|accessKey?, secret, onPremises}` | `LegalHoldDestination` |
| `PUT /cases/{caseId}/destinations/{id}` | M, open | same fields; `secret` omitted ⇒ keep, present ⇒ replace | `LegalHoldDestination` |
| `DELETE /cases/{caseId}/destinations/{id}` | M, open | | `[]` |
| `POST /cases/{caseId}/destinations/{id}/test` | M, open | | `{allowed: true, statusCode, response}` (`response` ≤ 4096 bytes, plain text) **or** `{allowed: false, reason: "address_not_allowed"\|"scheme_not_allowed"\|"redirect_not_allowed"}` with no remote content (US6-3) |
| `POST /cases/{caseId}/exports/{exportId}/deliveries` | M, open | `{destinationId}` | `LegalHoldDelivery` (`queued`) |

`LegalHoldDestination`: `{id, type, name, endpoint, options, username, accessKey, hasSecret: true, onPremises, onPremisesEffective: bool, createdBy, createdAt, updatedAt}`. It **never** includes `secret`.

`LegalHoldDelivery`: `{id, destinationId, status, attempts, firstAttemptAt, lastAttemptAt, lastStatusCode, lastResponse}`

## Case log

| Method & path | Role | Query | Response |
|---|---|---|---|
| `GET /cases/{caseId}/log` | V | `?limit=200&cursor=` | `{entries: {id, actor, actorDisplayName, action, subject, createdAt}[], nextCursor}` |

No write endpoints exist (append-only, FR-036).

## Non-OCS routes (`appinfo/routes.php` / `#[FrontpageRoute]`)

| Method & path | Role | Purpose |
|---|---|---|
| `GET /apps/legal_hold/` (+ client-side routes) | logged-in. The navigation entry appears only for admins, eDiscovery managers and case-team members | SPA (`TemplateResponse`) |
| `GET /apps/legal_hold/notices/{custodianId}` | logged-in; content only for the custodian | Acknowledgement page linked from email |
| `GET /apps/legal_hold/cases/{caseId}/items/{itemRef}/download` | M, open, custodian check | Streams the original (`StreamResponse`, `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff`). Logs `item.downloaded` |
| `GET /apps/legal_hold/cases/{caseId}/items/{itemRef}/preview` | M, open, custodian check | Preview (live files only) |
| `GET /apps/legal_hold/cases/{caseId}/exports/{exportId}/download` | V, not expired | Streams the ZIP. Logs `export.downloaded` |

## Admin settings API (instance admins only — no `#[NoAdminRequired]`, no delegation)

| Method & path | Body | Response |
|---|---|---|
| `GET /admin/settings` | | config keys from [data-model.md](../data-model.md#admin-configuration-iappconfig-app-legal_hold-declared-in-a-config-lexicon) |
| `PUT /admin/settings` | any subset of keys | updated config. Allow-list hosts are validated as hostnames, with no wildcards, IPs or ports |
| `GET /admin/preservation-usage` | `?limit&offset` | `{uid, displayName, heldSince, releasedAt, bytes, copies}[]` |
