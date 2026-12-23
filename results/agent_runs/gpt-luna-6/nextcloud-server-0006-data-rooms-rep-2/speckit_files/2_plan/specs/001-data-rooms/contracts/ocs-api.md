# Data Rooms API Contract

This contract is the implementation target for the app's OCS and browser-facing routes. Exact route declarations live in `apps/data_rooms/appinfo/routes.php`; responses use Nextcloud OCS response conventions for OCS routes.

## Base and authentication

- OCS base: `/ocs/v2.php/apps/data_rooms/api/v1/`
- Send `OCS-APIRequest: true` and use the normal authenticated Nextcloud session for deal-team and instance-administrator endpoints.
- Enforce role and source-file permission checks in the service layer on every request. The UI is not an authorization boundary.
- Visitor routes use the app's guest page and opaque visitor session cookie; they do not accept Nextcloud account credentials. Use POST plus CSRF protection for state-changing browser actions except the explicitly public email-code request/verification flow, which is protected by brute-force throttling and challenge verification.
- Use JSON request/response bodies for mutations; return standard HTTP errors with a generic visitor-facing error where the response might disclose room, invitation, or group existence.

## Authenticated resource groups

| Resource | Operations | Required role |
|---|---|---|
| `/rooms` | List rooms for current internal user; create from an accessible folder | Creator allowlist for create; team membership for list |
| `/rooms/{roomId}` | Read/update settings; open, close, reopen, transfer ownership, delete | Admin for mutations; team for read |
| `/rooms/{roomId}/team` | List/add/change/remove internal team members | Admin |
| `/rooms/{roomId}/groups` | List/create/update/delete bidder groups | Admin; redact group/member details for visitor contexts |
| `/rooms/{roomId}/groups/{groupId}/participants` | Invite, list, update role, remove participants | Admin; lead may manage only own group |
| `/rooms/{roomId}/grants` | List/create/update/delete folder grants and preview as group | Admin |
| `/rooms/{roomId}/content` | List permitted folder children and search permitted descendants | Team; visitor session for visitor routes |
| `/rooms/{roomId}/order` | Read/write sibling order | Editor or admin |
| `/rooms/{roomId}/index` | Read and export PDF/XLSX index | Team and authenticated room visitors |
| `/rooms/{roomId}/activity` | List/export CSV activity | Deal team only |
| `/rooms/{roomId}/integration` | Read/write webhook URL/secret, send test | Admin |
| `/admin/settings` | Read/write instance settings | Instance administrator |

Use opaque or numeric `roomId` only after checking that the caller is authorized for the resource. Visitor JSON must never include other bidder group names, member identifiers, participant counts, or events.

## Visitor routes

- `POST /rooms/{roomToken}/request-code`: accepts an email address; returns the same status and body for invited and uninvited addresses. Only invited addresses receive a code.
- `POST /rooms/{roomToken}/verify-code`: accepts email and code; on success sets the visitor session cookie. Invalid, expired, used, removed, or paused challenges return a generic failure.
- `POST /visitor/nda/{roomToken}`: accepts current NDA version and explicit acceptance; records visitor email, timestamp, and version.
- `GET /visitor/rooms/{roomToken}` and `/content`: show room shell or permitted content only after authentication, current NDA acceptance, open schedule/state, and active membership checks.
- `GET /visitor/rooms/{roomToken}/files/{fileToken}/pages/{page}`: returns a visitor-specific watermarked page. File token is room-scoped and does not expose an unrestricted Nextcloud file URL.
- `GET /visitor/rooms/{roomToken}/files/{fileToken}/download`: returns a watermarked PDF for permitted PDF/Office files and the original for other supported download types. Deny if the current grant is View or conversion/watermark processing fails.
- `POST /visitor/rooms/{roomToken}/view-events`: records page open/elapsed viewing telemetry with server-validated room, visitor, group, and file association; ignores client-supplied identity fields.

## Common access and error rules

- Recheck current membership, session, NDA, room state/deadline, source-folder availability, and effective grant before every content response.
- A `View` grant allows list/view only. A `Download` grant allows view and download. Printing and viewer text selection are disabled in the visitor UI; no original-file URL is returned for view-only access.
- Return `404` for nonexistent and unauthorized visitor content where that avoids revealing its existence; use `401` for missing/expired visitor authentication, `403` for a known authenticated visitor blocked by state/NDA, and `429` for throttling where a generic response can be preserved.
- Admin previews use the selected group policy and are visibly identified as previews; they do not create visitor sessions or activity.
- Mutations that change membership or room state commit before associated audit/activity/outbound work. Webhook failure cannot roll back a committed mutation or activity event.
