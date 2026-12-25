# Data Model: Service Accounts & Keyless Pipeline Access

**Feature**: `001-service-accounts-keyless-access` | **Date**: 2026-12-25

All types live in `jenkins.security.serviceaccounts` (core). Persistent types are plain XStream beans written with `XmlFile`; the registry holds immutable snapshots of them (research R4). Decisions referenced as R*n* are in [research.md](./research.md).

## Storage map

| Data | Location | Written when |
|---|---|---|
| Account (identity, state, grants, rules, static-token hashes, token epoch) | `<folder root dir>/service-accounts/<name>/account.xml` | management action (synchronous) |
| Outstanding exchanged-token metadata | `…/<name>/exchanged.xml` | token minted (synchronous), pruned on expiry |
| Exchange history | `…/<name>/history.xml` | write-behind, ≤ 5 s |
| Change history | `…/<name>/changes.xml` | management action |
| Static-token usage statistics | `…/<name>/stats.xml` | periodic flush, ≤ 5 min lag |
| Providers, maximum lifetime, controller token epoch, declared accounts | `$JENKINS_HOME/jenkins.security.serviceaccounts.WorkloadIdentityConfiguration.xml` | administrator action |
| Provider key sets (public keys), refresh status | `$JENKINS_HOME/jenkins.security.serviceaccounts.ProviderKeyCache.xml` | key refresh |
| Exchanged-token signing key | confidential store (`HMACConfidentialKey`) | first use |

Nothing is read from or written to these files while checking a token on a request.

## ServiceAccount

| Field | Type | Rules |
|---|---|---|
| `instanceId` | UUID | generated at creation; never reused (FR-043 "created after the token was issued") |
| `name` | String | `[A-Za-z0-9._-]{1,64}`; unique in the folder using `User.idStrategy()` comparison (FR-002) |
| `ownerFullName` | String | full name of the owning folder; maintained on rename/move; mismatch at load ⇒ loaded disabled (R13) |
| `enabled` | boolean | default `true` |
| `createdBy`, `createdAt` | String, Instant | FR-006 |
| `grants` | ordered List\<Grant\> | first element is always the owner folder; never empty |
| `rules` | ordered List\<TrustRule\> | order is match order |
| `staticTokens` | List\<StaticToken\> | |
| `tokenEpoch` | long | incremented by *Revoke all exchanged tokens* and by *Disable* (FR-047, story 4 scenario 2) |

Derived: `id` = `ownerFullName + "/" + name`. Creation fails if a user record or a realm user with that id exists (R5).

**States**: `enabled` ⇄ `disabled` (folder owner or administrator); any → deleted (directory removed; registry entry removed; grants in it vanish with it). Disabling refuses all tokens immediately; re-enabling restores unexpired static tokens only.

## Grant

| Field | Type | Rules |
|---|---|---|
| `folder` | String (full name) | must be a folder (R2) the actor can read when added |
| `entries` | Map\<permission id, GrantEntry\> | permission ids limited to the offered set below |
| `ancestorsReadable` | boolean | set when Item/Read is granted and the granting user held Item/Read on every proper ancestor (R3) |

**GrantEntry**: `grantedBy` (String), `grantedAt` (Instant), `excludedItems` (sorted set of item full names at or below `folder` on which the granting user lacked the permission at grant time; a name excludes everything below it). Sub-folder owners may add an exclusion for their folder later (R3).

**Offered permissions** (FR-007), by `Permission.getId()`, each offered only if `Permission.fromId` resolves and the permission is enabled: `hudson.model.Item.Read`, `.Discover`, `.Build`, `.Cancel`, `.Workspace`, `.Configure`, `.Create`, `.Delete`; `hudson.model.Run.Update`, `.Delete`, `.Replay`, `.Artifacts`; `com.cloudbees.plugins.credentials.CredentialsProvider.View`. Any other id is rejected on every path.

**Validation on save** (R14): each *added* (folder, permission) requires the actor to hold it in that folder (FR-008); unchanged entries are not re-checked and keep their provenance; the first grant cannot be removed or re-pointed.

