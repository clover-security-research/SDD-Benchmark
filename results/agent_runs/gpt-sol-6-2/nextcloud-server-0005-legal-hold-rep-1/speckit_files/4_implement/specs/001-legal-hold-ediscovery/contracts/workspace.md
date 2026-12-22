<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Workspace and integration contracts

## Authenticated workspace

Use same-origin AppFramework routes under `/apps/legal_hold`, with session authentication and standard CSRF protection for writes. JSON uses named resources and cursor pagination. Use case-specific navigation and links. Evidence preview and native streaming go through the same authorization policy as item detail. Public shares and embedded pickers have no legal-hold indicators or evidence routes.

The paths below are relative to the app mount. Case children are relative to `/cases/{caseId}`.

| Resource | Methods and payload |
| --- | --- |
| `/cases`, `/cases/{caseId}` | GET list or detail, POST create with case fields, PATCH case metadata by owner, DELETE closed case. |
| `/close`, `/transfer` | POST close, or POST transfer with eligible owner UID. |
| `/members`, `/members/{uid}` | GET roster, POST UID, DELETE membership. |
| `/account-picker` | GET paginated, case-scoped local accounts by UID, display name or email. Restrict membership-picker queries to membership managers and custodian-picker queries to case staff. |
| `/custodians`, `/custodians/{uid}` | GET roster and acknowledgement summary, POST UID with optional hold mode override, PATCH mode, DELETE to release. |
| `/notices/{cycleId}/acknowledge` | App-relative signed-in acknowledgement action. GET confirms without changing state. POST acknowledges idempotently for the intended custodian and active cycle. |
| `/searches`, `/searches/{id}` | POST scope, provider filters and columns, GET status or list, DELETE saved result. POST `/searches/{id}/rerun` uses stored criteria and resolves scope anew. GET `/searches/{id}/rows` returns paginated rows grouped by custodian. |
| `/item`, `/item/preview`, `/item/native`, `/item/versions` | GET with a URL-encoded `reference` query. Detail returns current metadata, available version and preview descriptors, and case tags. Native and version content use authorized streaming and private cache controls. |
| `/item/tags` | POST or DELETE with reference and tag. |
| `/exports`, `/exports/{id}`, `/exports/{id}/download` | POST one selection form consisting of result-set ID with optional tags, checked references or pasted references. GET list, status or unexpired ZIP. Return a safe per-reference failure report for unsuccessful collection. |
| `/destinations`, `/destinations/{id}`, `/destinations/{id}/test` | GET redacted records, POST create, PATCH revision, DELETE, or POST authenticated test. Admin settings provide an approval and revocation action scoped to the bound destination revision. |
| `/deliveries`, `/deliveries/{id}` | POST with export and destination IDs, GET progress and latest diagnostic. |
| `/log` | GET paginated case audit entries. |

Owners and members can work on open cases. Only owners and instance admins manage membership and lifecycle. Instance admins see all case summaries and logs, and evidence requires owner or member status. A closed case allows authorized read-only evidence review and archive downloads within their availability windows. Tags, searches, exports and deliveries cannot be changed after closure.

Use `201` for created synchronous resources, `202` with job ID for accepted background work, `400` for malformed input, and `409` for invalid lifecycle transitions visible to the caller. Use a uniform `404` for inaccessible case or out-of-scope evidence so identifiers do not disclose existence. For an authorized, known item, report unavailable content with a safe code. Validate candidate references before reading any metadata or content, regardless of the selection method.

## Evidence and destinations

- A reference consists of provider, custodian UID and opaque item ID, separated by two colons. Preserve exact identity in the viewer and CSV. Verify the provider and custodian scope at each use and recheck provider ownership. Resolve live evidence first, with a Files deletion-copy fallback.
- ZIP entries live under sanitized custodian and evidence paths. `loadfile.csv` contains `reference,custodian,source,path,original_name,size,sha256,created_at,modified_at,review_tags`. The path matches the final archive entry and its hash covers the exact native bytes. Encode tags as a JSON array inside the CSV cell. `caselog.csv` contains sequence, actor, action, subject and time through the export watermark.
- All outbound adapters enforce the same destination approval and credential policy. WebDAV uploads a ZIP resource, S3 writes an object, and Relativity submits the ZIP to a configured archive ingestion endpoint. Use a stable upload identity and expose the remote outcome without secrets. Connection tests report HTTP status and up to 4 KiB of sanitized inert text or a safe connection error. Expired archives and revoked access or approval prevent another attempt.

## Administration and providers

- Admin settings cover delegation, default mode and notice text, reminder cadence and retention. Defaults are 14 days before acknowledgement, 90 days after and 30 days of export retention. Show preserved usage by account.
- Admin-only commands `occ legal-hold:cases`, `occ legal-hold:custodians <case-id>` and `occ legal-hold:held-accounts` list case metadata, roster or held-account usage. Scope CLI output to those fields.
- Account-scoped search adapters expose capability descriptors, paginated search, current metadata and optional content. Distinguish unavailable, unsupported capability and incomplete collection per source. The Files retention integration queries eligibility before deletion and exposes restricted markers only through the authorized case context.
