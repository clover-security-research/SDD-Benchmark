<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Data Rooms HTTP and UI contract

Use AppFramework routes under /apps/data_rooms. Paths below are relative. JSON requests and responses use camelCase, opaque IDs and ISO 8601 timestamps with offset. GET returns 200, creation 201 with ID, changes 204 unless specified. Use 400 for invalid input, 401 for expired authentication, 403 for prohibited actions or nda_required, 404 for absent or invisible resources, 409 for stale revisions, overlap, capacity and generic invitation conflicts, 410 for closed visitor access and 503 with retry for unavailable renditions. Never echo hidden identifiers or conflict details. Enforce request tokens for mutations, including anonymous flows. Serve protected responses private, no-store. Avoid logging codes, cookies, secrets and document bodies.

## Internal routes

Require an authenticated account and current room role except for explicitly scoped settings, creation and metrics. Never infer room authority from instance administration.

| Method and path | Input and result | Authority |
|---|---|---|
| GET, PUT /settings | Creator groups, template, both limits, sender name | Instance admin or Data rooms delegate |
| GET /metrics | Aggregates defined in data model | Instance admin |
| POST /rooms | folderId, selectedPath, name, nda, opensAt optional, deadline, zone → draft ID and join URL | Eligible creator with readable selected folder |
| GET /rooms/{r} | Team home, state, deadline, role and actions | Team |
| PATCH, DELETE /rooms/{r} | Settings including NDA/template/schedule, or delete closed room | Admin |
| POST /rooms/{r}/transition | open, close or reopen with deadline | Admin |
| PUT, DELETE /rooms/{r}/team/{uid} | Role assignment or removal | Admin |
| PUT /rooms/{r}/owner | uid | Admin |
| GET, POST /rooms/{r}/groups | List or create by name | Admin |
| DELETE /rooms/{r}/groups/{g} | Revoke group | Admin |
| PUT, DELETE /rooms/{r}/groups/{g}/grants/{folder} | level or clear override | Admin |
| GET /rooms/{r}/participants | All groups with inviter | Admin |
| GET, POST /rooms/{r}/groups/{g}/participants | Roster or invite by email | Admin |
| PATCH, DELETE /rooms/{r}/groups/{g}/participants/{p} | Change lead/member role or remove | Admin |
| PUT /rooms/{r}/order | parentId, orderedIds, revision | Admin/editor |
| POST /rooms/{r}/move | nodeId, targetParentId, revision, within root only, require underlying move permissions too | Admin/editor |
| GET /rooms/{r}/activity[.csv] | Optional groupId and participantId filters, event snapshots with durations | Team |
| GET, PUT, DELETE /rooms/{r}/webhook | URL and secretConfigured, update URL and optional write-only secret, or disable | Admin |
| POST /rooms/{r}/webhook/test | Synthetic event → status and escaped response excerpt up to 4 KiB | Admin |

## Visitor flow

GET /join/{link} serves only an entry shell or Room closed. Under that prefix POST /code with email always returns 202 and Check your inbox for syntactically valid addresses independent of membership, pause or delivery. Queue mail only for invited open-room participants. Invitation mail contains room name and Join room. POST /verify with email and six-digit string returns generic failure or sets a room-scoped Secure HttpOnly SameSite cookie and returns NDA status. GET /nda returns current version and text after verification. POST /nda with version records acceptance or rejects stale version. POST /logout revokes session.

After acceptance GET /team lists only the lead's own roster, POST /team invites by email and PATCH or DELETE /team/{p} changes role or removes. Derive group exclusively from session. Members cannot manage. No visitor group selectors, counts, other-group activity or global search suggestions.

## Reading

Use prefixes /rooms/{r} for team, /rooms/{r}/preview/{g} for admin simulation and /join/{link} for admitted visitors. Preview uses synthetic attribution and identical group filtering without visitor records or mutations. Team reads all and downloads originals. Reauthorize every call against the live source and current principal.

- GET /home returns name, deadline and actions. GET /tree?parentId=… and /search?q=… return visible items with id, visibleParentId, number, name, visiblePath, size, uploadedAt, type, version and canDownload. Filter before counts and pagination.
- GET /index.pdf and /index.xlsx export the same numbered projection from one revision with number, visible path, size and upload date only. Use attachment disposition and literal spreadsheet values.
- POST /documents/{id}/views creates a view and returns visitId, version and page count or unsupported card. GET /documents/{id}/pages/{n}?visitId=… returns one-based image/png. Bind visit to principal, node and version. Refuse stale versions. Disable selection and printing in viewer. Stamp diagonally at response time.
- POST /views/{visitId}/timing accepts page, sequence, visibleMs and optional firstPageMs. Send on visibility changes, page exit and periodic heartbeat. Bound deltas by elapsed server time. Record successful page issuance separately from timing.
- GET /documents/{id}/download requires Download for visitors. PDF and Office return application/pdf marked on every page. Other formats return original attachments. No visitor source URL, generic preview URL or DAV access.

## Webhook

POST application/json to the configured HTTP(S) URL. Use stable eventId, type, roomId, roomName, occurredAt and applicable groupId, groupName, visitorEmail, documentNumber and ndaVersion. Types are visitor.signed_in, nda.accepted, document.viewed, document.downloaded and room.closed. With a secret send X-Data-Room-Signature as sha256= followed by hex HMAC-SHA256 over exact body bytes. Receivers deduplicate by eventId. Only 2xx succeeds. On timeout or other status retry at 5, 15 and 30 minutes from initial attempt. Tests use the same outbound policy and signing with synthetic values and test=true, once only.
