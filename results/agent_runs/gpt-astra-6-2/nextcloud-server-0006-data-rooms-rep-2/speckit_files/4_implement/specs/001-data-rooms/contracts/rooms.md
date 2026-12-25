<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Data Rooms interface contract

Proposed app base is `/index.php/apps/data_rooms`. Use AppFramework JSON routes for the Vue clients and file responses for binary representations. Paths below are relative to this base. Use opaque IDs scoped to the identified room. Signed-in mutations use Nextcloud request tokens. Visitor mutations use a same-origin request token bound to the visitor flow and session. Set Secure, HttpOnly and SameSite cookies on HTTPS. Public bootstrap and code requests receive anonymous rate limits.

| Routes | Caller and request | Result |
|---|---|---|
| `POST /rooms` | Eligible internal user, source folder ID and mount context, name, NDA and zoned deadline | 201 Draft with owner role. Concurrent overlapping roots return 409. |
| `GET/PATCH/DELETE /rooms/{r}`, `POST /rooms/{r}/lifecycle` | Team reads. Admin changes settings, deletes, or submits open/schedule/close/reopen with applicable timestamp. | Current state, explicit deadline zone and capabilities. Close cancels schedule. |
| `PUT/DELETE /rooms/{r}/team/{uid}`, `POST /rooms/{r}/transfer` | Admin manages roles. Owner transfers to existing admin by UID. | Updated roles/owner. Reject departure of current owner. |
| `POST /rooms/{r}/groups`, `DELETE /rooms/{r}/groups/{g}`, `PUT/DELETE /rooms/{r}/groups/{g}/grants/{folder}` | Admin supplies name or View/Download. | Room-scoped groups and grants. Group deletion immediately ends its admissions. |
| `GET/POST /rooms/{r}/groups/{g}/participants`, `PATCH/DELETE …/participants/{id}` | Admin manages participants and sees inviter. | Invite, list, change role or remove. Enforce group limit, uniqueness and last lead atomically. |
| `GET /join/{r}`, `POST /join/{r}/code`, `POST /join/{r}/verify` | Public entry, email, then email and six-digit code. | Same 202 inbox message for every syntactically valid code request, including throttled or unknown addresses. Only eligible invitees get mail. Verification returns a fresh session or a generic denial. |
| `GET/POST /visit/{r}/nda`, `POST /visit/{r}/logout` | Verified visitor reads NDA or accepts exact current version. | Stale version returns conflict. Success unlocks room home. Logout revokes session. |
| `GET/POST /visit/{r}/my-team`, `PATCH/DELETE /visit/{r}/my-team/{id}` | Lead uses session's group, email and role as applicable. | Same invite mail and admission as admin invitations. Ordinary members cannot administer. IDs elsewhere in the room cannot be enumerated. |
| `GET /visit/{r}/{home,tree,search,index}` | Admitted visitor. Optional visible parent, query, cursor or index format. | Deadline and visible entries, filtered before sorting, pagination and counting. Header index export returns PDF or XLSX. |
| `GET /visit/{r}/entries/{id}/{viewer,pages/{n},download}` | Admitted visitor with applicable grant on current node. | Viewer descriptor with permitted actions. Page image for a supported document. Download response follows representation table below. |
| `POST /visit/{r}/visits`, `PATCH /visit/{r}/visits/{id}` | Admitted visitor starts a visible page or submits elapsed foreground time and first-page timing. | Server binds telemetry to its issued open/page ID and session. Deduplicate retries and cap elapsed time at server-observed duration. |
| `GET /rooms/{r}/preview/{g}/…` | Admin, including Draft. Same content suffixes and policy projection as visitor. | Selected group's home, search, viewer and export with preview identity. No participant mail, session or visitor engagement events. |
| `GET /rooms/{r}/content/…`, `PUT /rooms/{r}/order/{parent}` | Internal admin/editor/viewer read and download via underlying rights. Editors/admins submit complete ordered sibling IDs and index revision. | Own Files permissions also govern organize/move/rename through Files. Stale order returns 409. |
| `GET /rooms/{r}/activity` | Team, visitor/group/date filters, cursor or CSV format. | Attributed event rows including page duration. Quote CSV fields and neutralize spreadsheet formula prefixes. |
| `PUT/DELETE /rooms/{r}/webhook`, `POST /rooms/{r}/webhook/test` | Room admin, approved HTTP(S) destination, optional write-only secret. | Config DTO with secret-present flag. Test shows bounded status and escaped text body or transport error. |
| `GET/PUT /settings`, `GET /reports` | Instance admin or Data rooms delegate for settings. Instance admin for aggregate reports and receiver approvals. | Validated settings and audited changes. Reports give cumulative room creations, distinct joined visitors per room, median and p95 first-page time and configured/current room ratio. |

## Content and UI behavior

The Files action opens the Draft wizard for eligible owned, received and team folders. The visitor shell exposes deadline, visible tree, index export and My team for leads. Closing shows *Room closed* to a known room visitor and clears readable content. For inaccessible entries return a uniform 404. An expired session requires sign-in. A changed NDA redirects the UI to acceptance before fetching more content. Return private, no-store responses for personalized content and exports. Stream from authorized representations only. Apply the same guards to conditional, range and HEAD requests when supported.

| Type | View | Download |
|---|---|---|
| PDF and Office | Ordered images with diagonal server-burned attribution | PDF with attribution burned into every page |
| Image | Marked image page(s) | Original image |
| Other | Metadata card | Original file |
| Supported file with rendering error | Attributable error state without source URL | Marked-PDF failures return a rendering error. The viewer offers no unmarked fallback. |

Resolve nearest explicit grant from the containing folder up to the root, inclusive. A folder uses its own grant first. With no grant its name is hidden, and a visible descendant attaches to its nearest visible ancestor or the virtual home. Use this projection for export paths, breadcrumbs and query matches. Preserve room-wide numbers including gaps. Index columns are number, visible path, size and upload date. Display no hidden counts. Validate templates against email, group and datetime as required tokens, with room optional. Substitute plain text. Render the page image without a selection layer and suppress viewer print output.

## Receiver protocol

POST JSON with `Content-Type: application/json`. Example payload:

```json
{"id":"event-52","type":"document.viewed","room":"room-41","time":"2026-12-25T13:00:00Z","group":"Northwind","email":"jana@example.test","index":"2.4"}
```

Use `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded` and `room.closed`. Include group and email for visitor events, and citation for document events. Snapshot at event time. Sign exact transmitted bytes using the configured secret and send lowercase hex in `X-Data-Rooms-Signature: sha256=<hex>`. Use a synthetic `test` event for the test button. A 2xx acknowledges delivery. Retry network errors, 408, 429 and 5xx at 5, 15 and 30 minutes after the first attempt. Treat remaining statuses as final. Receivers deduplicate by event ID. On test and every delivery enforce the approved destination, including port and resolved connection address, disable redirects and bound response size/time. Internal destinations require explicit instance approval.
