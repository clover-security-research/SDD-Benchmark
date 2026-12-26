<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Service account interfaces

Proposed OCS v2 resource base: `/ocs/v2.php/core/service-accounts`. Paths below are relative. Requests use Nextcloud OCS headers and JSON responses in the usual OCS envelope, except successful binary preview and print responses. Use canonical UID and opaque credential/device IDs. Secret-bearing responses and personal file responses use Cache-Control: no-store. Use existing authenticated UI CSRF/session protections. Human management credentials and device credentials are different actors.

| Method and path | Actor, input and result |
|---|---|
| GET / and GET /{uid} | Instance/delegated admins inspect all, managers only their managed accounts. Paginated list and detail contain UID, display name, description, managers, status. |
| POST / and POST /{uid}/convert | Instance/delegated admin creates; conversion requires instance admin. Accept display name, description and named/group managers for creation; existing UID and eligible named manager for conversion. Return detail. Existing UID on create is a conflict. |
| PUT /{uid}/managers | Instance/delegated admin replaces validated assignments; notify newly assigned users including group members. |
| GET /{uid}/access and PUT or DELETE /{uid}/groups/{gid} | Manager or instance admin lists direct folder shares and current memberships. For mutation separately check authority to administer that group and exclude groups conveying instance or delegated administration. Ordinary file sharing continues through existing APIs. |
| POST /{uid}/disable and DELETE /{uid} | Manager or instance admin disables. Only instance admin deletes. |
| GET or POST /{uid}/tokens | Manager or instance admin lists inventory or issues with name, scope and lifetime in days. Issue returns inventory entry plus secret once. Inventory includes effective expiry, review deadline, source, creator, timestamps, IP and device name. |
| POST /{uid}/tokens/{id}/renew and DELETE /{uid}/tokens/{id} | Same management authority. Renew updates deadlines without disclosing secret; revoke immediately closes all generations. |
| POST /{uid}/pairing-code | Same authority. Optional device allowance; return account, server URL, printable code, places and expiry. Reissue always supersedes prior sheet. |
| POST /pair | Sessionless TLS request with account, code string and nonempty device name. Return UID, credential ID, app password, scope and effective expiry once. Uniform failure for unknown, expired, locked or unavailable accounts. |
| PUT /{uid}/destination, POST /{uid}/destination/test, GET /{uid}/deliveries | Managers/instance admins and specifically authorized integrations for this UID only. Select an approved receiver ID, request an immediate sample, or page redacted attempts. Integration GET /{uid} returns own operational state only. Bind integration authority at issuance by a manager/admin and enforce current token scopes. |
| PUT /{uid}/scan-settings | Manager or instance admin sets enabled and all-users/selected-groups audience. |
| POST /{uid}/scan/uploads | Authorized device with appropriate write grant and enabled scan feature. Multipart recipient identifier (kind and value), filename and file; return actual name/ID only after successful delivery. |
| POST /{uid}/scan/challenges and POST /scan/confirmations | Device starts challenge with identifier, receives opaque ID and approval URL. Recipient signs into that URL and confirms named device in personal session. Device polls its challenge by ID to receive a short-lived session handle. Expire after five minutes or explicit end. |
| GET /{uid}/scan/files, GET /{uid}/scan/files/{id}/preview or /print, DELETE /{uid}/scan/session | Require same device and confirmed session handle in a header plus current file-read scope and audience. Return up to five newest immediate files (mtime descending, file ID tie-break), names, sizes, times and authorized preview links. Stream preview/file only after rechecking containment. End session invalidates handle and clears device UI. |

Use existing self-rotation `POST /ocs/v2.php/core/apppassword/rotate` with the current app password; keep its `apppassword` response field. Authorize the caller’s current generation only. No manager, UID or arbitrary token selector is accepted.

**Receiver contract.** POST JSON over TLS to the selected receiver. Include `type` (rotation/test), stable `deliveryId`, `account`, logical `credentialId`, `secret` and effective `expiresAt` for rotation. Samples carry no usable secret. Persist by delivery ID before returning any 2xx; duplicate delivery must safely acknowledge the same replacement. No callback is needed. Follow at most three individually approved redirects that preserve the POST and its body, with one ten-second wall-clock budget. A disallowed redirect is a failed attempt. Back off from one minute, doubling up to one hour, bounded by the original cutoff. A late response cannot alter terminal state.

**Failure mapping.** Invalid inputs return 400, invalid credentials 401, insufficient role/scope 403, absent or non-visible objects 404, stale state/UID collisions 409 and insufficient storage 507. Recipient lookup failures are indistinguishable. Validate state before reading file metadata, issuing secrets or initiating network calls.

**Operator and UI contracts.** Proposed `occ user:convert-to-service <uid> --manager=<uid>` invokes the same conversion service as Accounts. Return zero on success or an already matching conversion; otherwise nonzero with actionable diagnostics and no secrets. Settings exposes admin policy/trust and local metrics, delegated inventory, and the manager’s Personal page. Files settings stores the owner’s Scans folder. Profile supports private badge edits by owner/admin only; omit badge from discovery. Sharee search adds Service badge and description to ordinary user results, retaining filtering rules in authenticated, public and embedded consumers where user selection is available.
