# Data Model: Service Accounts & Keyless Pipeline Access

**Plan**: [plan.md](plan.md) | **Decisions**: [research.md](research.md)

All classes are in `jenkins.security.serviceaccounts`. Persisted files use `XmlFile` (atomic writes) and a dedicated `XStream2` with short aliases.

## Files

| File | Content | Written |
|---|---|---|
| `<folder>/service-accounts/folder.xml` | `folderId` | Once, when the folder first owns or is granted to an account |
| `<folder>/service-accounts/accounts.xml` | `ServiceAccount` list | On each change, before it takes effect |
| `<folder>/service-accounts/<account uuid>/activity.xml` | Exchange history, issued runs | Batched, ≤ 5 s |
| `<folder>/service-accounts/<account uuid>/usage.xml` | Static-token usage | Batched, ≤ 1 min |
| `<folder>/service-accounts/<account uuid>/changes.xml` | Change history (last 500) | On each change |
| `$JENKINS_HOME/jenkins.security.serviceaccounts.ServiceAccountsConfiguration.xml` | Providers, maximum lifetime | On save |
| `$JENKINS_HOME/service-accounts/provider-keys/<provider uuid>.json` | Last fetched public keys, fetch time | On key refresh |

No file holds an ID token, an exchanged token or a static token's value.

## ServiceAccount

| Field | Type | Rules |
|---|---|---|
| `uuid` | UUID | Permanent, never reused |
| `name` | String | Unique in the folder under `User.idStrategy()`; passes `Jenkins.checkGoodName`; no `/`, `:` or control characters; `User.isIdOrFullnameAllowed` |
| `description` | String | Optional, plain text |
| `enabled` | boolean | |
| `epoch` | int | Raised by one on every disable |
| `scope` | `Scope` | First grant is the owning folder; may be empty only if other grants exist |
| `rules` | ordered `TrustRule` list | ≤ 50 |
| `staticTokens` | `StaticToken` list | |
| `createdBy`, `createdAt` | String, Instant | |

**Derived**: `id` = `<folder full name>/<name>`, computed from the current folder, never stored.

**Creation** fails if `AllUsers` holds a record for the id, persisted or not, or another account has it.

**States**

| From | Action | To | Effect | Delegation check |
|---|---|---|---|---|
| none | create | enabled | `epoch` = 0 | Yes |
| enabled | disable | disabled | `epoch` + 1; all tokens refused | No |
| disabled | enable | enabled | Valid static tokens work again; old exchanged tokens do not | Yes |
| any | delete, or folder deleted | none | UUID disappears; everything refused | No |
| any | folder moved so that the id equals an existing user's | same, *conflicted* | All tokens refused until renamed or the conflict is removed; monitor shown | n/a |

*Conflicted* is computed from current ids, not stored.

## Scope and Grant

`Scope` = ordered list of at most 32 `Grant { folderId: UUID, permissions: Set<OfferedPermission> }`, at most one per folder.

- `allows(item, permission)`: some grant's folder is the item or one of its ancestors, and the permission or one in its `impliedBy` chain is in that grant.
- `intersect(a, b)`: for each pair of grants where one folder contains the other, the deeper folder with the permissions allowed by both. Same-folder results are merged.
- An unresolvable `folderId` never matches. Deleting a folder removes grants to it everywhere, including in *Limit to*.

## OfferedPermission

Fixed bit positions, never renumbered:

| Bit | Permission | Bit | Permission |
|---|---|---|---|
| 0 | Item/Read | 7 | Item/Delete |
| 1 | Item/Discover | 8 | Run/Update |
| 2 | Item/Build | 9 | Run/Delete |
| 3 | Item/Cancel | 10 | Run/Replay |
| 4 | Item/Workspace | 11 | Run/Artifacts |
| 5 | Item/Configure | 12 | Credentials/View |
| 6 | Item/Create | | |

Resolved with `Permission.fromId`. Missing or disabled permissions are not offered, are rejected on save, and are ignored in decisions.

## TrustRule

