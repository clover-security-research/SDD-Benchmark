<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Service Accounts Interface Contracts

Proposed OCS routes below are relative to `/ocs/v2.php/apps/provisioning_api/api/v1/service-accounts`. Use the OCS response envelope, JSON, and existing AppFramework request guards. Mutations require explicit method and authorization checks. IDs are opaque except the account UID. Timestamps are UTC ISO 8601. Secret-bearing responses use no-store caching. Use pagination for lists and history.

| Method and path | Request and result | Authorized caller |
|---|---|---|
| GET /, POST / | List visible accounts with UID, display name, description, origin and state. Create with those editable identity fields and at least one individual manager, plus optional user/group assignments. | Instance and delegated admins may list all and create. Managers list assigned accounts. |
| GET /{uid}, PUT /{uid}/managers | Return account details. Replace the full set of user and group manager assignments. Notify newly assigned subjects. | View-authorized callers. Manager assignment writes require instance or delegated admin. |
| GET /{uid}/access, PUT or DELETE /{uid}/groups/{gid} | List direct folder shares and current group memberships. Update group membership with ordinary group permissions. | Managers and instance admins. |
| GET or POST /{uid}/credentials | List credential metadata including scope, issuer, creation, expiry, last use/IP and device name. Issue with label, native scope, optional approved capability flags and lifetime. Default scope is Everything this account can reach. Return ID, secret and expiry once. | Managers and instance admins issue. Delegated admins also inspect. |
| POST /{uid}/credentials/{id}/renew, DELETE /{uid}/credentials/{id} | Reset expiry subject to policy or revoke. Return updated metadata or success. | Managers and instance admins. |
| POST /{uid}/pairing, POST /pair | Create or replace the code with optional device limit and return printable code and expiry. Redeem with account UID, six-digit string and device name. Return one device credential with default scope and maximum lifetime. | Managers/admins create. Redemption is sessionless and throttled. |
| GET or PUT /{uid}/delivery, POST /{uid}/delivery/test, GET /{uid}/delivery/history | Read/configure one approved endpoint, queue a synthetic test and inspect paginated sanitized attempts. | Managers and instance admins configure/test. Explicitly enabled credential operates on its own account only. Delegated admins have history read access. |
| PUT /{uid}/scan-policy | Enable scan and select recipient groups or all eligible users. | Managers and instance admins. |
| POST /{uid}/disable, DELETE /{uid} | Disable all use or delete using ordinary account/file lifecycle. | Managers and instance admins disable. Instance admins delete. |
| POST /{uid}/convert, GET or PUT /policy | Convert a UID with eligible manager, or read/update both switches, max lifetime, manager groups, and approved receivers. | Instance admins. |

Existing DAV and OCS clients authenticate with the account name and app password. Service account authorization is the intersection of native scope, endpoint capability and normal permissions. Existing app-password self-rotation returns the new secret once, with expiry, and restricts the operation to the authenticating credential. Browser sign-in, reset and interactive client login remain unavailable for these identities.

Use existing OCS error conventions with invalid input, forbidden access, conflict, throttled, and resource-not-found classes. Pairing failures share an opaque denial for unknown accounts and unusable codes. Cross-account IDs cannot authorize access. Concurrent edits against stale generations fail without changing state.

## Administrative Interfaces

- Accounts provides a Service badge/filter, create and conversion forms, and per-account Access, Credentials, Pairing, Delivery and Scan settings governed by the table above. Sharing selectors show badge, display name and description through the common share-recipient flow wherever ordinary user sharing is enabled.
- Proposed CLI `occ user:convert-to-service <uid> --manager=<uid>` uses the same service and policy as conversion in Accounts. Success exits zero without credential material. Validation or permission failure exits nonzero.
- Files personal settings stores owned folder selection. The private badge field is editable by the subject and instance admins through authenticated account settings.

## Receiver Webhook

POST JSON over approved authenticated HTTPS. Replacement body includes `kind=rotation`, `rotationId`, `credentialId`, `secret` and `expiresAt`. Receiver persists the replacement before returning 2xx and deduplicates retries by rotation ID. A 2xx acknowledges delivery, with activation occurring when Nextcloud commits the handoff. Test uses `kind=test` and synthetic values only. Transport errors and non-2xx responses are recorded and retried for rotations within the deadline. Redirects are rejected.

## Scan Device

Proposed OCS paths under `/ocs/v2.php/apps/files/api/v1/service-scans`. All device operations require an explicitly authorized service credential.

| Method and path | Contract |
|---|---|
| POST /challenges | Accept username or badge and return opaque challenge and browser confirmation instructions. Public response shape is identical for unknown, ambiguous and ineligible candidates. |
| POST /challenges/{id}/approve | Authenticated recipient browser action with normal CSRF protection. Verify identity, eligibility and device binding. |
| POST /challenges/{id}/session | Exchange approved challenge once for an opaque device-bound authorization and expiry. |
| POST /scans | With recipient authorization, upload a file via multipart form. Return scan ID and final name. |
| GET /scans | Return up to five eligible scans with ID, name, size, modification time and gated preview reference. |
| GET /scans/{id}/preview, GET /scans/{id}/content | Return preview or original bytes for eligible scans only. Both require device and recipient authorization. |
| DELETE /session | End recipient authorization immediately. |

Recipient authorization is sent in a dedicated header and never in a URL. No pre-verification names, profile data, folders or file metadata. Use no-store responses for challenge/session and scan data. Authorization reevaluates current recipient, device, account, folder and provenance for each request.
