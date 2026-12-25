# Contract: REST (OCS) API of the legal_hold app

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

Base path: `/ocs/v2.php/apps/legal_hold/api/v1`. All requests require an authenticated session with the OCS header `OCS-APIRequest: true`, as for other Nextcloud OCS APIs. Responses use the standard OCS envelope. Frontend pages are served under `/apps/legal_hold/`.

## Conventions

- Every endpoint calls `CaseAccessService` before any read or write (FR-007). A request for a case that does not exist, or that the user cannot access, returns the same `404` with the same body, so existence is never revealed.
- Roles used below: **Admin** is an instance admin or a member of the delegated legal section. **Owner** is the case owner. **Member** includes the owner, members and guests on the case. Admins see every case (FR-006).
- Writes that change holds, custodians, exports or destinations write a case log entry in the same transaction (FR-042).
- Credentials are write-only: they are accepted on create and update and are never returned.
- Item references are `<source>:<custodian uid>:<item ID>` (FR-024). They appear in URLs URL-encoded.

## Cases

| Method | Path | Role | Purpose | Notes |
|--------|------|------|---------|-------|
| GET | `/cases` | Any user | List cases the user owns or is a member of; admins get all (FR-006) | Query: `status`, `limit`, `offset` |
| POST | `/cases` | Admin | Open a case (FR-002) | Body: `name`, `matterNumber`, `description`, `defaultHoldType`. Returns `403` for users who are neither admin nor in the legal section (US2 scenario 2) |
| GET | `/cases/{caseId}` | Member | Case details | |
| PUT | `/cases/{caseId}` | Member | Update name, matter number, description | Not allowed when closed (read-only) |
| POST | `/cases/{caseId}/close` | Owner | Close the case, release holds (FR-017) | Cancels running searches and exports, marks them `cancelled` |
| DELETE | `/cases/{caseId}` | Owner | Delete a closed case | `409` if the case is still open |
| POST | `/cases/{caseId}/handover` | Owner | Hand over to another eDiscovery manager (FR-005) | Body: `uid`. Previous owner keeps membership if still on the team |

## Members

| Method | Path | Role | Purpose |
|--------|------|------|---------|
| GET | `/cases/{caseId}/members` | Member | List members and owner |
| POST | `/cases/{caseId}/members` | Owner | Add any account, including guests (FR-003). Body: `uid` |
| DELETE | `/cases/{caseId}/members/{uid}` | Owner | Remove a member (logged) |

Members may do everything the owner can do except manage members, close, delete or hand over (FR-004). The owner is refused for these endpoints from members (`403` only after the case access check has passed).

## Custodians and holds

| Method | Path | Role | Purpose | Notes |
|--------|------|------|---------|-------|
| GET | `/users/search?query=` | Member | Search accounts by display name, email or user ID (FR-008) | Includes disabled accounts |
| GET | `/cases/{caseId}/custodians` | Member | List custodians with hold type and notice state | |
| POST | `/cases/{caseId}/custodians` | Member | Add custodians (FR-010) | Body: `uids[]`, `holdType` (`notified`/`silent`, default case default). Notified custodians get a notice job queued immediately |
| PATCH | `/cases/{caseId}/custodians/{uid}` | Member | Change hold type (FR-009) | Changing to `notified` sends the notice; changing to `silent` writes the log only |
| DELETE | `/cases/{caseId}/custodians/{uid}` | Member | Remove custodian from case; releases the hold if no other open case holds them (FR-017) | |
| POST | `/cases/{caseId}/custodians/{uid}/acknowledge` | The custodian | Acknowledge a notice (FR-011). Only valid for notified custodians of this case | The custodian is the actor; logged |

The acknowledgement endpoint is the target of the Acknowledge action in the notice (see [notifications.md](./notifications.md)). It checks that the caller is the custodian before recording anything.

## Searches and result sets

| Method | Path | Role | Purpose | Notes |
|--------|------|------|---------|-------|
| POST | `/cases/{caseId}/searches` | Member | Create and run a search (FR-019, FR-020) | Body: `scope` (`all`/`selected`), `scopeUids[]`, `sources[]`, `filters`. `400` for a custodian not on the case (US3 scenario 5). Returns the result set id; work is queued |
| GET | `/cases/{caseId}/result-sets` | Member | List result sets with status | |
| GET | `/cases/{caseId}/result-sets/{resultSetId}` | Member | Result set with per-custodian incomplete status and reasons (FR-021) | |
| GET | `/cases/{caseId}/result-sets/{resultSetId}/items` | Member | Paged result rows, grouped by custodian (FR-022) | Query: `uid`, `source`, `tag`, `limit`, `offset` |
| POST | `/cases/{caseId}/result-sets/{resultSetId}/rerun` | Member | Re-run; replaces result rows (FR-023) | |
| DELETE | `/cases/{caseId}/result-sets/{resultSetId}` | Member | Delete result set and its rows only (FR-023) | Never deletes items, holds, tags or exports |

