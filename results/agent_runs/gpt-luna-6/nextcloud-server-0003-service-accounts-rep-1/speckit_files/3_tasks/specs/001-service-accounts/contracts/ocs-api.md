# Service Accounts OCS API Contract

This contract defines the first-party API surface needed by Settings, service integrations, and paired devices. Management routes are OCS routes rooted at `/ocs/v2.php/apps/core`; file operations are rooted at `/ocs/v2.php/apps/files`. Requests use the standard Nextcloud OCS headers and response envelope. JSON response schemas below describe the OCS `data` object.

## Authentication and Authorization

- Browser management calls use the logged-in Nextcloud session, CSRF protection, and `OCS-APIRequest: true`.
- An administrator or delegated service-account administrator can manage all service accounts. A manager can manage only accounts assigned directly or through an assigned group. Authorization is checked by the server before every read or mutation.
- Service-account integration calls authenticate as that service account with an app-password/service credential. Self-service access is restricted to the authenticated service account's own data and to delivery functions explicitly listed below.
- Pairing is the only unauthenticated route. It is rate-limited and accepts account UID, six-digit pairing code, and device name. Codes are hashed at rest, expire after seven days, allow one to fifty devices, and are invalidated after five incorrect attempts.
- Scan routes require a valid service credential and perform feature/account/recipient/file authorization before file operations. Ineligible recipient lookups return the same not-found response as unknown recipients to limit enumeration.
- All OCS error responses use the standard envelope. Expected outcomes include `400` invalid input, `401` missing/invalid credential, `403` forbidden policy/role, `404` unavailable account/recipient/file, `409` conflicting state or exhausted pairing, and `429` throttling.

## Shared Resource Shapes

```json
{
  "account": {
    "uid": "scanner-east",
    "displayName": "East Wing Scanner",
    "description": "Shared copier integration",
    "enabled": true,
    "serviceAccount": true,
    "managers": [{ "type": "user", "id": "alice" }],
    "groups": ["operations"],
    "scanEnabled": false,
    "createdAt": "2026-12-22T12:00:00Z"
  }
}
```

Credential secrets are returned only by successful credential creation, pairing, or delivery. Credential list responses never include secrets.

```json
{
  "credential": {
    "id": "token-id",
    "name": "Front desk copier",
    "scope": ["filesystem"],
    "createdBy": "alice",
    "createdAt": "2026-12-22T12:00:00Z",
    "expiresAt": "2027-03-22T12:00:00Z",
    "lastActivityAt": null,
    "lastIp": null,
    "deviceName": "Front desk",
    "kind": "paired",
    "state": "active"
  }
}
```

The `scope` field uses existing Nextcloud app-password API scopes. An empty or omitted scope means the normal full access of the service account; it does not define file-path ACLs.

## Management and Settings Routes

| Method and route | Access | Request | Response/behavior |
|---|---|---|---|
| `GET /apps/core/service-accounts` | Admin/delegated admin: all; manager: assigned accounts | `search`, `limit`, `offset`, optional `enabled` query parameters | Paginated accounts with service badge metadata; search covers UID, display name, and description. |
| `POST /apps/core/service-accounts` | Admin/delegated admin | `uid`, `displayName`, `description`, `managerUids[]` | Creates a local passwordless user and service metadata in one operation; requires at least one individually assigned eligible manager. Returns account resource. |
| `GET /apps/core/service-accounts/{uid}` | Admin/delegated admin/assigned manager | None | Account details, manager assignments, groups, direct shared-folder summary, scan policy, and delivery configuration status. |
| `PATCH /apps/core/service-accounts/{uid}` | Admin/delegated admin/assigned manager | Mutable display name/description/enabled fields | Updates allowed fields; account disable immediately rejects all service credentials. |
| `DELETE /apps/core/service-accounts/{uid}` | Admin/delegated admin/assigned manager | None | Deletes the underlying user through normal account-deletion behavior and removes service credentials, pairing codes, and delivery history. |
| `POST /apps/core/service-accounts/{uid}/convert` | Admin/delegated admin | Optional description and initial manager assignments | Converts an eligible local user in place, removes its password, preserves UID/files/shares/groups/legacy tokens, and refuses conversion if the backend cannot enforce passwordless behavior. |
| `PUT /apps/core/service-accounts/{uid}/managers` | Admin/delegated admin/assigned manager | `users[]`, `groups[]` | Replaces assignments only if at least one individually assigned eligible user remains. |
| `PUT /apps/core/service-accounts/{uid}/groups` | Admin/delegated admin/assigned manager | `groups[]` | Adds/removes service-account group membership subject to sharing and group policy. |
| `GET /apps/core/service-accounts/settings` | Admin/delegated admin | None | Instance feature, manager eligibility, maximum lifetime, delivery, and scan policy. |
| `PATCH /apps/core/service-accounts/settings` | Admin/delegated admin | Partial settings object | Validates lifetime in 7–365 days and stores instance policy. Existing token expiries are not rewritten. |
| `GET /apps/core/service-accounts/reports` | Admin/delegated admin | Optional reporting period | Aggregate account/conversion, credentials/pairing, pairing-time, delivery/rotation, scan, and print-again measures. No user badge numbers or file names. |

