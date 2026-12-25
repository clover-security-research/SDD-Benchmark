<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Proposed service account interfaces

Management resources below are relative to `/ocs/v2.php/core/service-accounts`. Use existing OCS envelopes, JSON negotiation, authenticated settings CSRF/password-confirmation conventions and typed route response definitions. Return stable IDs and UTC expiry timestamps. Paginate account, inventory, history and share listings. Never include secrets in collection responses. Apply authorization on the server before lookup results or mutations are exposed.

| Method and resource | Caller and behavior |
|---|---|
| GET, POST /accounts | Instance or section admin lists all or creates with uid, displayName, description, managerUsers and optional managerGroups. Returns account detail. |
| GET /managed | Human lists effectively managed accounts. |
| GET /accounts/{uid} | Manager, instance/section admin for oversight, or authorized integration for its own limited identity/details. Restrict personal and credential metadata by role. |
| PUT /accounts/{uid}/managers | Instance/section admin replaces assignment set and newly effective managers receive a notice. |
| GET /accounts/{uid}/access | Manager/admin receives direct incoming folder shares and ordinary groups. PUT or DELETE /accounts/{uid}/groups/{gid} changes membership subject to target group grant checks. |
| POST /accounts/{uid}/disable, DELETE /accounts/{uid} | Manager or instance admin disables. Only instance admin deletes. |
| POST /accounts/{uid}/convert | Instance admin supplies managerUsers including an eligible human and description. Identical completed conversion is safe to retry. CLI equivalent: php occ service-account:convert UID --manager=USER --description=TEXT. |
| GET, POST /accounts/{uid}/tokens | Manager or instance admin lists inventory or issues with name, requested scopes and positive lifetimeDays within policy. Return ID, expiry and secret once. |
| POST /accounts/{uid}/tokens/{id}/renew or /review, DELETE /accounts/{uid}/tokens/{id} | Same human roles. Renewal keeps the secret and starts a bounded lifetime from now, counting as human review. Review alone clears overdue review if otherwise valid. Revocation covers outstanding candidates. |
| PUT /accounts/{uid}/tokens/{id}/delivery-authority | Manager/admin explicitly grants or removes receiver-management authority on this account. |
| POST /accounts/{uid}/pairing-code | Manager/admin creates or replaces with deviceLimit (default 1). Returns code, account name, server URL, expiry and allowance for the print view. |
| POST /pair | Public JSON body: account, code (six-character string), deviceName. Return one secret, credential ID, effective scope and expiry. Generic unsuccessful exchange for absent, invalid or closed codes. Use per-code attempt accounting across addresses. |
| GET, PUT /accounts/{uid}/destination; POST .../destination/test; GET .../deliveries | Manager/admin or explicitly authorized receiver credential for this UID. PUT accepts only instance-approved destination. Test and history redact credential material. Manager/admin can POST .../deliveries/{id}/recover to retry with a fresh candidate after repairing a terminal failure. |
| PUT /accounts/{uid}/scan-policy | Manager/admin sets enabled and recipient mode/groups. |
| PUT /policy | Instance admin controls enablement, 7–365 day maximum (default 90), manager eligibility and delivery enablement. Both enable flags default true on new installs and upgrades. |
| GET /report | Instance admin receives counts and time-windowed measures defined in the quickstart. |

Keep the existing POST `/ocs/v2.php/core/apppassword/rotate` contract and its `apppassword` response. Validate the presented generation, update expiry and inventory together and preserve scope. Invalidate pending handovers before completing self-rotation.

## Receiver protocol

POST JSON over approved HTTPS. Real deliveries contain deliveryId, credentialId, generation, replacementSecret and expiresAt. Test payloads carry test=true and sample metadata without a usable secret. The receiver durably stores each replacement before responding 2xx, deduplicates by deliveryId and acknowledges repeated delivery. After a lost acknowledgment the sender repeats the same payload. Use a ten-second total request budget and at most three approved redirects that preserve the confidential POST. Retry with increasing delays (1, 5, 15, 60 minutes, then up to 4 hours), bounded by the 24-hour deadline and credential validity. A manager checks sanitized history and tests a repaired endpoint before recovery. No automatic handover if delivery is off.

## Copier and personal Files

A trusted copier verifies the person via its configured identity mechanism. For this release enroll each verifier with an administrator-approved signing identity and issuer-to-account binding. POST /scan/selection with username or badge and a short-lived signed assertion binding that verified human UID, device credential ID, audience, expiration and one-use nonce. Validate via the server's approved verifier configuration, reject missing/mismatched/replayed assertions and ambiguous identity (including username/badge collisions). Return an opaque selection handle. Every scan call requires the same service token, current handle, enabled scan policy, eligible human and applicable Files scopes. DELETE /scan/selection clears the current handle. Supersede the previous handle when switching users, including a failed switch.

- POST /scan/files streams a single named upload and returns the actual collision-safe name and file ID. Reject traversal and enforce recipient quota/storage permissions.
- GET /scan/files lists up to five immediate files in descending mtime order with a stable ID tie-breaker, name, size, mtime and a guarded thumbnail reference. GET /scan/files/{id}/thumbnail and GET /scan/files/{id}/content independently resolve current folder membership and authorization. Content streams to the device for Print again.
- Files settings use the owner folder picker to save or clear the custom path. Profile settings allow owner/admin badge editing. Sharing search and Accounts show Service badges, Accounts filters by type, and personal settings show owned accounts, access, tokens, codes, receiver history and scan controls. Escape all user-supplied display fields.
- Use validation errors for malformed inputs, conflict for stale state or duplicate IDs, authentication failure for invalid credentials, authorization failure for disallowed operations and uniform unavailable responses for unresolved personal files/recipients. Normal DAV and sharing routes retain their existing formats.
