# Contract: OCS API and pages of `legal_hold`

Base: `/ocs/v2.php/apps/legal_hold/api/v1`. All endpoints require a signed-in user and the usual OCS/CSRF rules. JSON in and out. The generated `apps/legal_hold/openapi.json` is the machine-readable form; this document fixes behaviour and authorisation.

## Roles

| Role | Meaning |
|---|---|
| **manager** | instance admin, or member of a group holding the delegated *Legal hold & eDiscovery* section |
| **owner** | `owner_uid` of the case |
| **member** | on the case team |
| **team** | owner or member |
| **admin** | instance admin (whether or not on the team) |
| **self** | the custodian the notice belongs to |

## Rules that apply to every endpoint

1. Each endpoint declares one access rule (table below). An endpoint without a declared rule is refused.
2. The rule is evaluated for the `caseId` in the path **before** anything is loaded or changed.
3. A requester with no role on the case gets `404` with the fixed message `Not found` — the same response as for a case ID that does not exist. This includes managers who are not on the team.
4. A requester with a role that does not allow the action gets `403`.
5. Any other ID in the path (custodian, search, export, destination, delivery, tag) is looked up together with the `caseId`; a mismatch is `404`.
6. **Open only**: the action is refused with `403` on a closed case.
7. No response ever contains destination credentials.

## Access matrix

| Rule | Who | Open only |
|---|---|---|
| `CREATE_CASE` | manager | – |
| `VIEW_CASE` | team, admin | no |
| `VIEW_LOG` | team, admin | no |
| `MANAGE_TEAM` | owner, admin | yes |
| `CLOSE` | owner, admin | yes |
| `HAND_OVER` | owner, admin | yes |
| `DELETE` | owner, admin | must be **closed** |
| `VIEW_CUSTODIANS` | team, admin | no |
| `MANAGE_CUSTODIANS` | team | yes |
| `VIEW_RESULTS` | team | no |
| `SEARCH` | team | yes |
| `ITEM` (view, preview, download, tag) | team + item access | yes |
| `VIEW_TAGS` | team | no |
| `MANAGE_TAGS` | team | yes |
| `VIEW_EXPORTS`, `DOWNLOAD_EXPORT` | team | no (until expiry) |
| `EXPORT` | team | yes |
| `VIEW_DESTINATIONS` | team | no |
| `MANAGE_DESTINATIONS`, `TEST`, `DELIVER` | team | yes |

An instance admin who is not on the team has only the rows that name *admin* (FR-008).

**Item access** (in addition to `ITEM`, and for every reference in an export): the reference must parse, and the account it names must currently be a custodian of this case. Otherwise `404 Not found`, identical to an item that does not exist; the attempt is written to the case log.

## Cases

| Method and path | Rule | Notes |
|---|---|---|
| `GET /cases` | signed in | own cases; admins: all. Never an error for non-managers — an empty list |
| `POST /cases` | `CREATE_CASE` | `name`, `matterNumber`, `description?`, `defaultHoldType?` → case; creator becomes owner |
| `GET /cases/{caseId}` | `VIEW_CASE` | includes `myRole` and what the requester may do |
| `PUT /cases/{caseId}` | `MANAGE_TEAM` | name, matter number, description, default hold type, notice text |
| `POST /cases/{caseId}/close` | `CLOSE` | ends all holds of this case |
| `POST /cases/{caseId}/handover` | `HAND_OVER` | `newOwner` must be a manager; else `400` |
| `DELETE /cases/{caseId}` | `DELETE` | password confirmation required |
| `GET /cases/{caseId}/members` | `VIEW_CASE` | |
| `POST /cases/{caseId}/members` | `MANAGE_TEAM` | `userId`; refused (`400`) if that account has a silent hold in this case |
| `DELETE /cases/{caseId}/members/{userId}` | `MANAGE_TEAM` | |
| `GET /cases/{caseId}/log` | `VIEW_LOG` | paged (`cursor`, `limit ≤ 500`); no write or delete endpoint exists |