| Field | Type | Rules |
|---|---|---|
| `uuid` | UUID | Permanent; a new rule with an old name gets a new one |
| `name` | String | Unique in the account |
| `providers` | Set of provider UUIDs | ≥ 1, each registered; never extended automatically |
| `repository` | Pattern | Required; first segment literal |
| `branch`, `environment`, `event`, `workflow` | Pattern | Optional; blank means unset |
| `limitTo` | `Scope` or null | null = whole account scope; an empty list = no access. Must be within the scope when saved |
| `lifetimeMinutes` | int | 15 to controller maximum when saved; default 60; capped again at each exchange |

**Match** returns "matches" or the first applicable reason: `provider_not_selected`, `pull_request_not_allowed`, `<condition>_missing`, `<condition>_mismatch`. See [contracts/claims.md](contracts/claims.md).

## StaticToken

Wraps `ApiTokenStore.HashedToken` semantics with version `12`: `uuid`, `name`, `hash` (SHA-256 hex), `createdAt`, `createdBy`, `expiresOn` (date).

- `expiresOn` is required: after today and at most 90 days ahead; default 30. The token works through the end of that date in the controller's time zone.
- Usage (`lastUsed`, `useCount`) is kept separately.

## IdentityProvider

| Field | Rules |
|---|---|
| `uuid` | Permanent. Removing and re-adding a provider gives a new one |
| `displayName` | Required |
| `issuer` | HTTPS, no query or fragment, unique, equal to the discovery document's `issuer`. Changing it assigns a new `uuid` |
| `type` | `GITHUB_ACTIONS` or `GITLAB_CI`. Changing it assigns a new `uuid` |

Runtime only: public keys by key id, last success, last attempt, last error.

## AccessTicket

What a request or build may do. Immutable, resolved against the registry at each decision.

| Field | Static token | Exchanged token |
|---|---|---|
| `accountUuid`, `accountId` | ✔ | ✔ |
| `staticTokenUuid` | ✔ | |
| `epoch`, `ruleUuid`, `providerUuid`, `issuedAccess`, `claims`, `runId` | | ✔ |
| `expiresAt` | from the token record | from the payload |

Used by `ServiceAccountAuthentication`, of kind `TOKEN`, `BUILD` (ignores expiry and static-token revocation) or `UNBOUND` (Overall/Read only).

## NormalizedClaims

`repository`, `branch`, `environment`, `event`, `workflow` (each optional), `pullRequest` (boolean), `runId`. Each at most 512 bytes, 1,200 in total.

## ExchangeHistoryEntry

`firstAt`, `lastAt`, `count`, `providerUuid`, `providerName`, `result` (`ISSUED`, `NO_MATCH`, `DISABLED`), `ruleName` or per-rule reasons, `normalizedClaims`, `rawClaims`.

- Merge key: provider, run id, normalized claims, result, matched rule or reasons.
- Raw claims exclude the signature and encoded token. Values of claims whose name contains `email`, and any value containing an email address, are masked before storage. Total size is limited to 8 KB.
- Lists and limits: see [research R14](research.md#r14-history-usage-and-flood-control). Unverified entries hold only a time, a reason category and a count.

## IssuedRun

`ruleUuid`, `providerUuid`, `epoch`, claims, `runId`, `firstIssuedAt`, `lastExpiresAt`, `count`. Display only; removed on expiry; at most 5,000 per account. Entries whose rule, provider or epoch is no longer current are shown as revoked.

## ServiceAccountCause

Extends `Cause.UserIdCause`. Holds the `AccessTicket`, plus the display values `providerName`, `repository`, `branch`, `workflow` and `runId`. Never holds a token. Equality covers all fields, so different runs stay separate when queue items are folded.

## Registry

`ServiceAccountRegistry` holds one immutable snapshot in a volatile field: accounts by UUID, by id key and by static-token hash, and folders by `folderId` and by item instance. It is built after items are loaded, rebuilt by `Jenkins.reload()`, and updated by `ItemListener` on create, move and delete. Changes hold one lock: check, write file, publish. If the write fails nothing is published. Until it is first built, every service-account token is refused.
