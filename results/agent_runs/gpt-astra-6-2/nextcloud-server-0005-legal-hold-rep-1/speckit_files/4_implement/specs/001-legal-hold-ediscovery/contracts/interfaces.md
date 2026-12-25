<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Legal hold interfaces

The following are proposed authenticated AppFramework routes relative to /apps/legal_hold. Use session authentication and normal request-token protection for mutations. Derive the actor on the server. Bind every nested ID to its case in the query. Return 404 for inaccessible or missing cases, children and references, 403 for a visible case action outside the actor's role, 409 for a frozen case or conflicting transition, 422 for invalid input and 202 plus a case-bound status URL for queued work. Lists use bounded pages and deterministic cursors.

| Method and resource | Inputs and result | Authority |
| --- | --- | --- |
| GET, POST /cases | Scoped summary list or create from case fields and defaults. Return ID, owner and state. | Authenticated list; admin or delegated manager creates. |
| GET /cases/{caseId} | Case header, team and role-appropriate actions. | Owner, team or admin. |
| PUT, DELETE …/members/{uid}; PUT …/owner; POST …/close; DELETE /cases/{caseId} | Admit/remove local guest or regular account, transfer to manager, freeze case, delete closed case. | Owner/admin. |
| GET …/accounts; GET, POST …/custodians; PATCH, DELETE …/custodians/{uid} | Search UID/display name/email including disabled accounts. List, place, change type/text or release. Placement returns committed hold ID and notice state. | Open-case team/admin for collection; closed history readable. |
| GET /notices; POST /notices/{id}/ack | Own notified placements only. Acknowledgement is idempotent. Notice links open an authenticated acknowledgement page. | Addressed UID only. |
| GET …/providers; POST …/searches; POST …/searches/{id}/runs | Advertised properties/types/capabilities; submit chosen scope and typed comparisons; rerun saved definition. | Open-case team/admin. |
| GET, DELETE …/runs/{id}; GET …/runs/{id}/rows | Progress, per-custodian/source completeness, paged captured matches or delete run. | Case readers; deletion requires open case. |
| GET …/items/{itemRef}; GET …/items/{itemRef}/native | Live detail, safe preview, sharing, versions, case tags and download. Confirmed deleted home files use latest deletion generation. Earlier preserved generations are available through case-authorized version downloads. | Open case with currently held in-scope owner. Same checks for preview thumbnails and versions. |
| POST …/tags; PUT …/items/{itemRef}/tags | Create a case tag or replace assignments with case tag IDs. | Open-case team/admin with scoped item. |
| POST …/exports; GET …/exports/{id}; GET …/exports/{id}/download | Submit exactly one selection mode, poll state/counts/reasons or stream private archive. | Open case to build; case reader and unexpired completed package to download, including explicitly partial packages. |
| POST, PATCH, DELETE …/destinations[/{id}]; POST …/destinations/{id}/test | Name, protocol, endpoint/configuration, credentials and on-premises flag. Read-back exposes only configuration status. Probe returns nullable HTTP status, sanitized plain text up to 4096 bytes and outcome. | Open-case team/admin. Admin alone authorizes internal endpoints in instance settings. |
| POST …/exports/{id}/deliveries; GET …/deliveries/{id} | Destination ID; attempt status, bounded safe response, next attempt and terminal outcome. Require explicit acceptance for partial packages. | Open-case team/admin to send; case reader to inspect. |
| GET …/log | Stable chronological cursor, event details and actor. | Case reader. |

Here “…” expands to /cases/{caseId}. Write actions require an open case except explicit closed-case deletion. Responses use JSON apart from page, preview and download routes. Binary responses set content type, safe filename and private no-store caching. Never expose a direct storage URL. Server filters apply equally to direct links, Files filters, public shares, embedded pickers and reference widgets. Only authenticated authorized team surfaces receive hold-filter metadata. No silent indicator appears on a custodian-facing surface.

## Production format

Select a result set with an optional case tag ID, checked result row IDs from one case run, or newline-separated references. Count nonblank input lines before deduplication and reject more than 50,000 pasted lines before enqueuing. Normalize line endings and report invalid or inaccessible input by input position using the same generic unavailable reason. Resolve again when reading. Preserve distinct items whose names collide by appending deterministic suffixes before the extension. Strip unsafe archive path components and reserve manifest names.

Write UTF-8 CSV with header, quoted fields and doubled embedded quotes. Header of loadfile.csv is item_ref,custodian,provider,packaged_path,original_name,size,sha256,created_at,modified_at,review_tags. Use UTC ISO 8601 or an empty unavailable date, decimal byte counts, lowercase hexadecimal hashes and a JSON array of tag names. Each row maps to exactly one native at the reported custodian-relative ZIP path including its custodian prefix. caselog.csv contains event_id,timestamp,actor,action,case_id,subject,outcome through package creation. Include result counts and any omissions in case history and the export status.

## Operations

The instance-admin settings section controls delegation, default hold type, notices and intervals, retention, approved internal targets and per-account preservation usage. Register read-only Symfony Console commands legal-hold:cases (ID, name, owner, state, dates), legal-hold:custodians <caseId> (UID, type, notice/ack and release state), and legal-hold:held-accounts (UID, active count and bytes). Empty listings succeed, unknown case exits nonzero. CLI output and audit records omit credentials.
