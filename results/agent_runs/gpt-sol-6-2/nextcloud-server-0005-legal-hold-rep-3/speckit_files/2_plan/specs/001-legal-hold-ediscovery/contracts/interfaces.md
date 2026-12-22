<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->


# Interface contracts — Legal Hold and eDiscovery

Proposed OCS v2 routes under `/ocs/v2.php/apps/files_legalhold/api/v1`. JSON responses use the standard OCS envelope. Browser writes use authenticated Nextcloud sessions and CSRF protection. Streaming routes use the corresponding authenticated app controllers. List calls use bounded cursor pagination and stable ordering. Long-running submissions return a job identifier and initial state. Return generic 404 for inaccessible case or out-of-scope reference, 400 for invalid input, 409 for lifecycle conflicts and 410 for an authorized expired export. Never send private filenames or diagnostics before authorization.

| Method and resource | Input and result |
|---|---|
| GET/POST `/cases` | List authorized summaries or create from name, matter number, description and default hold type. Return case ID, owner and lifecycle dates. |
| GET/PATCH/DELETE `/cases/{case}` | Read authorized record, edit open metadata or delete eligible closed case. Explicit POST actions `/close` and `/transfer` take effect under the case policy. |
| GET/PUT/DELETE `/cases/{case}/members[/{uid}]` | List members or add/remove local account. Mutations require owner or instance admin. |
| GET `/cases/{case}/accounts?q=...` | Scoped local lookup by name, email or UID, including disabled accounts. |
| GET/PUT/DELETE `/cases/{case}/custodians[/{uid}]` | List preservation and notice status, place/update hold with optional type and notice text, or release it. |
| POST `/notices/{notice}/acknowledge` | Resolve only for authenticated recipient and current notified generation. Repeated acknowledgement is idempotent. Email and in-app actions lead to confirmation. |
| GET `/cases/{case}/sources` | Installed provider capability descriptors, supported filters and unavailable reasons. |
| GET/POST `/cases/{case}/searches` | List or enqueue custodians, providers and validated filters. Per-search GET returns progress and coverage, `/results` returns grouped pages, POST `/rerun` queues a new search and DELETE removes a search. |
| GET `/cases/{case}/item?reference=...` | Current authorized details, selectable properties, available versions, share details, reference and tags. Authenticated preview, version and original streaming use the same scope check. |
| GET/POST `/cases/{case}/tags`; PUT `/cases/{case}/item/tags` | List/create labels and replace a reference's tag set. |
| GET/POST `/cases/{case}/exports` | List or submit one selection mode of search ID with optional tag, selected result rows, or up to 50,000 newline-separated references. Per-export GET returns progress, expiry and paged item outcomes. `/download` streams the retained ZIP. |
| GET/POST `/cases/{case}/destinations`; PATCH/DELETE `/destinations/{destination}` under the case | Manage name, type, endpoint, on-premises flag and write-only typed credentials. POST `/test` reports safe connectivity, POST `/approve` records admin approval of current private endpoint revision. |
| GET/POST `/cases/{case}/exports/{export}/deliveries` | List attempts or enqueue a destination revision. Return state, attempt count, next retry and up to 4 KiB of sanitized diagnostic text. |
| GET `/cases/{case}/activity` | Paginate ordered actor, time, action, subject and outcome history. |

Closed cases permit authorized historical reads and unexpired downloads. Live resolution, collection, tags and delivery need an open case. Instance admins can configure delegated group, notice defaults, reminders and export retention through an admin settings section and inspect account usage there.

## References and production

Canonical form is `<provider>:<custodian UID>:<opaque item ID>`. Split at the first two delimiters and preserve the complete third part. Use provider IDs `files`, `calendar` and `contacts`. Compare the UID against current case scope and stored account incarnation before fetching. Since the public format has no incarnation field, reserve previously observed reference bindings and reject ambiguous reuse across account incarnations. Missing in-scope items yield an explicit unavailable outcome. A held deleted file resolves to its latest deletion-time copy via immutable identity.

ZIP entries use safe relative `<custodian>/<path>` names, reserved manifest names and deterministic collision suffixes. Normalize separators and reject traversal and absolute entries. `loadfile.csv` columns are reference, custodian, provider, path, original name, size, SHA-256, created UTC, modified UTC and review tags. `caselog.csv` includes sequence, UTC time, actor, action, subject and outcome through the export creation event. Escape spreadsheet formula prefixes on user-controlled display fields and preserve machine-readable reference and path mapping. Partial exports expose item failures in the status view.

## Destination policy

WebDAV uses a scoped authenticated PUT. S3-compatible requires endpoint, bucket/prefix and scoped signing credentials. Relativity requires endpoint, workspace/import configuration and OAuth credentials for the configured deployment. Use a stable remote operation key for retries and reconcile an ambiguous completion before repeating a write/import. Accept success only after remote acceptance or completed import. Retry transient network failures, 429 and eligible 5xx with bounded backoff. Permanent errors, revocation, expiry and the 24-hour deadline terminate attempts. Test and transfer share the same endpoint and redirect authorization. Credentials and raw untrusted response bodies stay out of admin audit, case events and API payloads.

## OCC

- `occ legalhold:cases [--status=open|closed] [--output=json]`
- `occ legalhold:custodians <case-id> [--output=json]`
- `occ legalhold:held-accounts [--output=json]`

Run under the instance administrator's server-side OCC access. Output includes stable IDs and scoped status/usage fields. Credentials, native paths and notice text are omitted.
