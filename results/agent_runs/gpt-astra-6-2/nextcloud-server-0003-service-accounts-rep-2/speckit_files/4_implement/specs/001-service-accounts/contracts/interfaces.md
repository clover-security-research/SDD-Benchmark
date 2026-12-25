<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Service accounts interface contracts

Paths below are proposed OCS v2 routes under `/ocs/v2.php/apps/settings/api/v1/service-accounts`, except where an existing path is given. Use standard OCS envelopes for JSON, ISO 8601 UTC timestamps, opaque IDs and pagination (limit 1–100, default 50, next cursor). Streams return their declared media type. Never cache responses containing credentials, confirmations, previews or scan content. Management clients authenticate normally, use CSRF protection on browser mutations and password confirmation for sensitive human actions. Check actor authority and feature state before any side effect. Methods with a UID in the path also scope every child lookup to that UID.

| Method and relative route | Caller, input and output |
| --- | --- |
| GET / and GET /{uid} | Instance admin or section delegate lists all accounts and metadata. Manager lists only managed accounts. A service integration can read its own detail. Return UID, display name, description, managers, state and review deadline, with authorized actions. |
| POST / and PUT /{uid}/managers | Admin/delegate supplies account name, display name, description, typed managers on create, or replacement assignment set on update. Return saved account and notify new managers. |
| POST /{uid}/convert | Instance admin supplies managers. Same preflight and lifecycle service as proposed `occ service-account:convert <uid> --manager=<uid>`. Return unchanged UID. |
| GET /{uid}/shares and GET /{uid}/groups | Manager/admin sees direct incoming folder shares with owner, sharer and folder label, and current/available grantable groups. |
| PUT or DELETE /{uid}/groups/{gid} | Manager/admin updates native membership idempotently. Recheck live authority over that group. Exclude privileged/delegation-bearing groups from manager grants. |
| GET or POST /{uid}/tokens | Manager/admin lists inventory or supplies name, lifetime in days and optional existing scope selection. Return ID and metadata, with secret once on creation. Show full-account option first and selected by default. |
| POST /{uid}/tokens/{id}/renew and DELETE /{uid}/tokens/{id} | Manager/admin renews within policy or revokes both generations. Return updated expiry or empty success. |
| Existing POST /ocs/v2.php/core/apppassword/rotate | Caller presents its active token. Return existing OCS `data.apppassword` once. Retain logical ID and scope. |
| POST /{uid}/review, POST /{uid}/disable, DELETE /{uid} | Manager/admin confirms review or disables account. Only instance admin deletes. |
| POST /{uid}/codes | Manager/admin supplies allowance (default 1). Issuing again replaces active code. Response contains code once, account name, server address, expiry and capacity for print view. |
| Public POST /pair | TLS, no sign-in. Body contains account name, six-character decimal code and device name. Return native app password once, device credential ID and expiry. Use the same generic refusal for invalid/closed/unknown account or code. Apply existing abuse controls in addition to durable per-code budget. |
| GET or PUT /{uid}/destination, POST /{uid}/destination/test, GET /{uid}/attempts | Manager/admin or integration for its own UID only. Restricted integration tokens must carry the applicable management permission through existing scope checks. Registration selects an admin-approved receiver. A test returns an immediate sanitized attempt result. History includes failures and test markers. |
| PUT /{uid}/scan-policy | Manager/admin sets enabled and all-local or group audience. Validate groups. Default audience all local people. |
| GET or PUT /policy | Instance admin controls feature availability, lifetime cap, manager eligibility, group grants, delivery availability and per-account receiver approval rules. Keep accessible when feature is suspended. |

For ordinary errors use OCS v2 HTTP 400 for malformed fields, 401 for absent/expired credentials, 403 for denied action, 404 for concealed or missing resources and 409 for duplicate UID or stale generation. Distinguish unavailable destination or quota failures in authenticated device feedback. Never return raw exceptions or echo incoming secrets.

## Receiver protocol

POST JSON over approved HTTPS. Live body has `type=rotation`, stable `deliveryId`, logical `tokenId`, `replacementSecret` and `expiresAt`. Test uses `type=test` and a fixed sample with no usable password. Receiver durably stores the candidate before replying 2xx and handles duplicate delivery IDs idempotently. Keep old and staged values distinguishable during a lost response. Any other final result schedules another attempt. Handle at most three explicitly approved HTTPS redirects manually, revalidate target and pinned address before forwarding and share one ten-second deadline across the chain. Never forward unrelated cookies or authorization headers. Suggested retry delays are 1, 5, 15, 30 and then 60 minutes, bounded by the original cutoff. Limit response reads, mask secrets and sensitive headers before persistence, handle truncated/encoded echoes safely and omit unsafe binary diagnostics. After terminal failure the manager issues a fresh credential and provisions the device.

## Copier and recipient

Under the same prefix, a device POSTs `/scan/sessions` with a username or badge. Derive account and credential from native authentication, end any prior session and return an opaque session reference. Resolve one eligible local person. A signed-in matching recipient POSTs `/scan/sessions/{id}/confirm` after seeing device name and account. Only that recipient may confirm. DELETE ends the session. Recheck credential scope, account scan policy, current audience, expiry and device binding for each request.

| Session operation | Result |
| --- | --- |
| POST /scan/sessions/{id}/files | Upload multipart filename and bytes. Require write authorization. Create an unused filename with suffix atomically. Return actual name and success only after durable write. |
| GET /scan/sessions/{id}/files | Confirmed recipient session with read authorization. Return newest five immediate files by mtime descending and ID as tie-breaker, each with selection ID, name, size, mtime and session-bound thumbnail link. |
| GET /scan/sessions/{id}/files/{selection}/thumbnail or /content | Repeat confirmation and access checks. Resolve live owner, folder and immediate parent, then provide preview or stream the selected file. |

Personal Files settings save the recipient-owned folder node ID. An unset choice creates literal `/Scans` on first completed delivery. An invalid explicit choice yields a visible failure. Personal profile and admin Accounts support private badge editing, excluded from discovery. Admin Accounts adds a server-paged Service filter, badge and conversion action. Personal settings shows accounts managed directly or by group. Sharing search exposes additive service badge/description on native user results in each picker that renders those results. Existing user share IDs and permissions remain interoperable.
