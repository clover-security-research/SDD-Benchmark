# Contract: Legal hold REST API

**Feature**: 001-legal-hold-ediscovery | **Base path**: `/apps/legal_hold/api/v1` | **Data model**: [data-model.md](../data-model.md)

Every endpoint requires an authenticated user (no public page, no share link). Every endpoint checks case access in the service layer before reading or changing data (FR-030, R-8). A request for a case the user cannot see returns `404`, the same as for an unknown case (US2 scenario 5).

Admin-only endpoints (for the admin settings) are under `/apps/legal_hold/api/v1/admin`. They require the *Legal hold & eDiscovery* delegated section or instance admin (FR-042).

The OpenAPI document is generated as `apps/legal_hold/openapi.json`, following `apps/files_reminders/openapi.json`, and checked with `build/openapi-checker.sh`.

## Conventions

- Request and response bodies are JSON.
- Errors use `{"error": {"code": "<code>", "message": "<text>"}}`.
- Codes: `not_found` (404), `forbidden` (403, only for an action a member may not do), `case_closed` (409), `validation` (422), `limit_exceeded` (413, used for the 50,000-line limit).
- Timestamps are ISO 8601 UTC.

## Cases

| Method | Path | Who | Purpose | Requirement |
|--------|------|-----|---------|-------------|
| GET | `/cases` | any user | List the cases the user owns or is a member of. Admins get all cases | FR-005, US2 s4 |
| POST | `/cases` | admin or eDiscovery group member | Open a case. Caller becomes owner | FR-002, FR-001 |
| GET | `/cases/{caseId}` | member, owner, admin | Read a case | US2 s5 |
| PATCH | `/cases/{caseId}` | owner (or admin) | Change name, matter number, description, default hold type. Refused when closed | FR-001 |
| POST | `/cases/{caseId}/close` | owner (or admin) | Close the case, release holds with no other open case | FR-016, US6 |
| POST | `/cases/{caseId}/owner` | owner (or admin) | Hand over ownership to an eDiscovery manager | FR-006, US2 s6 |
| DELETE | `/cases/{caseId}` | owner (or admin) | Delete a case (A-4) | FR-001 |
| GET | `/cases/{caseId}/log` | member, owner, admin | Read the case log. Also readable when closed | FR-045, US6 s3 |

### Request: `POST /cases`

```json
{
  "name": "Acme v. Example",
  "matterNumber": "2026-0147",
  "description": "Contract dispute",
  "defaultHoldType": "notified"
}
```

Response `201`: the case object (`id`, `name`, `matterNumber`, `description`, `ownerUid`, `status`, `defaultHoldType`, `createdAt`, `closedAt`).

## Members

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| GET | `/cases/{caseId}/members` | member, owner, admin | List members |
| POST | `/cases/{caseId}/members` | owner (or admin) | Add a member. Body `{"userId": "..."}`. Guests allowed |
| DELETE | `/cases/{caseId}/members/{userId}` | owner (or admin) | Remove a member |

A member who is not the owner gets `403` on these endpoints, and the refusal is written to neither log as a success (US2 s3).

## Custodians and holds

| Method | Path | Who | Purpose | Requirement |
|--------|------|-----|---------|-------------|
| GET | `/cases/{caseId}/custodians` | member, owner, admin | List custodians with hold type, `addedAt`, `lastNoticeAt`, `acknowledgedAt` | FR-018 |
| POST | `/cases/{caseId}/custodians` | owner or member | Add a custodian. Body `{"userId": "...", "holdType": "notified"}` (`holdType` optional). Places the hold and sends the notice for a notified hold | FR-008, FR-009 |
| PATCH | `/cases/{caseId}/custodians/{userId}` | owner or member | Change `holdType`. Body `{"holdType": "silent"}` | FR-008 |
| DELETE | `/cases/{caseId}/custodians/{userId}` | owner or member | Remove the custodian. Releases the account hold only when no other open case holds it | FR-016, FR-017 |
| GET | `/custodians/search?q=` | owner or member | Find accounts by display name, email or user ID, disabled accounts included | FR-007 |

Notice acknowledgement is done by the custodian:

| Method | Path | Who | Purpose |
|--------|------|-----|---------|
| POST | `/notices/{noticeId}/acknowledge` | the custodian named in the notice | Record `acknowledged_at`. The next reminder moves to the 90-day interval (US1 s6) |

The notice is shown as a Nextcloud notification and an email, with an **Acknowledge** action (FR-009). A silent custodian never gets a notice, and no endpoint shows them a hold (FR-011).

## Search and result sets

| Method | Path | Who | Purpose | Requirement |
|--------|------|-----|---------|-------------|
| POST | `/cases/{caseId}/searches` | member, owner | Start a search. Returns `202` with the search ID. Body: `{"scope": "all", "custodianUids": [], "sources": ["files","calendars"], "filter": {...}}` | FR-020, FR-021 |
| GET | `/cases/{caseId}/searches` | member, owner, admin | List searches with status and progress | FR-021 |
| GET | `/cases/{caseId}/searches/{searchId}` | member, owner, admin | Status, progress, incomplete custodians with reasons | FR-022 |
| GET | `/cases/{caseId}/searches/{searchId}/items?custodian=&page=` | member, owner, admin | Results grouped by custodian | FR-023, US3 s1 |
| POST | `/cases/{caseId}/searches/{searchId}/rerun` | member, owner | Replace the result set. Review tags are kept | US3 s7 |
| DELETE | `/cases/{caseId}/searches/{searchId}` | member, owner | Delete the result set. Review tags are kept | US3 s7 |

