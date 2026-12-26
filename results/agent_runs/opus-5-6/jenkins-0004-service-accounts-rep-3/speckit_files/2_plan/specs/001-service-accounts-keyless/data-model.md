# Data Model: Service Accounts & Keyless Pipeline Access

**Feature**: [spec.md](./spec.md) | **Decisions**: [research.md](./research.md)

All ids called UUID are random and permanent. Times are UTC instants.

## Storage

| File | Content | Written |
|---|---|---|
| `<folder root>/service-accounts.xml` | FolderRecord with its accounts, rules, static-token hashes | On each change, atomically |
| `$JENKINS_HOME/jenkins.security.serviceaccounts.ServiceAccountsConfiguration.xml` | Providers, maximum lifetime, pending declarations | On each change |
| `$JENKINS_HOME/service-accounts/providers/<uuid>.json` | Last fetched keys and fetch time | On refresh |
| `$JENKINS_HOME/service-accounts/<accountUuid>/changes.xml` | ChangeEntry list (last 1,000) | With each change |
| `…/<accountUuid>/history.xml` | ExchangeHistoryEntry list | Within 30 s, and on shutdown |
| `…/<accountUuid>/usage.xml` | Usage figures | Every 5 min, and on shutdown |
| `…/<accountUuid>/build-limits.xml` | BuildLimit entries | When a new distinct limit first occurs |

Exchanged tokens are not stored. Deleting an account removes its directory.

## FolderRecord

| Field | Rules |
|---|---|
| `folderId` | UUID, unique on the controller. Created when the folder first owns an account or receives a grant |
| `lastKnownFullName` | Used only to resolve duplicate `folderId`s |
| `accounts` | ServiceAccount list |

## ServiceAccount

| Field | Rules |
|---|---|
| `uuid` | Permanent |
| `version` | Increases on each change; stale edits are refused |
| `name` | `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`; immutable; unique in the folder under the `IdStrategy` |
| `description` | Optional, at most 1,000 characters |
| `enabled` | Boolean |
| `exchangeEpoch` | Integer, incremented when disabled |
| `scope` | 1 to 50 grants; the first is the owning folder; one grant per folder |
| `trustRules` | Ordered, at most 100 |
| `staticTokens` | At most 50 |
| `createdBy`, `createdAt` | Set once |
| `managedByConfiguration` | True if declared as configuration |

**Id** (derived): `<folder full name>/<name>`. Must not equal any person's id at creation.

**States**

```text
            create              disable (epoch + 1)
  (none) ----------> ENABLED ------------------------> DISABLED
                       ^  |                               |
                       |  |  re-enable (holds full scope) |
                       |  +<------------------------------+
     conflict cleared  |
                       v  rename collides with a person's id
                    SUSPENDED (derived, not stored)

  delete from any state: record and data directory removed
```

A suspended account behaves as disabled, but its epoch is unchanged.

## Grant

| Field | Rules |
|---|---|
| `folderId` | An existing folder record |
| `permissions` | Non-empty subset of the offered permissions |

**Offered permissions.** The bit position is part of the token format: never reorder, only append.

| Bit | Permission | Bit | Permission |
|---|---|---|---|
| 0 | Item/Read | 7 | Item/Delete |
| 1 | Item/Discover | 8 | Run/Update |
| 2 | Item/Build | 9 | Run/Delete |
| 3 | Item/Cancel | 10 | Run/Replay |
| 4 | Item/Workspace | 11 | Run/Artifacts |
| 5 | Item/Configure | 12 | Credentials/View |
| 6 | Item/Create | | |

Permissions are looked up by id at run time. Those absent or disabled on the controller are not offered, and submitting one is refused.

**GrantSet arithmetic** (used by scopes, limits and tokens)

- `allows(item, p)`: some grant's folder is the item or one of its ancestors, and `p` or something on its `impliedBy` chain is in that grant.
- `overlap(A, B)`: for each pair where one folder is the other or lies inside it, the deeper folder with the permissions allowed by both. Implied permissions are expanded first.
- `subset(A, B)`: every permission in A is allowed by B on the same folder.

## TrustRule

| Field | Rules |
|---|---|
| `uuid` | Permanent; a later rule with the same name has another |
| `name` | Unique in the account, 1 to 100 characters |
| `providers` | At least one provider UUID |
| `repository` | Required pattern; no wildcard in the first path segment |
| `branch`, `environment`, `event`, `workflow` | Optional patterns |
| `repositoryPins` | Optional map of provider UUID to repository identifier |
| `limitTo` | Absent (no limit) or a grant set, possibly empty; subset of the scope |
| `lifetime` | 15 minutes to the controller maximum; default 1 hour |

