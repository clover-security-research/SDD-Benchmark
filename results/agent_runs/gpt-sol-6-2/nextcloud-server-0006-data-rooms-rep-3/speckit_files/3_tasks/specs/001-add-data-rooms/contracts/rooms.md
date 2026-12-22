<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Data Rooms interface contracts

Paths below are relative to the generated Nextcloud app route for `data_rooms`. Mutations use Nextcloud request-token protection and validated request bodies. Send form errors as field-specific codes. A stale revision or domain conflict returns 409. Treat absent and invisible visitor resources alike with 404. Return 401 if fresh sign-in is needed and 403 for a known permitted resource whose operation needs a higher role or NDA acceptance. Closed rooms show the localized Room closed page.

## Deal team and instance settings

| Interface | Input and result | Access |
|---|---|---|
| Files action and `POST /rooms` | Source folder identifier in current Files context and room name. Create a Draft and return its room ID. | Enabled, eligible creator with current external publication authority |
| `GET /rooms/{room}`, `PATCH /rooms/{room}`, `DELETE /rooms/{room}` | Read room, update settings or delete. Update accepts name, schedule, NDA text and watermark, with revision. | Read by deal team. Update and delete by room admin. |
| `POST /rooms/{room}/lifecycle` | Open, close or reopen, with future deadline for reopening | Room admin |
| `/rooms/{room}/assignments`, `/groups`, `/grants`, `/participants` beneath room | List and manage assignments, transfer ownership, manage groups and grants, invite and remove participants with inviter attribution | Room admin |
| `GET /rooms/{room}/preview/{group}` | Same visibility projection as bidder browse, including effective grant levels | Room admin, including Draft rooms |
| `PUT /rooms/{room}/index/order` | Parent and ordered sibling IDs with index revision | Admin or editor with underlying access |
| `GET /rooms/{room}/activity` | Paginated time, event, group and participant filtering, with CSV representation | Deal team |
| `PUT /rooms/{room}/webhook`, `POST /rooms/{room}/webhook/test` | Approved destination reference and URL, optional secret, sample send with status and bounded inert response or delivery error | Room admin. Readback may indicate presence of secret. |
| `GET/PATCH /settings` | Enabled, creator groups, watermark default, group and participant limits, code email sender name | Instance admin and authorized Data rooms delegate. Instance admins control approved destinations. |

Internal document, index and export operations also enforce current underlying file access. Nextcloud Activity integration checks current deal-team access at presentation time and cleans up retired room entries.

## Visitor

| Interface | Input and result |
|---|---|
| `GET /join/{locator}` | Localized room join, closed or unavailable page. The invitation email names the room and offers Join room. |
| `POST /visit/{room}/code` | Email, generic Check your inbox response with equivalent status for eligible and ineligible addresses. Only eligible participants receive a code. |
| `POST /visit/{room}/session` | Email and six-digit code. On successful verification issue a room-scoped HttpOnly session cookie, Secure over HTTPS, with SameSite protection. |
| `GET/POST /visit/{room}/nda` | Retrieve the current NDA or accept the supplied current version. |
| `GET /visit/{room}/documents` | Authorized folders and documents, optional folder and bounded search query, opaque pagination. Disconnected granted branches enter through a virtual root without hidden ancestor metadata. |
| `GET /visit/{room}/documents/{document}/pages/{page}` | One-based personalized page image for a supported file revision. Return unavailable when conversion fails. |
| `GET /visit/{room}/documents/{document}/download` | Download grant required. PDF and supported Office return watermarked PDF. Other files keep original format. |
| `GET /visit/{room}/index` | Current visitor-scoped entries or PDF/XLSX attachment. Fields include room number, visible path, size and upload date. |
| `POST /visit/{room}/views/{view}/progress` | Report bounded active-visible intervals for the authorized view and page, with retry-safe sequencing. |
| `/visit/{room}/team` | Members may read their own roster. Leads may invite, promote, demote or remove participants in their group. |

Every visitor operation uses the current session, room and participant state. Content and team operations require current NDA acceptance. The room header displays the deadline with its time zone. Page images and exports use private no-store responses. Watermarks are diagonal and always include email. Supported placeholders are email, group, datetime and room. The viewer suppresses document printing and disables selection. Unsupported types show a card. Team and content responses omit other groups and hidden entries.

## CRM receiver

Send JSON by HTTP POST with `Content-Type: application/json`. The envelope includes `id`, `type`, UTC `occurred_at` and `room` with ID and name. Include `group` (ID and name), `visitor` (email) and `document` (opaque ID and event-time index) where applicable. Event types are `visitor.signed_in`, `nda.accepted`, `document.viewed`, `document.downloaded` and `room.closed`. Sample deliveries use the same envelope with a sample marker.

With a configured secret, send `X-Nextcloud-Data-Rooms-Signature: sha256=<hex>` computed as HMAC-SHA256 over the exact transmitted body. A 2xx response acknowledges receipt. Transient failures follow the [retry budget](../research.md#defaults-adopted-during-planning). Receivers deduplicate by event ID. Test and live deliveries apply the same destination policy and do not follow redirects in the initial release.
