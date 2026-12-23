# Service Accounts OCS Contract

This document describes the external OCS interface for management integrations and paired devices. Routes are registered by `apps/service_accounts/appinfo/routes.php` under `/ocs/v2.php/apps/service_accounts/api/v1`. Requests use `OCS-APIRequest: true` and the standard OCS response envelope. Browser account-management views use authenticated app routes and the same service-layer authorization rules.

## Authorization rules

- Administrators and delegated service-account administrators may manage all service accounts. Instance administrators configure delegated service-account administrator groups in the service-account policy.
- A user manager may read and manage only service accounts with a matching user or group manager assignment. Group assignment alone never satisfies the required individual manager invariant.
- A service account's own valid service token may read that account's details and delivery status, configure/test its destination, review its delivery history, and rotate only the token authenticating the request.
- Service-token authorization requires the feature and account to be enabled. Each endpoint checks authorization and policy before changing a record or accessing files.
- Pairing exchange is the sole unauthenticated route. It requires the service-account UID, pairing code, and device name, and is protected by code attempt limits and request rate limits.
- Scan routes require an authenticated token belonging to an enabled service account with Scan to me enabled. The requested recipient must be eligible under the account's current policy.

## Management routes

| Method and path | Request | Success response | Authorization |
|---|---|---|---|
| `GET /service-accounts` | Optional `search`, `enabled`, `limit`, `offset` | Paginated accounts with UID, display name, description, enabled state, manager summary, Service marker | Admin/service-account admin: all; manager: assigned accounts only |
| `POST /service-accounts` | `uid`, `displayName`, `description`, `managers[]`, optional `groups[]` | Created account summary | Admin/service-account admin |
| `POST /service-accounts/{uid}/convert` | `displayName`, `description`, `managers[]`, optional `groups[]` | Converted account summary and retained-credential count; no credential secrets | Admin/service-account admin |
| `GET /service-accounts/{uid}` | — | Account summary, managers, groups, credential metadata, Scan to me and delivery status | Admin/service-account admin or assigned manager; own service token gets only its account summary and allowed integration fields |
| `PUT /service-accounts/{uid}` | Optional `displayName`, `description`, `enabled` | Updated summary | Admin/service-account admin or assigned manager; account enable/disable reserved to admin roles |
| `PUT /service-accounts/{uid}/managers` | Complete manager assignments | Current assignments | Admin/service-account admin or assigned manager; eligibility and individual-manager invariant enforced |
| `PUT /service-accounts/{uid}/groups` | Complete permitted group membership list | Current group IDs | Admin/service-account admin or assigned manager; sharing policy enforced |
| `DELETE /service-accounts/{uid}` | — | Empty success response | Admin/service-account admin |
| `GET /policy` | — | Global enabled flag, max lifetime, eligible manager groups, administrator groups, delivery enabled flag | Instance administrator |
| `PUT /policy` | Typed policy fields | Updated policy | Instance administrator |

Creation rejects an existing UID, unsupported account backend operations, ineligible managers, and an empty named-manager list. It creates a passwordless Nextcloud identity and returns no password. Conversion preserves files, shares, group membership, and existing app passwords, disables interactive password authentication, and marks retained credentials as legacy service credentials.

## Service token routes

| Method and path | Request | Success response | Authorization |
|---|---|---|---|
| `GET /service-accounts/{uid}/tokens` | — | Metadata list: token ID/name/scope/creator/created/expiry/last use/last IP/device/legacy | Admin/service-account admin or assigned manager |
| `POST /service-accounts/{uid}/tokens` | `name`, optional `scope`, `expiresAt` | Token metadata plus plaintext `secret` exactly once | Admin/service-account admin or assigned manager |
| `PUT /service-accounts/{uid}/tokens/{tokenId}` | `name` or new `expiresAt` | Updated metadata | Admin/service-account admin or assigned manager |
| `DELETE /service-accounts/{uid}/tokens/{tokenId}` | — | Empty success response | Admin/service-account admin or assigned manager |
| `POST /service-accounts/current/tokens/{tokenId}/rotate` | Current token authentication; no body | New token ID, plaintext replacement `secret`, expiry exactly once | The service token identified by `{tokenId}` only |

Token scopes use the existing Nextcloud scope representation. Omitted scope means the full set of resources the service account can reach. Expiry cannot exceed the configured 7–365-day maximum. Secrets are never returned by list or detail routes.

## Pairing routes