## Credential Routes

| Method and route | Access | Request | Response/behavior |
|---|---|---|---|
| `GET /apps/core/service-accounts/{uid}/credentials` | Admin/delegated admin/assigned manager | Pagination | Managed and retained legacy app-password credential metadata; includes last use, last IP, expiry, scope, and device label where available. |
| `POST /apps/core/service-accounts/{uid}/credentials` | Admin/delegated admin/assigned manager | `name`, optional `scope[]`, `lifetimeDays` | Creates a token with expiry no later than instance maximum; returns `id`, metadata, and one-time `secret`. |
| `POST /apps/core/service-accounts/{uid}/credentials/{id}/renew` | Admin/delegated admin/assigned manager | Optional `lifetimeDays` | Sets expiry to current time plus selected permitted lifetime; returns metadata, never the prior secret. |
| `DELETE /apps/core/service-accounts/{uid}/credentials/{id}` | Admin/delegated admin/assigned manager | None | Revokes immediately and records audit event. |
| `POST /apps/core/apppassword/rotate` | Authenticated service-account integration, using current credential | None | Existing core rotation route remains supported; service credential rotation resets lifetime to configured maximum and applies delivery handoff state if configured. |

## Pairing Routes

| Method and route | Access | Request | Response/behavior |
|---|---|---|---|
| `POST /apps/core/service-accounts/{uid}/pairing-code` | Admin/delegated admin/assigned manager | `deviceLimit` (1–50, default 1) | Creates/replaces the code; returns the six-digit `code` once and `expiresAt`. |
| `POST /apps/core/service-accounts/pair` | Unauthenticated, rate-limited | `uid`, `code`, `deviceName` | Atomically validates the code and capacity and creates an individual paired credential. Returns credential metadata and one-time `secret`. |

## Delivery Routes

| Method and route | Access | Request | Response/behavior |
|---|---|---|---|
| `GET /apps/core/service-accounts/{uid}/delivery` | Admin/delegated admin/assigned manager; own integration | None | Returns whether delivery is enabled and a sanitized destination summary. Do not return secret-bearing URL parts. |
| `PUT /apps/core/service-accounts/{uid}/delivery` | Admin/delegated admin/assigned manager; own integration | `url` | Stores one validated destination when instance delivery is enabled. |
| `POST /apps/core/service-accounts/{uid}/delivery/test` | Admin/delegated admin/assigned manager; own integration | None | Sends a test marker without a credential secret; returns attempt ID and result. |
| `GET /apps/core/service-accounts/{uid}/delivery/attempts` | Admin/delegated admin/assigned manager; own integration | Pagination | Returns attempt time, sanitized destination, status, duration, and response excerpt capped at 4 KiB after secret redaction. |

Rotation delivery payload sent to the destination:

```json
{
  "event": "service_credential.rotated",
  "accountUid": "scanner-east",
  "credentialId": "token-id",
  "secret": "one-time-replacement-secret",
  "expiresAt": "2027-01-21T12:00:00Z"
}
```

Any 2xx response accepts delivery. Failures retry with backoff for at most 24 hours. A successful handoff activates the replacement and revokes the previous credential; failed delivery keeps the previous credential active.

## Scan Routes

| Method and route | Access | Request | Response/behavior |
|---|---|---|---|
| `GET /apps/core/service-accounts/me/scan-profile` | Authenticated recipient | None | Returns the caller's own Scans folder selection and whether a private badge number is set; never returns the badge number to another user. |
| `PATCH /apps/core/service-accounts/me/scan-profile` | Authenticated recipient; admin may manage badge under policy | `scansFolderNodeId`, optional `badgeNumber` | Validates folder ownership and stores badge privately. |
| `PATCH /apps/core/service-accounts/{uid}/scan-settings` | Admin/delegated admin/assigned manager | `enabled`, `recipientMode`, `groupIds[]` | Sets per-account Scan to me policy, subject to instance-wide scan setting. |
| `POST /apps/files/service-accounts/scan/{recipientIdentifier}` | Valid service-account credential | Multipart file and filename; identifier is username or badge | Resolves eligibility, uploads into recipient's selected folder or `/Scans`, avoids overwrite, and records scan provenance/activity. |
| `GET /apps/files/service-accounts/scan/{recipientIdentifier}` | Valid service-account credential | None | Returns at most five recent eligible scan records with file ID, display name, timestamp, and authorized thumbnail URL. |
| `GET /apps/files/service-accounts/scan/{recipientIdentifier}/{fileId}` | Valid service-account credential | None | Rechecks eligibility and provenance, then returns the file for device retrieval/print-again. |

## Account Discovery Contract

Provisioning user details and share-recipient search include `isServiceAccount` and a localized service label. Search matches account UID, display name, and service-account description. Existing sharing permission checks remain unchanged; a service account is selected and shared with like any other user.