**Effective scope** (derived): account scope, overlapped with `limitTo` if present.

Matching rules: [claims-and-matching.md](./contracts/claims-and-matching.md).

## IdentityProvider

| Field | Rules |
|---|---|
| `uuid` | Permanent |
| `displayName` | Unique, 1 to 100 characters |
| `issuer` | Unique HTTPS URL without query, fragment or user info; immutable |
| `type` | `GITHUB_ACTIONS` or `GITLAB_CI`; immutable |
| keys (transient, cached) | Key id to public key, plus `fetchedAt`; unusable after 24 hours |

Removing a provider removes it from rules. A rule left with none cannot match and is flagged.

## StaticToken

| Field | Rules |
|---|---|
| `uuid`, `name` | Name unique in the account |
| `hash` | SHA-256 of the full token value |
| `createdBy`, `createdAt` | Set once |
| `expiresAt` | Required, at most 90 days after creation |

Usage (`lastUsed`, `useCount`) is kept separately. Revoking deletes the record.

## ExchangedToken (payload, not stored)

| Field | Purpose |
|---|---|
| `v` | Format version |
| `jti` | Identifies the token in the active list |
| `accountUuid`, `epoch` | Checked against the account |
| `ruleUuid`, `providerUuid` | Checked for existence and match |
| `grants` | Issued effective scope: folder UUID and bit mask |
| `claims` | NormalizedClaims at issue |
| `iat`, `exp` | `exp = iat + min(rule lifetime, controller maximum)` |

**Valid on a request** when the MAC is correct, it is unexpired, and every check in [research R10](./research.md#r10-immediate-revocation) passes. **Permissions**: overlap of `grants`, current scope and current `limitTo`.

## NormalizedClaims

`repository`, `branch`, `environment`, `event`, `workflow`, `repositoryId`, `runId`, `runAttempt`, `jobId`, `pullRequest`. All but the last are text or absent; an empty value counts as absent.

## ServiceAccountAuthentication (in memory)

| Variant | Name | Permissions |
|---|---|---|
| Static token | account id | Current scope |
| Exchanged token | account id | As above |
| Build identity | `<id>#<limitKey>` | Limit overlapped with current scope |
| Name only | account id | None |

It has no authorities (not even `authenticated`), stores the account UUID rather than grants from the snapshot, and evaluates live state on each check. It is never serialised.

## BuildLimit

`limitKey` (first 16 hex digits of the SHA-256 of the canonical grant set) → grant set. On a key collision with a different set, a longer prefix is used. An unknown key means no permissions.

## ServiceAccountCause (extends `Cause.UserIdCause`)

`userId` (account id), `accountUuid`, `limitKey`, `tokenName` for static tokens; `providerName`, `ruleName`, `repository`, `branch`, `workflow`, `runId` for exchanged ones. Stored with the build and shown even after the account is deleted. Equality covers all fields so that different runs remain separate when queue items are merged.

## ExchangeHistoryEntry

| Field | Notes |
|---|---|
| `id`, `firstSeen`, `lastSeen`, `count` | Repeats from one run with the same outcome are combined |
| `providerUuid`, `providerName` | |
| `outcome` | `ISSUED`, `NO_MATCH`, `ACCOUNT_DISABLED`, `EMPTY_SCOPE`, `EXPIRED`, `NOT_YET_VALID`, `WRONG_AUDIENCE`, `TOKEN_TOO_LARGE` |
| `matchedRule` | Name and UUID |
| `ruleResults` | Per rule: reason code, failing condition, expected and received values |
| `receivedClaims`, `normalizedClaims` | Text; claims named `*email*` removed |
| `keyId`, `fingerprint` | SHA-256 of the compact ID token |
| `related` | Whether any rule's Repository condition matches |

Retention: 200 entries, of which at most 50 unrelated. `UnverifiedAttempts` is a separate list of reason, minute and count, at most 50.

## ChangeEntry

`at`, `actor` (user id, `SYSTEM` or `configuration`), `action`, `details` (names and permissions, never secrets).

## Relationships

```text
FolderRecord 1 --- * ServiceAccount 1 --- 1..* Grant * --- 1 FolderRecord
                         | 1
                         +--- * TrustRule * --- 1..* IdentityProvider
                         +--- * StaticToken
                         +--- * ExchangeHistoryEntry, ChangeEntry, BuildLimit
```
