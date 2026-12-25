<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->
# Legal hold interfaces

## Authenticated application

Use AppFramework routes below /apps/legal_hold, session authentication, CSRF protection on writes and private no-store responses. Serve the menu and case list at GET /. Serve GET /cases/{caseId}/items/{itemRef} directly with the same checks as item data. Encode each path segment once. Parse exactly provider:uid:id with canonical providers files, calendars, contacts and positive decimal IDs. Percent-escape delimiters inside UID before composing the reference. Reject malformed escapes and ambiguous encodings.

JSON routes below /api use C for /cases/{caseId}. Return 200 for reads/updates, 201 for creation, 202 with job ID for queued work, 204 for deletion, 400 for malformed input, 401 for missing session, 404 for inaccessible resources, 403 for disallowed actions on visible cases and 409 for frozen or stale state. Lists return items and nextCursor bound to scope. Reauthorize on every page.

| Routes | Inputs and results |
|---|---|
| GET/POST /cases, GET/DELETE C, POST C/close | List visible cases or create from case fields in [model](../data-model.md). Detail includes effective permissions. |
| PUT/DELETE C/members/{uid}, PUT C/owner | Local member or new manager UID. Return refreshed team. |
| GET C/accounts?q=, GET/POST C/holds, PATCH/DELETE C/holds/{id} | Paginated local directory, hold summaries, batch of UIDs with optional modes/text, mode change or release. Return per-account outcomes and delivery/ack times. |
| GET /notices/{id}, POST /notices/{id}/ack | Active recipient only. Email opens authenticated confirmation. Both channels show case name, matter number, hold start, text and Acknowledge. Return first acknowledgement time. |
| GET C/sources, POST C/searches, GET/DELETE C/searches/{id}, POST C/searches/{id}/rerun | Return supported filters and selectable properties per source. Accept all or UID list and per-source filters. UTC date ranges use inclusive start and exclusive end. Reject unsupported combinations. Return progress, grouped snapshot rows and per-UID/source failure or truncation reasons. |
| GET C/items/{ref} with optional /preview, /native or /versions/{version}, PUT/DELETE C/items/{ref}/tags/{tag} | Resolve owned current item or last eligible pre-deletion file. Return reference, provenance, selectable and detail fields, available path, owner, dates, size, digest, shares, versions and case tags. Stream safe preview or attachment after repeating checks. |
| POST C/exports, GET C/exports/{id}, GET C/exports/{id}/download | Exactly one of search ID with optional tag, checked result IDs or newline references. Count nonempty lines before deduplication, reject over 50,000 before collection. Validate entire scope before packaging. Return status, count, unavailable items, expiry and delivery history. |
| GET/POST C/destinations, PATCH/DELETE C/destinations/{id}, POST C/destinations/{id}/test, POST C/exports/{id}/deliveries | Use model fields and write-only WebDAV username/password, S3 access key/secret or Relativity token. Deliver by destination ID. Return attempt state and sanitized response. |
| GET C/log, GET/PUT /settings, GET /usage | Ordered audit cursor, admin configuration and admin bytes per UID. Delegated grants use server settings. |

Owners and admins govern team, transfer, close and delete. Admins and delegates create. Only owners and members operate, including guest members. Outside admins can inspect cases, logs and individual evidence. Only team and admins read snapshots and history. Ready archive downloads require team membership. Closed cases allow these historical reads and unexpired team downloads plus owner/admin deletion only. Notice rights confer no case access. Files exposes a scoped classification filter only for authorized case managers, with no ordinary tag enumeration, editing or public widgets.

## Provider and production boundaries

Source adapters expose capabilities, page(UID, filters, cursor) returning rows, next cursor and completeness reason, and resolve(UID, ID) returning verified owner, metadata and native stream. Restrict Files to local home, calendars to owned appointments and contacts to owned cards. Use native ICS and VCF. A repeated cursor, lost capability or backend cap marks incomplete. Never substitute preserved content for a permission failure.

ZIP contains caselog.csv through creation sequence (time, actor, case, action, subject, outcome), loadfile.csv and one native per distinct reference. UTF-8 CSV with header, comma delimiter, doubled quotes and CRLF. Load columns in order are reference, custodian, provider, path, original_name, byte_size, sha256, created, modified, tags. Use ISO UTC dates, blank unavailable dates and JSON tag arrays. Path equals actual relative ZIP member under escaped custodian, retaining safe directory structure. Escape traversal and absolute components and suffix collisions deterministically by reference digest. Hash exact native bytes.

Authenticate WebDAV PROPFIND then PUT, S3 HeadBucket then signed PutObject or multipart, Relativity workspace probe then configured upload and receipt check. Require verified HTTPS, approved port, origin, network and path on each hop. Pin validated DNS answers, reject mixed unauthorized addresses, bound redirects to three, rebuild credentials only for explicitly trusted audiences and require method-preserving upload redirects. Return status and up to 4096 bytes of allowlisted sanitized text or generic connection error. Never persist raw bodies, headers or secrets. Retry transient failures after 1, 2, 4 minutes doubling to one hour maximum within 24 hours. Verify remote receipt before retrying ambiguous results. Stop on terminal errors or revoked scope.

## Operations

Read-only administrative commands print case IDs, names and status via `occ legal-hold:cases`, UID, mode and dates via `occ legal-hold:custodians <caseId>`, and distinct UID, active count and bytes via `occ legal-hold:held-accounts`. Unknown case returns nonzero.

With explicit telemetry consent only, emit open case count, distinct active UID count, preserved bytes, median elapsed milliseconds by source, incomplete custodian-search pairs divided by searched pairs (zero if empty), and delivery counts by type. Use completed work in the reporting interval and current gauges. Exclude identifiers, free text and item data.
