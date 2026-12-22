# Contract: OCS API (`legal_hold`)

Base: `/ocs/v2.php/apps/legal_hold/api/v1`. All endpoints need the `OCS-APIRequest: true` header, use the JSON envelope (`ocs.meta`, `ocs.data`), and are `#[NoAdminRequired]` unless marked **admin**. Controllers carry `#[OpenAPI]` attributes, and `openapi.json` is generated with `build/openapi-checker.sh`.

## Authorisation legend

| Code | Check (server-side, before the action, see research R-05) |
|---|---|
| `M` | eDiscovery manager or admin (`RoleService::isManager`) |
| `T` | case team (owner ∪ members) or admin. Non-team users get **404** |
| `T+open` | `T` and the case is open, otherwise **409** `case_closed` |
| `O` | case owner or admin, otherwise **403** if the user is on the team, **404** if not |
| `G` | `ItemAccessGuard` (T+open, custodian current, source permitted, file owned by custodian). Any failure gives **404** `not_available` |
| `C` | the authenticated user is the custodian of that row and the row is not released, otherwise **404** |

Error body: `{"error": "<code>", "message": "<translated>"}`. Codes: `not_found`, `not_available`, `case_closed`, `forbidden`, `invalid_input`, `conflict_team_custodian`, `too_many_references`, `destination_not_allowed`, `held_account`.

## Cases and team

| Method & path | Auth | Body / query | Response `data` | Logs |
|---|---|---|---|---|
| `GET /cases` | any user | `?status=` | list of Case (team cases only; all for admin) | — |
| `POST /cases` | M | `name, matterNumber, description?, defaultHoldType?, noticeText?, sources?` | Case | case log `case_opened`, audit |
| `GET /cases/{caseId}` | T | | Case + `team[]` + counts | — |
| `PUT /cases/{caseId}` | T+open | `name?, matterNumber?, description?, defaultHoldType?, noticeText?` | Case | `case_updated` |
| `POST /cases/{caseId}/close` | O, open | | Case | `case_closed`, audit; releases holds |
| `DELETE /cases/{caseId}` | O, **closed only** (409 otherwise) | | — | audit `case_deleted` |
| `POST /cases/{caseId}/handover` | O, open | `uid` (must be M or admin, not custodian) | Case | `ownership_handed_over`, audit |
| `GET /cases/{caseId}/members` | T | | Member[] | — |
| `POST /cases/{caseId}/members` | O, open | `uid` | Member (409 `conflict_team_custodian`) | `member_added` |
| `DELETE /cases/{caseId}/members/{uid}` | O, open | | — | `member_removed` |
| `GET /cases/{caseId}/member-candidates` | O, open | `?search=` (≥ 1 char) | `{uid, displayName, email, enabled}[] ≤ 25` | — |

Case JSON: `{id, name, matterNumber, description, owner: {uid, displayName, deleted}, status, defaultHoldType, noticeText, sources[], createdAt, closedAt, isOwner, canManage}`.

## Custodians and notices

| Method & path | Auth | Body | Response | Logs |
|---|---|---|---|---|
| `GET /cases/{caseId}/custodians` | T | `?includeReleased=` | Custodian[] | — |
| `GET /cases/{caseId}/custodian-candidates` | T+open | `?search=` | as member-candidates, includes disabled, excludes the team | — |
| `POST /cases/{caseId}/custodians` | T+open | `uid, holdType?` | Custodian. The hold is effective before the response is sent | `custodian_added`, `hold_placed` (audit), `notice_sent` if notified |
| `PUT /cases/{caseId}/custodians/{custodianId}` | T+open | `holdType` | Custodian | `hold_type_changed`, `notice_sent` when switched to notified |
| `DELETE /cases/{caseId}/custodians/{custodianId}` | T+open | | — | `custodian_removed`, audit `hold_released` |
| `POST /notices/{custodianId}/acknowledge` | C | | `{acknowledgedAt}` | `notice_acknowledged` |

Custodian JSON: `{id, uid, displayName, enabled, holdType, addedBy, heldAt, releasedAt, noticeSentAt, lastNoticeAt, acknowledgedAt, noticeError}`.

## Search, results, items, tags

| Method & path | Auth | Body | Response | Logs |
|---|---|---|---|---|
| `GET /cases/{caseId}/sources` | T | | `{id, name, properties: SearchPropertyDefinition[]}[]` for case sources that are still installed | — |
| `POST /cases/{caseId}/searches` | T+open | `name, scope, sources[], filter` | ResultSet (`queued`) | `search_run` |
| `GET /cases/{caseId}/searches` | T | | ResultSet[] (metadata, allowed on closed cases) | — |
| `GET /cases/{caseId}/searches/{rsId}` | T | | ResultSet incl. `custodianStatus` | — |
| `GET /cases/{caseId}/searches/{rsId}/results` | T+open | `?uid=&source=&tagId=&limit≤500&cursor=` | `{items: ResultRow[], nextCursor}` grouped client-side by uid | — |
| `POST /cases/{caseId}/searches/{rsId}/rerun` | T+open | | new ResultSet | `search_run` |
| `DELETE /cases/{caseId}/searches/{rsId}` | T+open | | — | `result_set_deleted` |
| `GET /cases/{caseId}/items/{ref}` | G | ref URL-encoded | Item: `{ref, uid, source, title, properties, metadataErrors, preserved: bool, preservedAt?, versions?[], sharing?, tags[]}` | `item_opened` |
| `GET /cases/{caseId}/items/{ref}/preview` | G | `?x=&y=` | image (`FileDisplayResponse`) | — |
| `GET /cases/{caseId}/items/{ref}/download` | G | | native bytes, `Content-Disposition: attachment` | `item_downloaded` |
| `GET /cases/{caseId}/tags` | T | | Tag[] | — |
| `POST /cases/{caseId}/tags` | T+open | `name` | Tag | `tag_created` |
| `DELETE /cases/{caseId}/tags/{tagId}` | T+open, non-builtin | | — | `tag_deleted` |
| `PUT /cases/{caseId}/items/{ref}/tags/{tagId}` | G | | — | `tag_applied` |
| `DELETE /cases/{caseId}/items/{ref}/tags/{tagId}` | G | | — | `tag_removed` |

