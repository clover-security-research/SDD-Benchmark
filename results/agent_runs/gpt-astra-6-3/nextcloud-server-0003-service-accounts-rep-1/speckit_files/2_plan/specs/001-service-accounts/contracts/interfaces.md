<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Proposed service account interfaces

Use OCS v2 JSON under `/ocs/v2.php/core/service-accounts`. Paths below are relative. Return standard OCS envelopes, UTC RFC 3339 times and opaque IDs. Require authenticated requests with existing CSRF protections except public pairing. Apply checks before lookup disclosure or mutation. Use 400 for validation, 401 for invalid credentials, 403 for denied actions, 404 for hidden resources, 409 for duplicates or stale state and 507 for insufficient space. Secret responses use Cache-Control no-store. Never put credentials in URLs.

Let A denote `/accounts/{uid}`. Operators are instance administrators or currently eligible assigned managers. Delegation uses IDelegatedSettings and AuthorizedAdminSetting only for directory operations. When globally disabled retain administrator inspection and policy control.

| Method and path | Caller and exchange |
|---|---|
| GET, PUT /policy | Instance admin reads or updates enabled, deliveryEnabled, maxDays, eligibilityMode and groupIds. Return effective policy. |
| GET /accounts, GET A | Admins and section delegates see directory and assignments. Managers see assigned records only. Own active integration sees its own summary. Return UID, displayName, description, status, origin and Service marker. |
| POST /accounts, PUT A/managers | Admin or delegate supplies managerUsers and managerGroups. Creation also requires uid, displayName and description. Return saved summary. |
| POST A/convert, DELETE A | Instance admin supplies assignments for conversion or deletes through ordinary user lifecycle. Return summary or deletion confirmation. |
| GET A/access, PUT or DELETE A/groups/{gid} | Operators list direct folder shares separately from memberships or change one membership. Require share-picker visibility and membership authority. Deny privileged escalation including through Accounts. |
| POST A/disable | Operator immediately suspends access and cancels pending work. |
| GET, POST A/tokens | Operators list inventory fields from the model or issue with name, optional scopes, readOnly and lifetimeDays. Default to Everything this account can reach. Only issuance returns secret. |
| POST A/tokens/{id}/renew, DELETE A/tokens/{id} | Operators renew or revoke. Return new deadlines or removal confirmation. |
| POST A/codes | Operator supplies optional capacity default 1. Replace previous code and return printable server URL, UID, six digits, expiry and capacity once. |
| POST /pair | Public device posts uid, code and deviceName to supplied server. Return tokenId, secret and expiresAt once. Uniform denial for invalid account or code. Count failures per invitation independently of IP. |
| GET, PUT A/destination, POST A/destination/test, GET A/attempts | Operators or own unrestricted integration read or replace single URL (null removes), send synthetic sample or page history. Return editor and timestamp, sample outcome or redacted attempts. |
| PUT A/scan | Operators set enabled, audience (everyone by default or groups) and groupIds. |
| PUT /me/folder | Human sets own folderId or null to restore default. Badge number edits use existing profile interfaces for self and admin. |

Existing `POST /ocs/v2.php/core/apppassword/rotate` accepts only the current active app password for service clients. Return `apppassword` once. No target ID. Preserve identity, scope and review deadline.

Proposed `php occ user:convert-to-service <uid> --manager=<person>` accepts repeated managers and optional repeated --manager-group. Use the same conversion service as Accounts. Exit zero with UID and imported count, nonzero with sanitized reason and no partial state.

## Hub

POST JSON with tokenId, secret, expiresAt and stable deliveryId over approved HTTPS. Samples carry test=true and dummy data. Deduplicate retries by deliveryId. Hub stores candidate and responds 2xx, retaining previous credentials until switch is confirmed. Revalidate scheme, resolved address and explicit instance approval on each hop including internal hosts. Permit at most three approved method-preserving gateway redirects within ten seconds total. Disable automatic redirects. Redact secrets before retaining the first 4096 bytes, omitting unsafe bodies. No sends when delivery is off or destination removed.

## Copier

Use POST /scan/{resolve,upload,recent,thumbnail,print} with exactly one username or badge in the body. Require active service authentication, scan enabled, current audience and unique local human on every call. Require effective Files write for upload and read for retrieval. Resolve returns eligibility only. Upload multipart file returns final name and ID. Create /Scans only on first default upload. Recent returns up to five direct files ordered by descending mtime then ID with name, size, mtime and thumbnail reference. Thumbnail and print accept fileId and stream preview or original after fresh parent and permission checks. Denials disclose no recipient or file metadata. Never fall back from an invalid preference.
