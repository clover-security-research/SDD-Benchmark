<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Legal hold interfaces

## Web and commands

Authenticated AppFramework routes under `/apps/legal_hold`. Serve Vue pages at root and `/cases/{caseId}/items/{itemRef}`. JSON operations below use `/api/v1` beneath the app root. Require session, CSRF protection on mutations and server-side policy before lookup or effects. Return 200 for reads, 201 for creation, 202 with job ID for queued work, 204 for deletion, 400 for invalid input, 403 for forbidden operations on visible cases, indistinguishable 404 for hidden or missing resources and 409 for stale revisions or closed writes.

| Operation | Contract |
|---|---|
| GET/PATCH /settings | Instance admin reads or changes defaults, groups and approved boundaries and sees preserved bytes by UID. Delegated section links managers to case creation only. |
| GET/POST /cases | List visible summaries or create from case fields in the model as admin or delegated manager. |
| GET /cases/{id}, GET /cases/{id}/log | Owner, member or admin. Return case details and cursor-paged events respectively. |
| PUT/DELETE /members/{uid}, POST /transfer, POST /close, DELETE case | Paths relative to case hereafter. Owner/admin only. Validate local accounts including guests and eligible manager target. Delete only closed cases. |
| GET /accounts?q=, PUT /custodians, PATCH/DELETE /custodians/{uid} | Search local UID, display name or email including disabled accounts. Accept list of UIDs with optional mode and case notice. Return per-account placement, channel and acknowledgement states. Same placement is idempotent. |
| POST /api/v1/notices/{id}/ack at app root | Only authenticated recipient of current active notified revision. Email link opens confirmation. GET has no side effect. |
| GET /providers, POST/GET /sets, GET/DELETE /sets/{set}, POST /sets/{set}/rerun | Return property definitions. Accept all or selected custodians, source IDs and typed per-source filters including date bounds. Return grouped paged rows and coverage reasons. |
| GET /items/{ref}, GET /items/{ref}/original, PUT/DELETE /items/{ref}/labels/{name} | Return details and safe preview, attachment stream or updated case label state. |
| POST/GET /exports, GET /exports/{export}, GET /exports/{export}/download | Accept exactly one of set ID with optional label, checked references or newline text. Return status, counts, gaps, expiry and delivery history. |
| POST/GET /destinations, PATCH/DELETE /destinations/{dest}, POST /destinations/{dest}/test, POST /exports/{export}/deliver | Write fields per model, omit all credentials on read. Deliver takes same-case destination ID. Return attempt state per model. |

Operational routes require owner or member including guest. Admin alone has governance and log access. Closed cases allow historical reads and existing in-scope ZIP downloads only for otherwise entitled users. Revalidate user, role, case, placement generation and relevant revision at every job boundary. Scope every nested ID by parent. Never cache evidence publicly.

Admin shell commands return case ID, matter, owner and state via `occ legal-hold:cases`, UID, mode and notice state via `occ legal-hold:custodians <caseId>` and unique active UIDs and bytes via `occ legal-hold:held-accounts`. Unknown case exits nonzero.

## Evidence and protection

Parse one URL-encoded segment as provider:UID:itemID, splitting twice. Require canonical round trip, registered files, calendar or contacts source and current roster. Use get(uid,id) and readContent(uid,id) on that provider, checking returned identity and account association. Never resolve by path. Only confirmed home deletion with matching placement and latest pre-delete capture permits fallback. Expose all selectable and detail properties, availability errors, applicable path, owner, size, checksum, dates, shares, tags and versions. Never expose private storage links.

Protection query takes physical owner and home identity and returns protected or clear to trusted expiry and retention code. Refuse destructive work on indeterminate protection. Retention must skip protected nodes before deletion. Legal hold is a reserved read-only filter restricted to authorized managers within their cases. Never publish it in ordinary tags, activity, quota, errors or search. Notices include only addressed case name, matter, placement start, authored text and acknowledgement action.

## Production and destinations

Count pasted lines before deduplication, ignoring a final newline. Reject blanks, malformed or out-of-scope selections generically and reject over 50,000 before queuing. Batch validation without creating production artifacts. Preserve first occurrence order. Sanitize relative ZIP segments against traversal and reserved names, suffix collisions with stable selection ID. Use UTF-8 quoted CSV with escaped quotes. Loadfile name is `loadfile.csv` with columns reference,custodian,provider,archive_path,original_name,size,sha256,created,modified,review_tags. Store exact ZIP entry path under custodian, ISO dates, JSON tag list and digest of archived bytes. Include `caselog.csv` with event fields through collection completion. Log each collected reference and digest.

Use HTTPS. WebDAV uses username/password and authenticated PROPFIND then PUT. S3 uses access key/secret, signed bucket HEAD and signed object PUT with region from approved configuration. Relativity uses API token per [receiver decision](../research.md). Authenticate tests and uploads only within admin-approved origin, port, path and credential scope. Disable automatic redirects. Validate each hop including resolved addresses at connection time, pin vetted resolution, limit to five hops and explicitly approved regional/workspace mappings. Rebuild authorization only for approved targets. Private ranges require on-premises selection and explicit approval. Reject unsafe schemes, userinfo, downgrade and unapproved routes. Never change global HTTP defaults. Return HTTP status and at most 4096 bytes of escaped, redacted safe text, suppress unknown sensitive bodies. Keep credentials out of jobs, logs and archives.