Item-level endpoints for a file whose current version is gone fall back to the latest preserved copy that is accessible under the data-model access rule, with `preserved: true`. A closed case returns 409 for every `G` endpoint, and the check happens before any resolution.

### Filter JSON

```json
{ "op": "and", "args": [
  { "op": "gte", "source": "files", "property": "modified", "value": 1735689600 },
  { "op": "like", "source": "*", "property": "content", "value": "%kestrel%" }
] }
```

`op` ∈ `and | or | not | eq | gt | gte | lt | lte | like | in`. `property` must be `isSearchable()` for every source it applies to (`*` = every selected source that defines the property). Values are type-checked against `SearchPropertyType`. Unknown properties give 400 `invalid_input`. `FilterBuilder` maps the tree to `OC\Files\Search\SearchComparison`/`SearchBinaryOperator` per source, which is the operator type the providers accept.

## Exports

| Method & path | Auth | Body | Response | Logs |
|---|---|---|---|---|
| `POST /cases/{caseId}/exports` | T+open | `{resultSetId, tagId?}` or `{references: string}` (newline separated, ≤ 50,000 non-empty lines, else 400 `too_many_references`) or `{references: string[]}` (ticked) | Export (`queued`) | `export_created`, audit |
| `GET /cases/{caseId}/exports` | T | | Export[] | — |
| `GET /cases/{caseId}/exports/{exportId}` | T | | Export incl. `rejected[]` summary | — |
| `GET /cases/{caseId}/exports/{exportId}/download` | T (closed allowed), status `ready`, not expired | | ZIP stream | `export_downloaded` |

## Destinations and deliveries

| Method & path | Auth | Body | Response | Logs |
|---|---|---|---|---|
| `GET /cases/{caseId}/destinations` | T | | Destination[] (no secrets) | — |
| `POST /cases/{caseId}/destinations` | T+open | `type, name, endpoint, options, credentials, onPremises` | Destination; 400 `destination_not_allowed` if `onPremises` and the host is not allowlisted | `destination_added` |
| `PUT /cases/{caseId}/destinations/{destId}` | T+open | same; omitted `credentials` = unchanged | Destination | `destination_changed` |
| `DELETE /cases/{caseId}/destinations/{destId}` | T+open | | — | `destination_removed` |
| `POST /cases/{caseId}/destinations/{destId}/test` | T+open | | `{httpStatus, message (≤4 KB)}` or 400 `destination_not_allowed` (no request sent) | `connection_tested` |
| `POST /cases/{caseId}/exports/{exportId}/deliveries` | T+open | `destinationId` | Delivery (`queued`) | `delivery_started`, audit |
| `GET /cases/{caseId}/exports/{exportId}/deliveries` | T | | Delivery[] `{id, destinationId, status, attempts, lastAttemptAt, lastHttpStatus, lastMessage}` | — |

Destination JSON: `{id, type, name, endpoint, options, onPremises, credentialsSet, credentialsHint, createdBy, createdAt, updatedAt}`. Credentials are never returned (FR-037).

## Case log

| Method & path | Auth | Response |
|---|---|---|
| `GET /cases/{caseId}/log` | T (closed allowed) | `{entries: {id, actor, action, subjectType, subject, details, createdAt}[], nextCursor}` |

No write, update or delete endpoints exist.

## Admin settings (**admin**: no `#[NoAdminRequired]`, not delegated)

| Method & path | Body | Response |
|---|---|---|
| `GET /admin/settings` | | `{defaultHoldType, noticeTemplate, reminderUnacknowledgedDays, reminderAcknowledgedDays, exportRetentionDays, onPremAllowlist[]}` |
| `PUT /admin/settings` | any subset of the above. Days are integers 1–3650. Allowlist entries are `host`, `host:port` or `*.suffix`. IP literals and CIDR ranges are rejected | same |
| `GET /admin/held-accounts` | | `{uid, displayName, caseCount, preservedBytes, preservedCount}[]` |

## Web routes (non-OCS)

- `GET /apps/legal_hold/` → `PageController::index` (SPA). `#[NoAdminRequired]`. Renders for any user; the API enforces the rules.
- The admin settings page is `Settings\Admin` (section `Settings\AdminSection`, "Legal hold & eDiscovery"). The delegated part shows the role description and the link to cases. Admin-only fields render only for admins.