Searches are background jobs (R-11). The POST response is `202`, not the result.

## Items and review

| Method | Path | Who | Purpose | Requirement |
|--------|------|-----|---------|-------------|
| GET | `/cases/{caseId}/items/{itemRef}` | member, owner, admin | Item detail: preview link, selectable properties, versions (files), sharing, tags. Shows the current state, or the preserved copy with a label when deleted | FR-025, FR-026 |
| GET | `/cases/{caseId}/items/{itemRef}/download` | member, owner, admin | Download the original. Logged | FR-027 |
| GET | `/cases/{caseId}/items/{itemRef}/preview` | member, owner, admin | Preview. Preserved copy used when the item is gone | FR-025 |
| PUT | `/cases/{caseId}/items/{itemRef}/tags` | member, owner | Set the item's review tags. Body `{"tags": ["Responsive"]}` | FR-028, US3 s6 |
| GET | `/cases/{caseId}/tags` | member, owner, admin | List review tags for the case, including custom tags | FR-028 |

The item reference is `<provider>:<custodian uid>:<item id>` (FR-024). A malformed reference returns `422` with a message. An item that no longer exists and has no preserved copy returns `200` with `available: false` (spec edge case), not an error.

## Exports

| Method | Path | Who | Purpose | Requirement |
|--------|------|-----|---------|-------------|
| POST | `/cases/{caseId}/exports` | member, owner | Create an export from a result set (optional `tagFilter`) or from references. Body `{"source": "result_set", "searchId": 12, "tagFilter": "Responsive"}` or `{"source": "references", "references": ["files:jdoe:48211", ...]}` | FR-031, US4 s1 s2 |
| GET | `/cases/{caseId}/exports` | member, owner, admin | List exports with status and expiry | FR-034 |
| GET | `/cases/{caseId}/exports/{exportId}` | member, owner, admin | Status, `itemCount`, `rejectedLines` (per line, with a reason), `unavailableItems` (references with neither a file nor a preserved copy), `checksum`, `expiresAt` | FR-035, edge case |
| GET | `/cases/{caseId}/exports/{exportId}/download` | member, owner, admin | Download the archive while not expired. Logged | FR-034, US4 s6 |

`POST /exports` with a references list above 50,000 lines returns `413` with `limit_exceeded` and the limit in the message. It is refused before any job is queued (US4 s4).

A references list with some invalid lines returns `202`. The invalid lines are in `rejectedLines`, and the valid ones are exported (FR-035, US4 s3).

## Destinations and delivery

| Method | Path | Who | Purpose | Requirement |
|--------|------|-----|---------|-------------|
| GET | `/cases/{caseId}/destinations` | member, owner, admin | List destinations. Credentials are never returned | FR-037 |
| POST | `/cases/{caseId}/destinations` | member, owner | Add a destination. Body includes `type`, `name`, `endpoint`, `onPremises`, `credentials` | FR-036, FR-038 |
| PATCH | `/cases/{caseId}/destinations/{destId}` | owner (or admin) for `onPremises` | Change fields. Sending `credentials` replaces them. Changing `onPremises` is logged | FR-037, A-8 |
| DELETE | `/cases/{caseId}/destinations/{destId}` | owner or member | Delete | FR-036 |
| POST | `/cases/{caseId}/destinations/{destId}/test` | member, owner | Test connection. Returns `{"httpStatus": 200, "response": "first 4 KB"}` or `{"error": {"code": "timeout"}}` within 30 seconds | FR-039, US5 s2 |
| POST | `/cases/{caseId}/exports/{exportId}/deliveries` | member, owner | Deliver an export to a destination. Body `{"destinationId": 3}`. Returns `202` | FR-040 |
| GET | `/cases/{caseId}/exports/{exportId}/deliveries` | member, owner, admin | Status, `attempts`, `lastHttpStatus`, `lastResponse`, `lastError` | FR-040 |

A destination that is not marked on-premises and resolves to an internal address is refused on test and delivery, with `code: "internal_address_refused"` (A-8, US5 s4).

## Admin

| Method | Path | Who | Purpose | Requirement |
|--------|------|-----|---------|-------------|
| GET | `/admin/settings` | admin or delegated section | Read default hold type, notice template, reminder intervals, export retention, store usage toggle | FR-043 |
| PUT | `/admin/settings` | admin or delegated section | Update the same settings | FR-043 |
| GET | `/admin/held-accounts` | admin or delegated section | List held accounts and the cases holding them | FR-044 |
| GET | `/admin/usage` | admin or delegated section | Preservation store bytes per account (only when the setting is on) | FR-043 |
