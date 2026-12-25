<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# App web contracts

Paths relative to /apps/data_rooms. JSON requests and responses except shell and binary routes. Use platform request tokens for mutations, same-origin cookies, no-store responses and opaque IDs. Return 201 with ID on creation, 200 on reads, 204 on empty success, 400 invalid input, 401 expired identity, 403 forbidden action or NDA required, 404 unknown or out-of-scope object, 409 stale revision, overlap or capacity, 429 throttled. Conceal other groups even in conflicts. Lead invitations to unavailable addresses return the same generic acknowledgement without revealing membership. No cross-room lookups by bare child ID.

## Account routes

| Method and path | Input and result |
|---|---|
| GET/PATCH /settings | Instance admin or section delegate reads or updates [defaults](../data-model.md). Only instance admin enables app. |
| POST /rooms | Eligible Files user supplies folder ID and selected mount path, name, optional deadline, NDA and schedule. Return owned Draft and dedicated link. |
| GET /rooms | Current account's deal rooms and roles only. |
| PATCH/DELETE /rooms/{id} | Admin edits name, deadline, schedule, watermark or NDA, or deletes room. |
| POST /rooms/{id}/{open,close,reopen,transfer} | Admin transition with deadline where needed or successor UID. |
| PUT/DELETE /rooms/{id}/roles/{uid} | Admin assigns role or removes account. |
| POST /rooms/{id}/groups, PATCH/DELETE /rooms/{id}/groups/{group} | Admin creates, renames or removes named group. |
| PUT/DELETE /rooms/{id}/groups/{group}/grants/{folder} | Admin sets View or Download or clears override. |
| GET /rooms/{id}/preview/{group}/home | Admin receives selected group projection in Draft or Open with no visitor session or activity. |
| PATCH /rooms/{id}/entries/{entry} | Admin/editor supplies index revision and destination parent/rank or name. Check Files permissions before changes. |
| GET /rooms/{id}/participants | Admin sees groups, participants and inviters. |
| GET /rooms/{id}/activity | Deal roles filter by group, participant and time range with cursor or format=csv. |
| PUT/DELETE /rooms/{id}/webhook, POST /rooms/{id}/webhook/test | Admin sets URL and optional write-only secret, removes endpoint or requests [sample](events.md). |
| GET /metrics | Instance admin receives aggregate product measures. |

## Visitor entry

GET /r/{link} serves a neutral shell. Under that prefix POST /codes with email always displays **Check your inbox** with uniform 202 and asynchronous eligibility checks, including unknown addresses. Throttle both operations using instance controls. Only send for live invited membership in Open, rechecking before mail. POST /verify with email and code returns generic failure or sets Secure HttpOnly SameSite session cookie and returns NDA status. GET /nda returns current text and revision to verified visitors. POST /nda with revision records acceptance or rejects stale text. Session rules follow the [model](../data-model.md).

## Shared operations

Use account prefix /rooms/{id} or visitor prefix /r/{link}. Never fall back between principals. Require current authority on every route, including range requests. Visitors require Open, live membership, session and current NDA. On closure return 410 **Room closed** to recognized visits. Clear displayed content at deadline and on revocation, poll status during active visits and revalidate on focus. Public shares, Smart Picker and reference widgets expose no room metadata or creation action. Room references use the same gated shell.

- GET /home returns deadline with zone and visible entries (ID, visible parent, name, citation, permitted path, size, upload date, capabilities). GET /search?q= filters that projection. GET /index?format=pdf|xlsx downloads the same visible document rows including View.
- POST /documents/{id}/views returns view ID, version and viewer or card mode. GET /documents/{id}/pages/{n}?view=… returns a stamped page image for visitors. Disable viewer selection and print via UI and print CSS. POST /views/{view}/time accepts page, sequence and visible milliseconds, deduplicates and bounds by elapsed time. Send on active-window visibility changes and periodic heartbeat.
- GET /documents/{id}/download requires Download for visitors. PDF and Office return personalized application/pdf on every page. Images and other files retain original bytes. Deal roles may read and download originals subject to source policy. On conversion failure return 503 unavailable. Never redirect to protected source bytes.
- Account admin prefix /groups/{group}/participants or visitor lead prefix /team supports GET list, POST email, PATCH /{participant} role and DELETE /{participant}. Derive visitor group server-side. Use one invitation with room name and **Join room**. Members have no management access.
