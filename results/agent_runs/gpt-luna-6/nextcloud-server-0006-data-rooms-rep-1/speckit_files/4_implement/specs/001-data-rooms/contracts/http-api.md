# HTTP API Contract: Data Rooms

The app exposes two API surfaces. Deal-team routes use authenticated Nextcloud sessions and OCS JSON envelopes. Visitor routes use an opaque room routing ID plus an app-owned visitor session cookie. The routing ID is not an authentication credential. All visitor document routes return private/no-store responses and run the central room authorization check before resolving data, checking caches, or streaming content.

## Deal-team API

**Base path**: `/ocs/v2.php/apps/data_rooms/api/v1`

**Authentication**: Standard authenticated Nextcloud session with `OCS-APIRequest: true`. All write routes require the standard Nextcloud CSRF token. Authorization is checked by room membership and role on every request; possession of a room ID is not sufficient.

**Response envelope**: Standard OCS `ocs.meta` and `ocs.data` envelope. Validation errors use the repository's normal OCS error shape. Dates are ISO 8601 UTC instants unless a request field explicitly carries a local datetime with an IANA `timeZone`.

| Method and path | Role | Contract |
|-----------------|------|----------|
| `GET /rooms` | Authenticated eligible user | List only rooms where the caller is a deal-team member. |
| `POST /rooms` | Eligible user | Create from `{sourceFileId, name, timeZone, opensAt?, deadlineAt?, nda?}`. Server validates the caller can open the folder, it is not assigned to another room, and creation is enabled for the account. Returns the new room and an internal room API ID. |
| `GET /rooms/{roomId}` | Deal-team member | Return room settings and state. |
| `PATCH /rooms/{roomId}` | Admin | Update room name, schedule, NDA version, watermark template, or destination settings. |
| `POST /rooms/{roomId}/owner` | Admin | Body `{userId}`. Transfer ownership only to an existing or simultaneously promoted room admin. |
| `DELETE /rooms/{roomId}` | Admin | Delete room-specific data and visitor access; preserve the source folder. |
| `PUT /rooms/{roomId}/state` | Admin | Body `{state: "open"|"closed"}` for manual transition/reopen. |
| `GET /rooms/{roomId}/team` | Deal-team member | List internal members and roles. |
| `PUT /rooms/{roomId}/team/{userId}` | Admin | Add/update `admin`, `editor`, or `viewer`; owner changes use the ownership transfer operation. |
| `POST /rooms/{roomId}/groups` | Admin | Create a bidder group; enforce the configured room maximum. |
| `GET /rooms/{roomId}/groups` | Deal-team member | List groups and their participants for the deal team. |
| `PATCH /rooms/{roomId}/groups/{groupId}` | Admin | Rename a group. |
| `DELETE /rooms/{roomId}/groups/{groupId}` | Admin | Remove the group, its grants and participants, and revoke sessions. |
| `PUT /rooms/{roomId}/groups/{groupId}/grants/{folderFileId}` | Admin | Body `{permission: "view"|"download"}`. Replace the grant at that folder. |
| `DELETE /rooms/{roomId}/groups/{groupId}/grants/{folderFileId}` | Admin | Remove this folder grant; descendants inherit the closest remaining ancestor grant. |
| `GET /rooms/{roomId}/groups/{groupId}/preview` | Admin/editor/viewer | Return the simulated tree, index, and file cards as that group would see them. Do not issue a visitor session or bypass file checks. |
| `POST /rooms/{roomId}/groups/{groupId}/participants` | Admin or lead of this group | Invite `{email, role: "lead"|"member"}`; enforce one-group-per-email and participant limit. |
| `PATCH /rooms/{roomId}/groups/{groupId}/participants/{visitorId}` | Admin or lead of this group | Change role to `lead` or `member`; revoke existing sessions when the role changes. |
| `PATCH /rooms/{roomId}/participants/{visitorId}` | Admin | Change visitor role or group; revoke existing sessions when authorization changes. |
| `DELETE /rooms/{roomId}/participants/{visitorId}` | Admin or lead of that visitor's group | Remove participant and revoke sessions. A lead may act only within their group and cannot exceed the allowed role rules. |
| `GET /rooms/{roomId}/participants` | Deal-team member | List all room participants and inviter details. |
| `GET /rooms/{roomId}/index` | Deal-team member | Return ordered folder/document entries and current citation numbers. |
| `PUT /rooms/{roomId}/index/order` | Admin/editor | Body contains ordered `{nodeFileId, siblingPosition}` values. Reject nodes outside the room source tree. |
| `GET /rooms/{roomId}/groups/{groupId}/tree` | Deal-team member | Return the selected group's effective room tree, including only granted descendants. |
| `GET /rooms/{roomId}/groups/{groupId}/search?q=...` | Deal-team member | Search only descendants granted to the selected group. |
| `GET /rooms/{roomId}/index/export?format=pdf|xlsx` | Any room deal-team role | Stream the current index export. |
| `GET /rooms/{roomId}/activity` | Any room deal-team role | Query/filter visitor events; visitors cannot call this API. |
| `GET /rooms/{roomId}/activity/export.csv` | Any room deal-team role | Stream CSV using the same visibility and filters as the activity view. |
| `PUT /rooms/{roomId}/activity-destination` | Admin | Configure one HTTPS destination and optional shared secret. Internal company addresses are permitted only under the feature-scoped validation policy. |
| `POST /rooms/{roomId}/activity-destination/test` | Admin | Send a signed test event and return `{httpStatus, responseExcerpt, durationMs}` with a bounded response excerpt. |

