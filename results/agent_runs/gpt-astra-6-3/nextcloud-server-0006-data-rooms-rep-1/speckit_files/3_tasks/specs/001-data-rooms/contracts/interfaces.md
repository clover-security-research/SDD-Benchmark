<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Proposed Data Rooms interfaces

AppFramework routes relative to /apps/data_rooms. JSON uses opaque IDs, ISO 8601 dates and a machine-readable error code with localised message. Use Nextcloud request tokens for mutations including anonymous forms, secure HttpOnly SameSite cookies scoped to the app, no cross-origin access, no referrer and private no-store responses. Public route annotations allow entry to room checks only. Never accept actor, role or source path from the client as authority.

## Internal account routes

| Route | Input and result |
|---|---|
| GET/PUT /settings | Instance admin or delegated Data rooms settings only. Read or replace defaults from the model. No implicit team access. |
| POST /rooms | Eligible Files user supplies folderId and name, optionally NDA and schedule. Return 201 with draft ID and dedicated join URL. |
| GET/PATCH/DELETE /rooms/{r} | Team reads role-appropriate home. Admin edits name, NDA, schedule, template or deletes. |
| POST /rooms/{r}/lifecycle | Admin supplies open, schedule, close or reopen and applicable times. Return effective state, deadline and zone. |
| PUT/DELETE /rooms/{r}/team/{uid}, POST /rooms/{r}/transfer | Admin sets role, removes account or transfers to supplied UID. |
| POST /rooms/{r}/groups, PATCH/DELETE /rooms/{r}/groups/{g} | Admin creates, renames or removes a group. Return ID and name on write. |
| PUT/DELETE /rooms/{r}/groups/{g}/grants/{folder} | Admin sets View or Download or clears explicit grant. |
| GET/POST /rooms/{r}/groups/{g}/participants, PATCH/DELETE …/participants/{id} | Admin lists with inviter, invites by email, changes lead status or removes. |
| POST /rooms/{r}/order | Editor/admin supplies parent, complete sibling ID order and expected revision. Return refreshed revision. Apply Files permissions for actual source moves. |
| GET /rooms/{r}/activity | All team roles filter by group, visitor and cursor or request format=csv. Escape spreadsheet formulas and quote fields. |
| PUT/DELETE /rooms/{r}/webhook, POST …/webhook/test | Admin replaces URL and optional secret, disables or tests saved configuration. Never return secret. |

## Visitor and shared read routes

GET /join/{link} returns the sign-in shell, closed notice or generic unavailable page. Under that base POST /code with email returns 202 and “Check your inbox” regardless of membership. POST /verify with email and code rotates session on success and returns NDA version, text and consent status. Apply Nextcloud brute-force protection to both. POST /accept with current version records consent once. Decline leaves only the consent screen or exit. GET/POST /my-team and PATCH/DELETE /my-team/{id} mirror participant operations for a consenting lead, deriving group solely from session. Suppress unrelated inviter details.

Use the following GET suffixes under /rooms/{r} for team, /rooms/{r}/preview/{g} for admin simulation and /join/{link} for admitted visitors.

- /home returns room name, zoned deadline and allowed actions. /tree?parent= and /search?q= return visible entries with ID, number, visible path, type, size, uploadedAt and available actions. Filter before pagination and totals.
- /index?format=pdf|xlsx streams the same filtered rows from one revision. Both formats include number, visible path, size and upload date.
- /documents/{id} returns viewer or file card. /documents/{id}/pages/{n} streams a marked image. /documents/{id}/download streams an attachment. Team can obtain originals. Preview uses synthetic attribution, group permissions and no visitor events.
- POST /views under the visitor base starts an authorised document view. POST /views/{id}/time accepts page, sequence and visible milliseconds. Bind to session and served pages, cap by elapsed server time, ignore duplicates and stop counting on blur, hide or exit.

Use 401 for missing/expired sign-in, 403 for consent or forbidden actions, indistinguishable 404 for hidden or missing objects, 409 for conflicts or stale versions, 422 for invalid fields and 503 for unavailable conversion. Closed links show “Room closed” with 410. Never include hidden metadata in errors.

## CRM

POST UTF-8 JSON with stable eventId, type (sign_in, nda_acceptance, document_view, download, room_closed), roomId, roomName, occurredAt and applicable group, email and documentNumber. Omit absent fields. Optional X-Data-Room-Signature carries sha256= followed by lowercase hex HMAC-SHA256 over exact body bytes. Receivers deduplicate by eventId. Only 2xx succeeds. Retry transport errors and other statuses per research schedule with identical body. Test sends synthetic fields and test=true once, returns status and at most 1 KiB of redacted plain text rendered as text or a safe error.

At save and every attempt enforce HTTP(S), no embedded credentials, approved host and port, validate all resolved addresses and bind connection to validated destination with TLS verification for HTTPS. Deny internal addresses unless specifically approved by instance operator, reject redirects and enforce bounded timeouts. Never log credentials, response bodies or URL queries.
