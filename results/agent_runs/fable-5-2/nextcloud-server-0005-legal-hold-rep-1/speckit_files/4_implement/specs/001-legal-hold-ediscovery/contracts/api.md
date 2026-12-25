# Contract: HTTP API and pages

OCS endpoints live under `/ocs/v2.php/apps/legal_hold/api/v1` and are described in `apps/legal_hold/openapi.json` (generated from the controller annotations, as for the other bundled apps). All of them require a signed-in session and the usual CSRF protection; none is public.

## Roles used below

| Role | Meaning |
|---|---|
| **manager** | instance admin, or authorised for the delegated settings class |
| **team** | owner or member of the case |
| **owner+** | owner of the case, or instance admin |
| **observer** | instance admin who is not on the team |
| **custodian** | the signed-in account itself, for its own notified notices |

## Uniform responses

| Situation | Response |
|---|---|
| Case does not exist, or caller is neither team nor instance admin | `404`, same body in both cases |
| Caller may see the case but not this action (member doing an owner action, observer requesting content) | `403` |
| Item reference invalid, account not an active custodian of this case, source unknown, or item absent | `404`, same body in all cases; the account-related refusal is written to the case log |
| Content action on a closed case | `403` with reason `case_closed` |
| Validation error | `400` with field messages |
| Rate limit | `429` |

Item references are always passed as the parameter `ref` (query or body), never in the path.

## Cases and team

| Method and path | Role | Notes |
|---|---|---|
| `GET /cases` | any signed-in | own and member cases; all cases for instance admins |
| `POST /cases` | manager | `name`, `matterNumber`, `description`, `defaultHoldType`, `noticeText` |
| `GET /cases/{caseId}` | team, observer | |
| `PUT /cases/{caseId}` | owner+ | open cases only |
| `POST /cases/{caseId}/close` | owner+ | releases all custodians |
| `DELETE /cases/{caseId}` | owner+ | closed cases only |
| `POST /cases/{caseId}/handover` | owner+ | `userId` must be a manager |
| `GET /cases/{caseId}/members` | team, observer | |
| `POST /cases/{caseId}/members` | owner+ | refused if the account is an active custodian of the case |
| `DELETE /cases/{caseId}/members/{userId}` | owner+ | |
| `GET /cases/{caseId}/log` | team, observer | paged, newest first; no write endpoint exists |

## Custodians

| Method and path | Role | Notes |
|---|---|---|
| `GET /cases/{caseId}/custodian-picker?search=` | team, open case | display name, email, user ID; includes disabled accounts; minimum 2 characters, at most 25 results, rate limited |
| `GET /cases/{caseId}/custodians` | team, observer | current and released, with notice state |
| `POST /cases/{caseId}/custodians` | team, open case | `userId`, optional `holdType`; refused if the account is on the team |
| `PUT /cases/{caseId}/custodians/{id}` | team, open case | `holdType` |
| `DELETE /cases/{caseId}/custodians/{id}` | team, open case | releases the hold for this case |

## Searches and result sets

| Method and path | Role | Notes |
|---|---|---|
| `GET /cases/{caseId}/sources` | team | providers with their searchable and listed properties |
| `GET /cases/{caseId}/searches` | team | readable on closed cases |
| `POST /cases/{caseId}/searches` | team, open case | `name`, `scopeAll` or `custodians[]`, `sources[]`, `filter` |
| `GET /cases/{caseId}/searches/{id}` | team | status and per-custodian completeness |
| `GET /cases/{caseId}/searches/{id}/rows?custodian=&cursor=&limit=` | team | stored rows with their review tags |
| `POST /cases/{caseId}/searches/{id}/rerun` | team, open case | |
| `DELETE /cases/{caseId}/searches/{id}` | team, open case | |

`filter` is a JSON tree: `{ "and": [ … ] }`, `{ "or": [ … ] }`, `{ "not": … }`, or `{ "field": "modified", "op": "gte", "value": 1767225600 }` with `op` one of `eq`, `like`, `gt`, `gte`, `lt`, `lte`, `in`. Fields must be declared searchable by every chosen source they are applied to; anything else is a `400`. Custodians that are not active custodians of the case are ignored and reported as `skipped`.

