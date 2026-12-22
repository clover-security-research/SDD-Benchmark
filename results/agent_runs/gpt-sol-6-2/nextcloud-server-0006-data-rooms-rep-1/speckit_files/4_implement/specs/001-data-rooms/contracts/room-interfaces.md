<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Room interfaces

These are proposed AppFramework app routes under `/apps/data_rooms` and use the instance base URL. Authenticated mutations use Nextcloud session and request-token checks. Visitor mutations verify a session-bound request token. Public routes use room-scoped secure, HttpOnly, SameSite cookies over HTTPS and keep credentials out of URLs after sign-in.

| Interface | Operations | Inputs and outputs |
|---|---|---|
| Files action | Select **Turn into data room** and submit `POST /rooms` | Source node reference in current user context, name, deadline, timezone, optional opening and NDA. Returns draft ID and management URL. |
| Room management | `GET/PATCH/DELETE /rooms/{room}`, `POST /rooms/{room}/actions/{action}` | Details and updates, open/close/reopen, transfer to an existing admin and rebind source authority. |
| Deal-team settings | List and mutate room members, groups, folder grants, NDA versions and watermark under `/rooms/{room}` | Current room admin required. Return normalized resource state and role/capacity validation errors. |
| Internal index and preview | `GET /rooms/{room}/index?format=pdf|xlsx`, `PUT /rooms/{room}/order/{folder}`, `GET /rooms/{room}/preview/{group}` | Full index for deal team. Reorder accepts a complete sibling order and expected revision from editor/admin with the required source permissions. Group preview returns the group's room-home projection without creating visitor sessions or visitor events. |
| Invitation and sign-in | `GET /join/{key}`, `POST /join/{key}/code`, `POST /join/{key}/verify` | Invitation email contains room name and Join room link. Code request accepts email and returns identical **Check your inbox** acknowledgment for eligible, unknown and address-throttled submissions. Verify accepts email and six-digit code, returning a session and NDA step on success or a generic verification failure. |
| NDA and room home | `GET/POST /visit/{key}/nda`, `GET /visit/{key}` | Verified session may read and accept the current version. Replace stale acceptance attempts with a prompt for the latest version. Home includes deadline and zone and only the visitor's group projection. Closed rooms display **Room closed**. |
| Visitor metadata | `GET /visit/{key}/tree`, `GET /visit/{key}/search`, `GET /visit/{key}/index?format=pdf|xlsx` | Paginated document projections and navigation ancestors. Index rows use canonical number, path, size and upload date. Apply authorization before pagination, counts or search results. |
| Viewer and downloads | `GET /visit/{key}/documents/{entry}`, `GET /visit/{key}/documents/{entry}/pages/{page}`, `GET /visit/{key}/documents/{entry}/download` | Metadata and viewer capability, attributed page image, or permitted download. A supported PDF/Office file yields an attributed PDF. Other types yield originals with Download. Unsupported or failed rendering shows a file card; failed PDF/Office processing has no original fallback. |
| Active time | `POST /visit/{key}/documents/{entry}/presence` | Short-lived page-view reference and active-time interval. Associate with the current session and successful view; bound intervals and deduplicate reports. |
| My team | `GET/POST /visit/{key}/team`, `PATCH/DELETE /visit/{key}/team/{participant}` | Leads list, invite, modify roles and remove within their group. Request scope comes from the session. Admins use room management endpoints. |
| Instance settings | `GET/PATCH /settings`, destination approval under `/settings/destinations` | Instance admin or authorized delegate manages feature settings. Full instance admin approves and revokes webhook destinations. |

Every protected visitor route checks the active room and source authority, session, participant and group, and current NDA acceptance before processing the resource. Sign-in and NDA endpoints check the applicable prerequisite stages. Resolve applicable grants for all document surfaces through the same policy. Return a generic 404 for missing or outside-scope resources, 403 for a forbidden action on a visible resource, 409 for a stale index revision or capacity/last-lead conflict, and a closed-room or NDA-required response for those state transitions. Keep personalized content and metadata private and non-cacheable by shared caches. Serve room viewer page images with diagonal server-baked attribution and disable the viewer's text-selection and print interactions.

Watermark templates support email, group, date/time and room name substitutions. Preserve email, group and time attribution even when an administrator customizes the text. Tree, search and exports must agree about visible content. Navigation ancestors expose the fields needed to find granted descendants. All room content access uses dedicated guarded routes, including any file streaming reused internally by these routes.
