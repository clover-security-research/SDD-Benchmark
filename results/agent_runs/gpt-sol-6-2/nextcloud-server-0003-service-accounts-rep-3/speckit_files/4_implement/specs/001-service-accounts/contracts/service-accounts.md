<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Interface Contract — Service Accounts

## OCS v1

Proposed base path `/ocs/v2.php/core/service-accounts/v1`. Use AppFramework routes, OCS envelopes and `OCS-APIRequest: true`. Human operations use existing browser session/CSRF or authorized human API authentication. Service clients use existing app-password authentication and must match the account UID. Return UTC ISO 8601 timestamps and stable opaque IDs for resources other than existing UIDs and GIDs. Paginate list responses. Keep credentials and codes in request bodies or authorization headers, and use no-store responses for secret material.

| Method and relative path | Input and result | Authority |
| --- | --- | --- |
| GET /accounts | Optional Service filter, page → summaries | Instance admin, delegated service-account admin, or manager for managed accounts |
| POST /accounts | UID, displayName, description, managerUserIds, managerGroupIds → account | Instance admin or delegated service-account admin |
| GET /accounts/{uid} | Detail, direct folder shares and group memberships subject to actor permissions | Instance admin, delegated admin, manager, or same-account service client with minimum self detail |
| PATCH /accounts/{uid}/managers | Replacement user and group assignments → updated detail | Instance admin |
| PATCH /accounts/{uid}/state | enabled → updated detail | Instance admin or manager |
| PUT or DELETE /accounts/{uid}/groups/{gid} | Add or remove membership → updated status | Instance admin or manager with independent authority over the eligible group |
| DELETE /accounts/{uid} | Delete via normal account deletion | Instance admin |
| POST /accounts/{uid}/convert | Existing UID in path and managerUserId → service account | Instance admin |
| GET or PATCH /policy | Feature and delivery switches, maxLifetimeDays, managerGroupIds | Instance admin |
| GET or POST /destinations/approvals | List or verify and approve exact HTTPS destination | Instance admin |
| DELETE /destinations/approvals/{id} | Revoke approval and cancel associated pending delivery | Instance admin |
| GET or POST /accounts/{uid}/tokens | Inventory or issue with name, scope, optional lifetimeDays, optional explicit service grants → metadata and one-time secret for issue | Instance admin or manager |
| POST /accounts/{uid}/tokens/{id}/renew | Renew existing term subject to current cap → metadata | Instance admin or manager |
| DELETE /accounts/{uid}/tokens/{id} | Revoke credential and cancel pending delivery | Instance admin or manager |
| POST /accounts/{uid}/pairing-code | Optional capacity → one-time printable code, expiry and capacity | Instance admin or manager |
| GET /accounts/{uid}/pairing-code | Status and counters | Instance admin or manager |
| POST /pair | accountName, code string, deviceName → one-time secret and token metadata | Public, throttled |
| GET or PUT or DELETE /accounts/{uid}/destination | Read, select by approval ID, or clear destination | Instance admin, manager or same-account token with delivery management grant |
| POST /accounts/{uid}/destination/test | Attempt immediate sample delivery → sanitized attempt | Same as destination |
| GET /accounts/{uid}/delivery-attempts | Paginated safe history | Same as destination |
| PATCH /accounts/{uid}/scan-settings | enabled, allowedGroupIds → settings | Instance admin or manager |
| POST /accounts/{uid}/scan-challenges | username or badge identifier → opaque challenge, verification URL, expiry | Same-account paired token with Scan access |
| POST /accounts/{uid}/scan-sessions | Challenge → pending status or one-time session handle and expiry | Initiating token generation |
| GET or POST /accounts/{uid}/scans | List latest five or stream upload with a filename → delivery metadata | Same-account paired token and verified scan-session header |
| GET /accounts/{uid}/scans/{id}/thumbnail | Stream scoped preview | Same token/session and current recent-scan eligibility |
| GET /accounts/{uid}/scans/{id}/content | Stream file for Print again | Same token/session and current recent-scan eligibility |

Return 401 for missing/invalid credentials, 403 for denied operations, 404 for hidden or absent resources, 409 for state conflicts, 400 for invalid inputs and 429 with retry timing for throttling, using established OCS conventions. Public pairing returns the same failure shape for unknown accounts and incorrect, expired, exhausted or disabled codes. Scan initiation returns an opaque challenge for unknown, duplicate or ineligible identifiers. Browser verification requires existing human login, applicable MFA and an explicit CSRF-protected confirmation. Device polling must preserve identity privacy. Use a five-minute challenge and a five-minute session measured from exchange.

Token inventory includes stable ID, name, scope, issuer, creation, expiry, last use/IP and optional device name. Omitted scope defaults to Everything this account can reach. Omitted lifetime uses the current policy maximum. Delivery management is an independent opt-in grant. A paired credential can use scan endpoints only while Scan to me is enabled and the recipient is eligible. The existing `POST /ocs/v2.php/core/apppassword/rotate` retains its response shape. An authenticated service credential can use it to replace its own bearer and invalidate the prior bearer while preserving scope and grants.

## Credential receiver

Send an HTTPS JSON POST carrying `type` (rotation or test), `deliveryId`, `tokenId`, `secret` and `expiresAt`. Receiver should durably apply rotation before returning any 2xx response and deduplicate by delivery ID. Retried rotation payloads use the same ID, secret and expiry. Tests use a sample bearer that cannot authenticate and record a distinct attempt type. A destination registration selects an administrator-verified approval. Each redirect must pass the same approval checks before transmitting a payload.

## Accounts, Settings, sharing and OCC

- Accounts exposes the Service badge/filter and supported admin actions. Personal settings shows managed accounts, inventory, shares, groups, pairing and delivery/scan settings according to server authorization. Only successful issue, code generation and rotation responses show secret material.
- Folder-sharing search adds service type, display name and description for discoverable local service recipients under existing sharing permissions. Existing result consumers can ignore the added fields.
- Files settings supports choosing or clearing an owned scan folder. Profile settings allow the owner or instance administrator to edit the private badge value.
- Proposed administrative conversion command is `occ user:convert-to-service <uid> --manager=<uid>`. Exit 0 after a committed conversion, nonzero for invalid input, ineligible identities or incompatible account state. CLI and Accounts call the same conversion service.