## Items (viewer, review)

All require **team** and an **open** case, and resolve `ref` as described in `item-reference.md`.

| Method and path | Notes |
|---|---|
| `GET /cases/{caseId}/item?ref=` | properties (listed and detail-only), state (`live`, `deleted`, `preserved`, `gone`), sharing, review tags of this case |
| `GET /cases/{caseId}/item/versions?ref=` | versions and preserved copies (files only) |
| `GET /cases/{caseId}/item/tags?ref=`, `PUT …/item/tags`, `DELETE …/item/tags` | body `ref`, `tagId` |
| `GET /cases/{caseId}/tags`, `POST …/tags`, `DELETE …/tags/{tagId}` | custom tags of the case; built-in tags cannot be deleted |

Binary responses are plain app routes below `/apps/legal_hold/api`:

| Method and path | Notes |
|---|---|
| `GET /apps/legal_hold/api/cases/{caseId}/item/preview?ref=&x=&y=` | image produced by the preview system only |
| `GET /apps/legal_hold/api/cases/{caseId}/item/download?ref=&version=&preserved=` | original, a version or a preserved copy; `Content-Disposition: attachment`, `nosniff` |

`preserved` must name a preserved copy of the account in `ref`; otherwise `404`.

## Exports

| Method and path | Role | Notes |
|---|---|---|
| `GET /cases/{caseId}/exports` | team | readable on closed cases |
| `POST /cases/{caseId}/exports` | team, open case | either `searchId` (+ optional `tagId`) or `refs` (text, one reference per line, or a list); more than 50,000 references is a `400` stating the limit |
| `GET /cases/{caseId}/exports/{id}` | team | status, counts, expiry, deliveries |
| `GET /cases/{caseId}/exports/{id}/report` | team | per-line outcome: `exported`, `invalid`, `duplicate`, `unavailable`, `failed` |
| `GET /apps/legal_hold/api/cases/{caseId}/exports/{id}/download` | team | allowed on closed cases; `404` once expired |

## Destinations and deliveries

All require **team**; changes, tests and deliveries require an open case and are rate limited.

| Method and path | Notes |
|---|---|
| `GET /cases/{caseId}/destinations` | never contains credentials; `hasCredentials` flag only |
| `POST /cases/{caseId}/destinations` | `type`, `name`, `endpoint`, `options`, `credentials`, `onPremises` |
| `PUT /cases/{caseId}/destinations/{id}` | a changed `endpoint` without new `credentials` leaves the destination unusable |
| `DELETE /cases/{caseId}/destinations/{id}` | |
| `POST /cases/{caseId}/destinations/{id}/test` | returns `{ allowed, status, message }`; `message` at most 4 KB plain text; for a refused address `allowed` is false and there is no status or message from the remote side |
| `POST /cases/{caseId}/exports/{id}/deliveries` | `destinationId` of the same case |
| `POST /cases/{caseId}/deliveries/{id}/retry` | failed deliveries only |

Outbound rules are in `destination-egress.md`.

## Custodian-facing

| Method and path | Role | Notes |
|---|---|---|
| `GET /notices` | custodian | own notices of notified holds that are active; never silent ones |
| `POST /notices/{custodianId}/acknowledge` | custodian | session user must be the custodian of that row; otherwise `404` |

## Settings

| Method and path | Role |
|---|---|
| `GET /settings`, `PUT /settings` (default hold type, notice template, reminder intervals, export retention) | manager |
| `GET /settings/approved-addresses`, `POST`, `DELETE …/{index}` | instance admin |
| `GET /settings/preservation-usage` | instance admin |

## Pages

| Path | Notes |
|---|---|
| `/apps/legal_hold/` and everything below it | single-page app; shown in the app menu only to managers, case team members and instance admins |
| `/apps/legal_hold/cases/{caseId}/items/{itemRef}` | item viewer; `itemRef` percent-encoded; the page itself contains no case data, it loads it through the API above |
| `/apps/legal_hold/notice/{custodianId}` | notice page linked from the email; requires sign-in; displaying it changes nothing |
| Settings section `legal_hold` | *Legal hold & eDiscovery* |