| Method and path | Request | Success response | Authorization |
|---|---|---|---|
| `POST /service-accounts/{uid}/pairing-codes` | `deviceLimit` (default 1; 1–50) | Six-digit code and expiration; code shown only on creation | Admin/service-account admin or assigned manager |
| `POST /pairing/exchange` | `uid`, `code`, `deviceName` | Token ID, login UID, plaintext service token, expiry | Unauthenticated; five incorrect attempts, account/global disablement, expiry, or capacity exhaustion deny exchange |

Pair exchange uses the account's default token scope and maximum configured token lifetime. It atomically consumes one device slot and returns one individually named token. Failure responses do not disclose whether the UID or code was valid. Code attempts are rate-limited and recorded for audit.

## Delivery routes

| Method and path | Request | Success response | Authorization |
|---|---|---|---|
| `PUT /service-accounts/{uid}/delivery-destination` | `uri` | Sanitized destination summary | Admin/service-account admin, assigned manager, or that account's own service token; denied when global delivery is disabled |
| `DELETE /service-accounts/{uid}/delivery-destination` | — | Empty success response | Admin/service-account admin or assigned manager |
| `POST /service-accounts/{uid}/delivery-destination/test` | Optional sample label | Queued test-attempt ID/status | Admin/service-account admin, assigned manager, or own service token |
| `GET /service-accounts/{uid}/delivery-attempts` | Optional pagination | Attempt time, destination summary, status, duration, response excerpt (maximum 4 KB) | Admin/service-account admin, assigned manager, or own service token |

Destinations must use HTTPS and resolve only to publicly routable addresses when saved and immediately before every request. Reject loopback, private, link-local, multicast, and reserved ranges; re-resolve and revalidate on each retry to prevent DNS changes from bypassing policy. Redirects are disabled. Test deliveries contain sample data and never a real service credential.

## Scan to me routes

| Method and path | Request | Success response | Authorization |
|---|---|---|---|
| `PUT /service-accounts/{uid}/scan-to-me` | `enabled`, `allUsers`, optional `groupIds[]` | Current Scan to me policy | Admin/service-account admin or assigned manager |
| `GET /scan-to-me/profile` | — | Current user's badge number (only to that user) and selected folder ID/name | Authenticated person |
| `PUT /scan-to-me/profile` | `badgeNumber`, `folderId` (either may be cleared) | Updated private profile settings | Authenticated person editing their own values |
| `PUT /scan-to-me/profiles/{uid}` | `badgeNumber`, `folderId` | Updated profile settings | Administrator editing another user's values |
| `POST /scan-to-me/upload` | Authenticated service token; `username` or `badgeNumber`; multipart file | Generic accepted result with file ID and timestamp | Service token, account/global state, Scan to me policy, recipient eligibility, and destination-folder ownership all checked |
| `GET /scan-to-me/recent` | Authenticated service token; `username` or `badgeNumber` | At most five items with opaque file ID, display name, timestamp, and authorized preview information | Same recipient and folder checks as upload |
| `GET /scan-to-me/files/{fileId}` | Authenticated service token; `username` or `badgeNumber` | File content for reprint | File must be a child of that recipient's currently configured Scans folder |

Unknown, ineligible, or disallowed recipients return the same generic denial without profile or file details. A configured folder must belong to the resolved recipient; a missing folder returns an error rather than falling back to another user's files. Scan activity records the service account as the source.

Badge numbers are private profile data: do not expose them through public account profiles, share search, or service-account management responses. The person's selected folder must be a folder in their own Files space.

## Share search compatibility

Extend the existing Files Sharing sharee response for user entries with `serviceAccount: true` and the service account `description`. Keep `shareType` and UID semantics as ordinary user recipients so existing share creation remains unchanged. Add the Service badge to the existing sharing input results and Settings account list. Non-service-account responses omit or set `serviceAccount: false` and preserve existing clients' fields.

## Activity, audit, and notifications

Publish user activity and administrator audit events for account creation/conversion/deletion/disablement, manager and group changes, token issue/renewal/revocation/rotation, pairing success/failure/exhaustion, destination changes/delivery failures, and Scan to me actions. Use `OCP\Activity`/`OCP\Notification` for manager notices and email for seven-day token expiry; include persistent delivery failure, exhausted pairing code, managerless account, and due-for-review notices. Audit/notification payloads contain identifiers and event status only, never credential secrets or badge numbers.

## Error behavior

Use standard OCS status/error responses: unauthorized or out-of-scope access is denied; invalid inputs/policy bounds are bad requests; missing account/token/file is not found; disabled feature/policy is service unavailable or forbidden according to existing OCS conventions. Pairing denial must not reveal whether a code or account exists. No response or log may include a stored or previously issued credential secret.
