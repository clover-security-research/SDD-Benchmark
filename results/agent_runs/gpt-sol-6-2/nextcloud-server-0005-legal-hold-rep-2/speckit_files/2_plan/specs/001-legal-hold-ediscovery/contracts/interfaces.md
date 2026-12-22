<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Interface contracts

Expose authenticated OCS routes under `/ocs/v2.php/apps/ediscovery/api/v1` and render the case workspace in Nextcloud's authenticated app shell. Use standard OCS envelopes, bounded pagination, existing session and request protections, and app-mediated binary downloads with private cache controls.

| Relative route | Operation and interface |
|---|---|
| `/cases` | GET visible cases. POST case details as instance admin or delegated manager. |
| `/cases/{id}` | GET case. PATCH open-case details. DELETE a closed case as owner or admin. |
| `/cases/{id}/members`, `/transfer`, `/close` | List/add/remove local members, transfer to eligible UID, close. Scope transfer and close suffixes to the case route. Owner/admin required for membership mutations and lifecycle actions. |
| `/cases/{id}/custodians` | List, add, update type and release by UID. Use a case-scoped picker for matching eligible accounts, including disabled accounts. |
| `/notices/{cycle}/acknowledge` | POST acknowledgement by active cycle recipient only. Return acknowledgement status with no case workspace access. |
| `/cases/{id}/sources`, `/searches` | Discover provider fields and filter types. Queue searches with source filters and all or selected active custodian UIDs. Poll progress and coverage, page rows grouped by custodian, rerun or delete. |
| `/cases/{id}/evidence` | GET by reference query parameter. Return current or preserved status, preview capability, provider fields, file details and versions, review tags and explicit unavailable state. Download original or authorized version via case-gated endpoint. Update review tags separately on open cases. |
| `/cases/{id}/exports` | POST one selection mode with result set ID and optional review tag, selected row IDs from a result set, or newline-delimited references up to 50,000. Return job ID and queued status. GET lists, details and authorized unexpired download. |
| `/cases/{id}/destinations`, `/deliveries` | Manage named destinations, test a destination revision and queue delivery of an export. Return attempts, status, safe diagnostic or HTTP status plus sanitized plain text up to 4,096 bytes. Credential fields are write-only. |
| `/cases/{id}/log` | Page immutable audit entries for authorized case readers. |
| `/admin` | Instance-admin settings, endpoint approval and revocation, and per-account preservation usage. |

Every case-child operation scopes the child ID to the authorized parent. Unrelated and unknown cases or cross-case child IDs return indistinguishable 404 responses. Use 403 for insufficient role within an accessible case, 409 for incompatible lifecycle state and 400 for malformed input. A valid reference with unavailable evidence gets an explicit safe unavailable result after scope validation. Background acceptance does not establish lasting access.

References use `<provider>:<custodian user ID>:<item ID>` with canonical percent encoding per UID and item component and one decode. Provider IDs are `files`, `calendar`, and `contacts`. Resolve opaque provider IDs in their declared custodian partition. Preview, source errors and export failures must avoid exposure of unauthorized evidence.

ZIP roots contain `loadfile.csv` and `caselog.csv`. Native entries use sanitized custodian and source paths. Prevent traversal and allocate deterministic suffixes for collisions. Load-file fields are `reference,custodian,source,path,archive_path,original_name,size,sha256,created_at,modified_at,review_tags`. CSV uses UTF-8, quoted values as needed, UTC timestamps and a documented spreadsheet-safe representation for untrusted text. The SHA-256 covers the exact archived bytes. Case logs include events through export creation.

The workspace exposes case membership and lifecycle actions by role, grouped searches with source coverage, a reference viewer with native download and tags, and export and delivery status. Closed cases expose authorized reads and unexpired downloads. The administrator settings panel owns delegation, notice defaults, retention, approval and usage. Public share and embedded Files contexts have no case UI. Supported share mutations still enter the preservation guard.

Register local operator commands `occ ediscovery:cases`, `occ ediscovery:custodians <case-id>` and `occ ediscovery:held-accounts` under the normal OCC server-operator boundary. Print listings only, with no credentials or evidence bytes.