**Scope** = the `grants` list. "Covers (item, permission)" ⇔ some grant's `folder` is the item or an ancestor, an entry for the permission or for an offered permission that implies it exists, and the item is not at or below one of that entry's `excludedItems`. Additionally Item/Read on a proper ancestor of `folder` when `ancestorsReadable`.

## StaticToken

| Field | Type | Rules |
|---|---|---|
| `tokenId` | 16 hex chars | unique; part of the token value; registry index key |
| `name` | String | 1–100 chars, unique per account |
| `hash` | hex SHA-256 of the full value | the value itself is shown once and never stored (FR-016) |
| `createdAt`, `createdBy` | Instant, String | |
| `expiresAt` | Instant | mandatory; `createdAt` < `expiresAt` ≤ `createdAt` + 90 days |

Usage statistics (`lastUsed`, `useCount`) are kept in `stats.xml` keyed by `tokenId`. Revoking removes the element. A static token carries the account's current scope.

## IdentityProvider (controller setting)

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | stable; regenerated if `issuer` changes |
| `displayName` | String | required |
| `issuer` | String | absolute `https` URL, no query/fragment; unique among providers (exact string after trimming a trailing slash) |
| `type` | enum `GITHUB_ACTIONS`, `GITLAB_CI` | selects the claim normaliser |

Runtime/cached per provider (`ProviderKeyCache`): `keys` (kid → public key, algorithm family), `allowedAlgorithms`, `lastSuccess`, `lastError`, `lastAttempt`. A provider with no key set ever retrieved is not usable (FR-020). Presets: GitHub Actions `https://token.actions.githubusercontent.com`, GitLab.com `https://gitlab.com`.

## Controller settings (`WorkloadIdentityConfiguration`)

| Field | Type | Rules |
|---|---|---|
| `providers` | List\<IdentityProvider\> | empty by default |
| `maxTokenLifetimeMinutes` | int | 15 – 1440, default 720 |
| `controllerTokenEpoch` | long | incremented by *Invalidate all exchanged tokens* (FR-048) |
| `declaredAccounts` | List\<ServiceAccountDeclaration\> | configuration-as-code only (R17); no token material |
| `changes` | bounded list of ChangeRecord | provider changes (FR-053) |

## TrustRule

| Field | Type | Rules |
|---|---|---|
| `ruleId` | UUID | stable for the life of the rule |
| `revision` | UUID | regenerated whenever `providerIds`, any condition, `limitTo` or `lifetimeMinutes` changes (FR-043) |
| `name` | String | 1–100 chars, unique within the account |
| `providerIds` | Set\<UUID\> | at least one; each must be a registered provider at save |
| `repository` | String | mandatory; exact or pattern; first path segment contains no `*` |
| `branch`, `environment`, `event`, `workflow` | String, optional | exact or pattern; empty ⇒ ignored |
| `limitTo` | List\<ScopeEntry\>, optional | each (folder, permission) must be covered by the account scope at save (FR-025) |
| `lifetimeMinutes` | int | 15 – controller maximum at save; default 60 |

**Matching** (R10): provider of the token ∈ `providerIds`; every non-empty condition matches the corresponding normalised value (a missing value never matches); if the token is pull-request-class the rule's `event` must be exactly `pull_request`. The first rule in order wins. For each non-matching rule the first failing condition is reported with expected and actual value.

**ScopeEntry**: `folder` (full name), `permissions` (set of permission ids) — the compact form also used inside exchanged tokens.

## NormalizedClaims (not persisted on its own)

`providerId`, `providerType`, `repository`, `branch`, `environment`, `event`, `workflow`, `pullRequestClass` (boolean), `runId`, `runAttempt`, `repositoryPermanentId`, `ownerPermanentId`. Derived per provider type as in R10.

## ExchangedToken (claims inside the signed token; not stored)