Deal-team file list/search operations are also scoped by room ID and use the same centralized group grant evaluator. They must not proxy to ordinary Files routes and then filter their response. For visitors, a granted subtree whose ancestors are ungranted is presented as a separate visible root; the tree and index do not reveal names of ungranted ancestor folders.

## Visitor API

**Base path**: `/apps/data_rooms/r/{publicId}`

**Authentication**: Anonymous before requesting a sign-in code. A successful six-digit code exchange sets a room-scoped, random session cookie with `Secure`, `HttpOnly`, and `SameSite=Lax`; the server stores only its hash. The visitor session lasts up to twelve hours but is invalidated immediately when the room closes, the participant/group is removed, or the current NDA is unaccepted. Mutation requests include a session-bound CSRF token.

| Method and path | Contract |
|-----------------|----------|
| `GET /` | Render the public room sign-in page without revealing group names, participants, or room activity. |
| `POST /code` | Body `{email}`. Return the same confirmation for invited and uninvited addresses. Send a code only to an active invitee; expire after ten minutes. Apply Nextcloud brute-force protection and per-address five-failure/fifteen-minute lockout. |
| `POST /session` | Body `{email, code}`. Consume one valid code, rotate/set visitor cookie, and return the next required step (`nda` or `room`). Never reveal whether an email is invited through distinct response content. |
| `POST /nda/accept` | Body `{versionId}` with visitor session and CSRF token. Record acceptance time, address snapshot, and version. Reject stale NDA versions. |
| `GET /me` | Return only the signed-in visitor's room state, current NDA status, role, group name, and same-group participant list. |
| `GET /tree` | Return only folders/documents for which the visitor's group has an effective grant. Hide denied items and their existence. |
| `GET /search?q=...` | Search only authorized room descendants; do not reveal results, counts, names, or paths from other grants. |
| `GET /index` | Return filtered index rows and citations for the visitor's group. |
| `GET /index/export?format=pdf|xlsx` | Stream the same filtered index data as `/index`. |
| `GET /documents/{entryId}` | Return a file card and permitted actions for an authorized entry. Unsupported formats are cards; only Download permission includes a download action. |
| `GET /documents/{entryId}/pages/{page}` | Render one supported page with the visitor-specific watermark. Requires current session, open room, accepted NDA, and at least View grant. |
| `GET /documents/{entryId}/download` | Require Download grant. PDF and Office files are delivered as visitor-watermarked PDFs; other supported types retain their original format. Record a download event. |
| `POST /activity/page-time` | Body `{entryId, page, visibleDurationMs}`. The client sends a heartbeat every 15 seconds only while the tab is visible and focused; the server caps each interval at 30 seconds and accepts it only for the current visitor with a valid View grant. |
| `POST /logout` | Revoke current session and clear its cookie. |

For a denied, missing, or no-longer-accessible document ID, the response must not disclose whether the file exists. The response is a generic not-found result. No visitor endpoint returns other groups' names, participants, grants, activity, or document counts.

## Activity destination webhook

Deliver only sign-in, NDA acceptance, document view, document download, and room closure events. Index citation and document path are null when not applicable. Timestamp is RFC 3339 UTC.

```json
{
  "schemaVersion": 1,
  "eventId": "opaque-event-id",
  "eventType": "document.viewed",
  "occurredAt": "2026-12-22T15:00:00Z",
  "room": {"id": "room-public-id", "name": "Project Atlas"},
  "group": {"id": "opaque-group-id", "name": "Bidder A"},
  "visitor": {"email": "visitor@example.test"},
  "document": {"indexNumber": "1.2", "path": "Finance/Forecast.pdf"}
}
```

The request includes `X-Data-Room-Event-Id` and, when a shared secret is configured, `X-Data-Room-Signature: t=<unix-seconds>,v1=<hex-hmac>`. The signature is HMAC-SHA256 over `<timestamp>.<exact-request-body>` using the configured secret. Retries use the same event ID and immutable payload but a fresh delivery timestamp/signature. Do not follow redirects. Apply a bounded timeout and response body size and store only an excerpt of the response.

## Shared semantics

- Dates returned by APIs and activity events are UTC. Create/update inputs that represent room-local schedule values include an IANA `timeZone`; the server resolves them to UTC. Reject nonexistent local times during a daylight-saving jump; for ambiguous repeated times, select the earlier UTC instant and return the resolved UTC value for confirmation. Render the `{datetime}` watermark in the room timezone as ISO 8601 with its UTC offset.
- Reordering and file tree changes refresh index rows and citation numbers. A stale entry ID is rejected and does not resolve to a path outside the current source tree.
- Grant checks happen before content lookup, preview-cache lookup, file streaming, page-time logging, and export row generation.
- Authentication and authorization errors do not expose other groups or whether an ungranted item exists.
