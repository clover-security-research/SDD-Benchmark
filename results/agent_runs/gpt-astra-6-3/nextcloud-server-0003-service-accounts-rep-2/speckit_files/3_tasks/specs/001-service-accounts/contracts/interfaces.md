<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Proposed interfaces

Use OCS v2 JSON under /ocs/v2.php/core/service-accounts/v1 with OCS-APIRequest and the usual ocs.data envelope. Require HTTPS, authenticated human settings sessions with normal CSRF protection and sensitive action confirmation where applicable. Validate before mutation. Return 200 on success, 400 invalid input, 401 invalid credentials, 403 forbidden, 404 unavailable target, 409 stale/conflicting state, 507 insufficient space. Never echo secrets in errors. Use no-store for issuance and private files. Return UTC epoch seconds and opaque string IDs. Paginate collections by cursor.

A means instance admin, D section delegate, M effective manager, I active integration bound to the requested UID. A includes routine rights. D alone sees metadata and assignments only. I may read its own account summary and use delivery with unrestricted credentials. Limit scoped I to explicitly permitted file operations and native self-rotation. Deny unlisted access.

| Method and path | Caller and payload → result |
| --- | --- |
| GET/PUT /policy | A, full policy per data model → validated snapshot |
| GET/POST /accounts | A/D list all, M list own. A/D create with uid, displayName, description, managerUsers, managerGroups → summary |
| GET /accounts/{uid} | A/D/M → summary, owners, groups, direct shares. I → own summary only |
| PUT /accounts/{uid}/managers | A/D, both manager arrays → effective owners |
| POST /accounts/{uid}/convert | A, same manager arrays → preserved UID and inventory count |
| PUT/DELETE /accounts/{uid}/groups/{gid} | A/M subject to sharing and privileged membership rules → memberships |
| POST /accounts/{uid}/disable or DELETE /accounts/{uid} | A/M disable, A alone delete → confirmation |

Remaining relative routes use /accounts/{uid} as prefix unless marked otherwise.

| Method and path | Caller and payload → result |
| --- | --- |
| GET/POST /tokens | A/M list inventory fields from data model excluding provider internals, or submit name, lifetimeDays (positive integer within cap), optional scopes → inventory item plus secret once |
| POST /tokens/{id}/renew or DELETE /tokens/{id} | A/M → updated deadline or deletion confirmation |
| POST /codes | A/M, count default 1 → printable address, UID, six-digit string, remaining places and expiry. Replaces prior code |
| POST /pair | Public, code string and nonblank deviceName at supplied server and UID → tokenId, appPassword, expiresAt once. Generic denial for unavailable account/code. Apply native abuse controls independently of invitation counters |
| GET/PUT /delivery | A/M/I, url or null to clear → sanitized registration and setter |
| POST /delivery/test and GET /delivery/history | A/M/I → sample attempt or paginated safe attempts |
| PUT /scanning | A/M, enabled and groupIds → saved settings |
| POST /scans/upload | I with Files write, multipart recipient, filename and file → id and actual name |
| POST /scans/recent | I with Files read, recipient → up to five id, name, size, mtime and thumbnail references |
| POST /scans/preview or /scans/print | I with Files read, recipient and fileId → binary thumbnail or attachment, outside OCS envelope |

Recipient is exactly one username or badge, passed in body. Require current authorization for every thumbnail. Never expose recipient paths or user lookup lists. Device verifies the person and clears local state between sessions.

## Compatibility and outbound delivery

- Keep POST /ocs/v2.php/core/apppassword/rotate and its apppassword response. Derive credential solely from authenticated app password. Preserve existing clients and native DAV grant checks.
- Add php occ user:convert-service <uid> --manager=<human-uid> with repeatable manager option. Trusted server operator only. Print UID and count on success, diagnostic to stderr and nonzero on failure. No secret output.
- POST HTTPS JSON with eventId, type (rotation or test), tokenId, replacementSecret and expiresAt. Tests use synthetic values. Hub deduplicates by eventId, stages before 2xx and retries authentication after activation. Follow at most three approved redirects preserving POST. Retry failed attempts after 1, 5, 15, 30 then 60 minutes repeatedly until 24 hours. Block registration, tests and automatic sends when delivery is off. Reject URL credentials, fragments and sensitive query parameters. Limit capture to first 4 KiB, redact before persistence, suppress unsafe or unparseable content and escape display.
- Expose admin-only GET /metrics at version root. Show totals and denominators defined in plan. Use existing profile and Files settings controllers for private badge (owner/admin) and own folder selection (owner). Show exposure warning before saving. Accounts and sharee responses add service flag and public description only.