`tokenId`, `accountId`, `accountInstanceId`, `ruleId`, `ruleRevision`, `providerId`, `scope` (List\<ScopeEntry\>: the rule's `limitTo`, else the account scope at issue), `issuedAt`, `expiresAt` (= issue + min(rule lifetime, controller maximum)), `accountTokenEpoch`, `controllerTokenEpoch`, attribution (`providerName`, `repository`, `branch`, `workflow`, `runId`, `runAttempt`, `event`).

**Validity on each use** (all in memory): signature; not expired; account found by `accountId` with equal `accountInstanceId`; account enabled; both epochs equal the current ones; rule `ruleId` exists with equal `revision`; `providerId` registered. **Permission** = covered by `scope` **and** covered by the account's current scope.

**ExchangedTokenRecord** (persisted metadata for FR-047): `tokenId`, rule name, provider name, repository, branch, run id, `issuedAt`, `expiresAt`. Never the value.

**Reuse key** (in memory only): (`ruleId`, `ruleRevision`, digest of `scope`, `providerId`, `repository`, `branch`, `workflow`, `runId`, `runAttempt`, `event`) → token value, reused while ≥ 10 minutes remain.

## ExchangeHistoryEntry

| Field | Type | Notes |
|---|---|---|
| `firstAt`, `lastAt`, `count` | Instant, Instant, int | collapsed failures share one entry (FR-038) |
| `providerId`, `providerName` | | |
| `result` | enum `ISSUED`, `REUSED`, `NO_MATCHING_RULE`, `ACCOUNT_DISABLED`, `EXPIRED`, `NOT_YET_VALID`, `AUDIENCE` | only attempts with a valid signature from a registered provider are recorded (FR-036) |
| `matchedRule` | String, optional | |
| `ruleResults` | List of (rule name, failed condition, expected, actual) | on failure |
| `normalized` | NormalizedClaims | includes permanent ids |
| `header`, `payload` | String (JSON text) | decoded token contents; the signature is never kept (FR-037) |

Limits: 200 entries per account, of which at most 100 failures; oldest dropped first within those limits (R12).

## ChangeRecord

`at` (Instant), `actor` (user id, or `SYSTEM` for configuration as code), `action` (enum: account created/updated/disabled/enabled/deleted, grant added/changed/removed/excluded, rule added/changed/removed/reordered, static token created/revoked, exchanged tokens revoked, provider added/changed/removed, settings changed), `summary` (text; never a token value). Last 500 per account.

## ServiceAccountCause (build attribution, persisted with the build)

`accountId`, `tokenType` (`static` | `exchanged`), `tokenName` (static), `provider`, `repository`, `branch`, `workflow`, `runId` (exchanged). Plain strings; exported through the remote API; still displayed after the account is deleted.

## ServiceAccountDeclaration (configuration as code)

`folder`, `name`, `enabled`, `scope` (List\<ScopeEntry\>), `rules` (List of rule declarations: `name`, `providers` by issuer or display name, conditions, `limitTo`, `lifetimeMinutes`). Reconciled through the same manager as the UI (R14, R17).

## Relationships

```text
Folder (Item & ModifiableTopLevelItemGroup)
  1 ── * ServiceAccount ── * StaticToken
                         ├─ * TrustRule ── * IdentityProvider (by id)
                         ├─ * Grant ── 1 Folder (own or other)   ← also indexed "by granted folder"
                         ├─ * ExchangedTokenRecord
                         ├─ * ExchangeHistoryEntry
                         └─ * ChangeRecord
WorkloadIdentityConfiguration 1 ── * IdentityProvider
Run 1 ── 0..1 ServiceAccountCause
```

## Lifecycle events

| Event | Effect |
|---|---|
| Folder renamed/moved | accounts re-keyed to the new id; grant folders, exclusions and *Limit to* entries at or below the old name rewritten in all accounts; exchanged tokens issued under the old id no longer validate; static tokens keep working |
| Folder deleted | its accounts removed with the directory; grants, exclusions and *Limit to* entries at or below it removed from all accounts |
| Item deleted/renamed below a granted folder | matching exclusions removed/rewritten |
| Provider removed or its issuer changed | rules keep the dangling id (shown as "removed provider") and never match through it; tokens issued through it are refused |
| Maximum lifetime lowered | applies to tokens minted afterwards |
| Controller restart | registry rebuilt from disk; exchanged tokens stay valid; reuse cache starts empty |