## Custodians

| Method and path | Rule | Notes |
|---|---|---|
| `GET /cases/{caseId}/custodian-picker?search=` | `MANAGE_CUSTODIANS` | matches display name, email, user ID; includes disabled accounts; ≥ 2 characters, ≤ 25 results; returns user ID, display name, email, `disabled`, `isAdmin` |
| `GET /cases/{caseId}/custodians` | `VIEW_CUSTODIANS` | hold type, start, notice state, acknowledgement; ended holds flagged |
| `POST /cases/{caseId}/custodians` | `MANAGE_CUSTODIANS` | `userId`, `holdType?`. The hold is in effect when the response is sent. Response carries `warnings` (e.g. `custodian_is_admin`). `400` for a silent hold on a team member |
| `PUT /cases/{caseId}/custodians/{custodianId}` | `MANAGE_CUSTODIANS` | change `holdType` |
| `DELETE /cases/{caseId}/custodians/{custodianId}` | `MANAGE_CUSTODIANS` | ends this case's hold only |

The picker deliberately returns nothing about whether an account is held elsewhere.

## Notices (custodian side)

| Method and path | Rule | Notes |
|---|---|---|
| `GET /notices` | signed in | the requester's own **notified, active** holds: case name, matter number, notice text, this case's hold date, acknowledgement. Silent holds never appear |
| `POST /notices/{noticeId}/acknowledge` | self | `404` for anyone else, for silent or ended holds |

## Search and result sets

| Method and path | Rule | Notes |
|---|---|---|
| `GET /cases/{caseId}/sources` | `SEARCH` | installed sources with their searchable and selectable properties and types |
| `GET /cases/{caseId}/searches` | `VIEW_RESULTS` | status, counts, per-custodian completeness |
| `POST /cases/{caseId}/searches` | `SEARCH` | `name`, `scope` (`"all"` or user IDs), `filters` (per source). `400` if a user ID is not a current custodian, a source is unknown, or a filter uses a property/operator the source does not offer. Nothing is searched in that case |
| `GET /cases/{caseId}/searches/{searchId}` | `VIEW_RESULTS` | |
| `GET /cases/{caseId}/searches/{searchId}/rows?custodian=&tag=&cursor=&limit=` | `VIEW_RESULTS` | rows with item reference, custodian, source, properties, this case's tags; `limit ≤ 500` |
| `POST /cases/{caseId}/searches/{searchId}/rerun` | `SEARCH` | |
| `DELETE /cases/{caseId}/searches/{searchId}` | `SEARCH` | tags stay |

**Filter tree** (per source): `{ "op": "and"|"or"|"not", "args": [ … ] }` or `{ "field": "<property>", "cmp": "eq"|"like"|"gt"|"gte"|"lt"|"lte"|"in", "value": … }`. Depth ≤ 5, ≤ 50 comparisons. `null` = everything from that source.

## Items

`ref` is the item reference, sent as query or body parameter.

| Method and path | Rule | Notes |
|---|---|---|
| `GET /cases/{caseId}/item?ref=` | `ITEM` | properties, property errors, versions (files), sharing status, tags of this case, `state`: `live` \| `preserved` \| `unavailable`. Logged as `item.opened` |
| `GET /cases/{caseId}/item/preview?ref=&x=&y=` | `ITEM` | server-rendered image only; `404` if none |
| `GET /cases/{caseId}/item/download?ref=&version=` | `ITEM` | attachment, `application/octet-stream`, `nosniff`. Logged as `item.downloaded` |
| `PUT /cases/{caseId}/item/tags` | `ITEM` | `ref`, `tagId` |
| `DELETE /cases/{caseId}/item/tags?ref=&tagId=` | `ITEM` | |
| `GET /cases/{caseId}/tags` | `VIEW_TAGS` | |
| `POST /cases/{caseId}/tags` | `MANAGE_TAGS` | custom tag `name` (≤ 64, unique in case) |