## Items and review

| Method | Path | Role | Purpose | Notes |
|--------|------|------|---------|-------|
| GET | `/cases/{caseId}/items/{itemRef}` | Member | Item viewer data: preview link, properties, versions, current sharing, tags (FR-025) | Refused unless the custodian of `itemRef` is on this case. Shows current state; `state: deleted` with the preserved copy when deleted (FR-026) |
| GET | `/cases/{caseId}/items/{itemRef}/download` | Member | Download original (FR-027) | Logged as "item downloaded" |
| GET | `/cases/{caseId}/tags` | Member | List case tags (built-in and custom) | |
| POST | `/cases/{caseId}/tags` | Member | Create a custom tag | |
| PUT | `/cases/{caseId}/items/{itemRef}/tag` | Member | Set the current review tag (FR-028) | Body: `tag`. Latest write wins; logged |
| DELETE | `/cases/{caseId}/items/{itemRef}/tag` | Member | Remove the current tag | Logged |

Opening an item, downloading it and changing its tag each write a case log entry (FR-042).

## Exports

| Method | Path | Role | Purpose | Notes |
|--------|------|------|---------|-------|
| POST | `/cases/{caseId}/exports` | Member | Create an export from a result set (FR-030) | Body: `resultSetId`, optional `tag`. Queued |
| POST | `/cases/{caseId}/exports/references` | Member | Export selected references (FR-031) | Body: `references` (text, one per line, up to 50,000). `413` with a clear message above the limit (US5 scenario 3). Blank lines ignored, duplicates once, unknown references listed as not found |
| GET | `/cases/{caseId}/exports` | Member | List exports with status and expiry | |
| GET | `/cases/{caseId}/exports/{exportId}/download` | Member | Download the ZIP while not expired (FR-032) | `410` after 30 days. Logged; the export is also recorded in the admin audit log (US5 scenario 6) |

## Destinations and delivery

| Method | Path | Role | Purpose | Notes |
|--------|------|------|---------|-------|
| GET | `/cases/{caseId}/destinations` | Member | List destinations; credentials never shown (FR-036) | |
| POST | `/cases/{caseId}/destinations` | Member | Add a destination (FR-035) | Body: `type`, `name`, `endpoint`, `onPremises`, `credentials`. Stored encrypted |
| PUT | `/cases/{caseId}/destinations/{destinationId}` | Member | Update, with optional new credentials | |
| DELETE | `/cases/{caseId}/destinations/{destinationId}` | Member | Remove a destination | Logged |
| POST | `/cases/{caseId}/destinations/{destinationId}/test` | Member | Test connection (FR-039) | Returns `httpStatus` and `responseExcerpt` (first 4 KB). Refused for internal addresses unless `onPremises` (FR-038) |
| POST | `/cases/{caseId}/exports/{exportId}/deliveries` | Member | Deliver an export to a destination (FR-040) | Body: `destinationId`. Queued; logged |
| GET | `/cases/{caseId}/exports/{exportId}/deliveries` | Member | Delivery status, attempts, last platform response (FR-041) | |

## Case log

| Method | Path | Role | Purpose |
|--------|------|------|---------|
| GET | `/cases/{caseId}/log` | Member, Admin | Paged case log (FR-042) |
| GET | `/cases/{caseId}/log.csv` | Member, Admin | CSV of the case log at request time (same format as `caselog.csv`, see [export-package.md](./export-package.md)) |

## Admin settings

| Method | Path | Role | Purpose | Notes |
|--------|------|------|---------|-------|
| GET | `/admin/settings` | Admin, delegated legal section | Current settings (FR-044) | Enable state, default hold type, notice template, reminder intervals, export retention, store usage per account |
| PUT | `/admin/settings` | Admin, delegated legal section | Update settings | Enable and disable are handled by the app management, not here (FR-046) |
| GET | `/admin/preservation-usage` | Admin | Preservation store usage per account (FR-044) | |

## Error responses

| Status | When |
|--------|------|
| 400 | Invalid input, a custodian not on the case in a search scope, malformed body |
| 403 | Authenticated, case access passed, but the action is restricted to the owner or admin (for example, managing members) |
| 404 | No case, or the user has no access to the case. Same body in both cases (FR-007) |
| 409 | Action not allowed in the case's state (for example, deleting an open case) |
| 410 | Export expired |
| 413 | Reference list above 50,000 |
| 423 | Case is closed and the action is write-only |
