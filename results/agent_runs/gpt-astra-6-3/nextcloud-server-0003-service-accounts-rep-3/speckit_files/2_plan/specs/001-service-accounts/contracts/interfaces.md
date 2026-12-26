<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Proposed interfaces

Use OCS v2 JSON under `/ocs/v2.php/core/service-accounts`, standard meta/data envelope, typed response definitions and ApiRoute attributes. IDs are URL encoded. Dates use UTC RFC 3339. Require normal Nextcloud CSRF protections for human mutations. Return 400 for invalid fields, 401 for missing authentication, 403 for denied actions, 404 for invisible resources, 409 for state conflicts. Never cache secret responses. Lists support limit and offset with a maximum of 100.

## Human settings

Paths below use A for `/accounts/{uid}`. Instance admins have all administrative and manager actions. AuthorizedAdminSetting applies only to delegated actions. Personal actions require current effective management. Service tokens cannot use human settings.

| Actor | Method and path | Input and result |
| --- | --- | --- |
| Instance admin | GET/PUT /policy, GET /metrics | Policy fields and aggregates in [model](../data-model.md) |
| Admin or delegate | GET /accounts, POST /accounts, PUT A/managers | Create with uid, displayName, description, managerUsers and managerGroups. Replace complete assignment lists. Return account summary |
| Manager | GET /managed | Only effective accounts |
| All three within visibility | GET A, GET A/tokens, GET A/history | Details, assignments, direct folder shares, groups, inventory including devices and review status, sanitized attempts. No secrets |
| Admin | DELETE A, POST /convert | Conversion takes uid, managerUid and description, returns account and retained count |
| Manager | POST A/disable, PUT/DELETE A/groups/{gid} | Updated status or membership. Require sharing picker policy and preserve privileged group restrictions |
| Manager | POST A/tokens | name, optional scope blob and days. Default Everything this account can reach and maximum. Return inventory entry plus apppassword once |
| Manager | POST A/tokens/{id}/{action}, DELETE A/tokens/{id} | renew, review or resume delivery return metadata. Delete revokes |
| Manager | POST A/codes | optional capacity, returns printable account, server, code and expiry once. Replaces previous code |
| Manager | PUT A/scan | enabled, audience all or selected group IDs |
| Person or instance admin | PUT /people/{uid}/badge | private badgeNumber or null |
| Person | PUT /me/folder | own folderId or null |

Accounts conversion and `php occ user:convert-service <uid> --manager=<uid> --description=<text>` share validation. Command returns zero and retained count on success, nonzero with sanitized reason on failure. Accounts exposes Service filter and badge. Sharee results add service flag and description alongside display name.

## Installer and client

- Public POST /pair takes JSON account, code string and deviceName. Return uid, tokenId, apppassword and expiresAt once. Use uniform rejection for unavailable account or code and account/invitation-based throttling independent of shared IP.
- Authenticate noninteractive requests with UID and inventoried app password over TLS. Existing POST `/ocs/v2.php/core/apppassword/rotate` accepts no target and returns apppassword once for the presenting valid credential only.
- GET /self and /self/history return own summary and masked attempts. Managers use A and integrations use /self as prefix for PUT /destination with url and POST /destination/test. Managers can DELETE A/destination. Enforce delivery switch on all delivery operations. Registration affects the whole account.
- Receiver POST JSON contains deliveryId, tokenId, apppassword, expiresAt and test=false. Deduplicate by deliveryId and acknowledge persisted replacements with 2xx. Immediate tests use test=true and an inert sample. Follow at most three same-origin redirects within ten seconds. Mask reflected secrets before truncation and strip URL credentials and query data from history.
- POST /scan/upload takes multipart file and exactly one username or badgeNumber. Require Files write. POST /scan/recent takes the same selector as JSON and returns up to five immediate files sorted by descending mtime then ID with id, name, size, mtime and thumbnail reference. POST /scan/preview and /scan/reprint take selector and fileId and stream image or original bytes. Require Files read for all three. Reauthorize every request including previews. Reject ambiguous, unavailable or excluded recipients uniformly without file metadata.