Item endpoints are rate-limited per user.

## Exports

| Method and path | Rule | Notes |
|---|---|---|
| `GET /cases/{caseId}/exports` | `VIEW_EXPORTS` | status, counts, expiry, deliveries |
| `POST /cases/{caseId}/exports` | `EXPORT` | either `searchId` (+ `tagId?`) or `refs` (array or newline-separated text, ≤ 50,000 → else `400`) |
| `GET /cases/{caseId}/exports/{exportId}` | `VIEW_EXPORTS` | includes omitted references with reasons (paged) |
| `GET /cases/{caseId}/exports/{exportId}/download` | `DOWNLOAD_EXPORT` | `404` once expired. Logged |

Format of the archive: [export-format.md](./export-format.md).

## Destinations and deliveries

| Method and path | Rule | Notes |
|---|---|---|
| `GET /cases/{caseId}/destinations` | `VIEW_DESTINATIONS` | type, name, endpoint, options, `onPremises`, `hasCredentials` |
| `POST /cases/{caseId}/destinations` | `MANAGE_DESTINATIONS` | `type`, `name`, `endpoint`, `options`, `onPremises`, `credentials`. Password confirmation |
| `PUT /cases/{caseId}/destinations/{destinationId}` | `MANAGE_DESTINATIONS` | `credentials` mandatory when `endpoint`, `type` or `onPremises` changes |
| `DELETE /cases/{caseId}/destinations/{destinationId}` | `MANAGE_DESTINATIONS` | |
| `POST /cases/{caseId}/destinations/{destinationId}/test` | `TEST` | → `{ allowed, status, message }`; `message` ≤ 4 KB plain text. Rate-limited |
| `POST /cases/{caseId}/exports/{exportId}/deliveries` | `DELIVER` | `destinationId` (same case) |
| `GET /cases/{caseId}/exports/{exportId}/deliveries` | `VIEW_EXPORTS` | status, attempts, last status, last response |

**Endpoint rules** (save, test, every delivery attempt, every redirect hop):
- `https` only; no user name or password in the address.
- A host that resolves to a public address is allowed.
- A host that resolves to a loopback, private, link-local or otherwise internal address is allowed only when the destination is marked on-premises **and** the host is on the admin-approved list. Otherwise `400` with `endpoint_not_approved`; no request is sent.
- At most 5 redirects; credentials go only to the configured host or an approved host.

## Administration (instance admins only)

| Method and path | Notes |
|---|---|
| `GET /admin/settings`, `PUT /admin/settings` | default hold type, notice template, reminder intervals, export retention |
| `GET /admin/onprem-hosts`, `POST /admin/onprem-hosts`, `DELETE /admin/onprem-hosts/{id}` | `host` or `host:port`; password confirmation |
| `GET /admin/preservation-usage` | bytes and copy count per held account |
| `POST /admin/disable` | `confirm: true`; password confirmation; disables the app without deleting preserved copies |

These methods carry no `NoAdminRequired`, so core refuses everyone else, including delegated managers.

## Pages

| Route | Who | Purpose |
|---|---|---|
| `/apps/legal_hold/` and `/apps/legal_hold/cases/{caseId}` | signed in | single-page app; data comes from the API above |
| `/apps/legal_hold/cases/{caseId}/items/{itemRef}` | signed in | item viewer; `itemRef` matches `.+`; the page itself reveals nothing, the API decides |
| `/apps/legal_hold/notices/{noticeId}` | signed in | notice and acknowledge button |

## Errors

| Status | When |
|---|---|
| `400` | validation (`message` names the field or a fixed code such as `endpoint_not_approved`, `too_many_references`, `credentials_required`) |
| `403` | role does not allow the action; case closed |
| `404` | no access, unknown ID, refused or unknown item reference — always the same body |
| `429` | rate limit |
