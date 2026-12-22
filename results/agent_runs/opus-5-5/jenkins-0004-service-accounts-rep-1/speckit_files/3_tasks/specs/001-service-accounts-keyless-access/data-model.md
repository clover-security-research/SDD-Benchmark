# Data Model: Service Accounts & Keyless Pipeline Access

**Feature**: `001-service-accounts-keyless-access` | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All classes are in `jenkins.security.serviceaccounts` (sub-packages noted). Persisted objects are
serialized with XStream2 through `XmlFile`; times are epoch milliseconds unless stated.

## Overview

```text
WorkloadIdentityConfiguration 1 ── * WorkloadIdentityProvider ── 1 JwksCache (memory + jwks/<id>.json)

Folder (AbstractItem & DirectlyModifiableTopLevelItemGroup)
  └── 0..* ServiceAccount ──1── Scope ──1..*── Grant ──> ItemGroup (by full name)
              │  ├── 0..* TrustRule ──*── providerIds ──> WorkloadIdentityProvider
              │  │            └── 0..1 Limit-to Scope (⊆ account Scope)
              │  ├── 1 StaticTokens (ApiTokenStore) + StaticTokenStats
              │  ├── 1 ExchangeHistory (≤ 200 ExchangeHistoryEntry)
              │  ├── 1 ChangeHistory (≤ 500 ChangeEntry)
              │  └── 1 backing hudson.model.User (+ ServiceAccountUserProperty)
              └── ExchangedToken (self-contained; not stored) ── ExchangedTokenCache (memory)

Run ── ServiceAccountCause (extends Cause.UserIdCause)
```

## ServiceAccount

File: `<folder rootDir>/service-accounts/<name>/config.xml`

| Field | Type | Notes / validation |
|-------|------|--------------------|
| `name` | String | `[A-Za-z0-9][A-Za-z0-9._-]{0,63}`; unique in folder, case-insensitive |
| `uuid` | String | random UUID at creation; the "identity marker"; never changes (also across folder renames) |
| `folderFullName` | transient, derived | from directory location at load; never trusted from XML |
| `id` | derived | `folderFullName + "/" + name` (FR-001) |
| `description` | String | optional, ≤ 1 000 chars |
| `enabled` | boolean | default `true` |
| `disabledAt` | long | 0 if never disabled; set to now on each disable |
| `scope` | `Scope` | see below |
| `rules` | `List<TrustRule>` | ordered |
| `staticTokens` | `ApiTokenStore` + `Map<uuid, StaticTokenMeta>` | hashes only |
| `createdBy`, `createdAt` | String, long | |
| `managedByCasC` | boolean | set when created/updated by CasC (UI shows a notice) |

**Validation (on every save path)**: id must not collide with an existing `User` (per `IdStrategy`) at
creation; scope valid (see Scope); rules valid; FR-008/R-13 permission check for the saving user unless
administrator or CasC/import path.

**State transitions**

```text
          create                 disable                      delete
 (none) ─────────► Enabled ◄────────────────► Disabled ─────────────────► (gone)
                     │        re-enable                 ▲
                     └──────────────────────────────────┘ delete
```

| Transition | Effects |
|------------|---------|
| create | backing `User` created; audit entry; registry indexed |
| disable | `enabled=false`, `disabledAt=now`; reuse cache cleared; all tokens refused; exchanges refused |
| re-enable | `enabled=true`; unexpired, unrevoked static tokens work again; exchanged tokens with `iat ≤ disabledAt` stay refused |
| delete | directory removed; backing `User` deleted; registry entry removed (old `uuid` never matches again) |
| folder rename/move | id changes; backing `User` replaced; grants re-keyed; cache cleared; exchanged tokens with old id refused |

## Scope and Grant

| Entity | Field | Type | Notes |
|--------|-------|------|-------|
| `Scope` | `grants` | `List<Grant>` | ordered; `grants[0].folder == account folder` (FR-003); ≤ 50 grants; no duplicate folders |
| `Grant` | `folder` | String | full name of an `ItemGroup` item that exists at save time |
| | `permissions` | `Set<String>` | permission ids, each in the allowed list (FR-004); non-empty |

Allowed permission ids (FR-004, `ServiceAccounts.ALLOWED_PERMISSIONS`): `hudson.model.Item.Read`,
`.Discover`, `.Build`, `.Cancel`, `.Workspace`, `.Configure`, `.Create`, `.Delete`,
`hudson.model.Run.Update`, `.Delete`, `.Replay`, `.Artifacts`, and
`com.cloudbees.plugins.credentials.CredentialsProvider.View` when resolvable. Global permissions are
rejected on every path.

**Derived operations**

- `effective(token) = recordedScope ∩ account.scope ∩ rule.limitTo?` — intersection by folder name,
  then by permission set; empty grants dropped.
- `allows(item, permission)` — see research R-10 (granted folder or below, implication chain,
  ancestor traversal Read, views, Overall/Read).

## TrustRule

| Field | Type | Notes / validation |
|-------|------|--------------------|
| `uuid` | String | identity; tokens bind to it |
| `name` | String | unique per account; `[A-Za-z0-9._-]{1,64}` |
| `providerIds` | `List<String>` | ≥ 1, each a registered provider id (FR-020) |
| `repository` | String (glob) | required; first segment literal (R-6) |
| `branch`, `environment`, `event`, `workflow` | String (glob) | optional; empty = ignored (Event: see FR-022) |
| `limitTo` | `Scope` (nullable) | ⊆ account scope; validated on save (FR-023, FR-008) |
| `lifetimeMinutes` | int | 15 ≤ x ≤ controller max; default 60 (FR-024) |

Changing conditions keeps `uuid`; tokens whose recorded claims no longer satisfy the conditions are
refused. Changing `lifetimeMinutes` affects new exchanges only; narrowing `limitTo` applies at once
through the intersection. Deleting removes the `uuid` → tokens refused. Matching semantics:
[contracts/claims-and-rule-matching.md](./contracts/claims-and-rule-matching.md).

## WorkloadIdentityProvider (`oidc`)

Stored in `jenkins.security.serviceaccounts.oidc.WorkloadIdentityConfiguration.xml`.

| Field | Type | Notes |
|-------|------|-------|
| `id` | String | generated, stable; referenced by rules and tokens |
| `displayName` | String | required, unique |
| `issuerUrl` | String | HTTPS, no query/fragment, unique, exact-match against `iss` |
| type | subclass | `GitHubActionsProvider` or `GitLabProvider` (`ProviderType` decides claim normalization) |

Runtime (not persisted in the config): `JwksCache` → `Map<kid, PublicKey>`, `lastFetchOk`,
`lastFetchError`, `lastAttempt`, `lastUnknownKidRefresh`. Last good JWKS JSON is persisted in
`workload-identity/jwks/<id>.json`.

Removing a provider removes it from every rule's `providerIds` (rules left with none become inactive and
are flagged in the UI) and invalidates tokens issued through it (provider no longer listed).

`WorkloadIdentityConfiguration.maxTokenLifetimeMinutes`: int, 15–1440, default 720 (FR-017).

## Static token

`ApiTokenStore.HashedToken` (uuid, name, creationDate, expirationDate, SHA-256 hash) plus:

| Field | Type | Notes |
|-------|------|-------|
| `createdBy` | String | user id |
| `lastUsed`, `useCount` | long | `StaticTokenStats`, memory + `token-stats.xml` (debounced) |

Validation: name 1–64 chars unique per account; `expirationDate` required, today < date ≤ today + 90 days.
Revocation removes the hash (FR-011). Value shown once.

## ExchangedToken (`token`, not stored)

Payload fields: `v` (1), `jti`, `acct`, `acctUuid`, `rule` (uuid), `ruleName`, `prov`, `repo`, `branch`,
`env`, `event`, `workflow`, `run`, `scope` (grants), `iat`, `exp`. Encoding and checks: research R-7 and
[contracts/token-authentication.md](./contracts/token-authentication.md).

`ExchangedTokenCache` entry: context key → (token value, `exp`). Memory only; cleared per account on any
account change.

## NormalizedClaims (`oidc`)

`providerId`, `providerType`, `repository`, `branch` (may be empty), `environment`, `event` (PR-class →
`pull_request`), `workflow` (path), `runId`, plus `subject`, `issuedAt`, `expiresAt` for display.

## ExchangeHistoryEntry (`exchange`)

File: `exchange-history.xml` (ring buffer, 200, oldest dropped).

| Field | Type | Notes |
|-------|------|-------|
| `id` | String | used by the Rule tester reference |
| `time` | long | |
| `providerId` | String | nullable if issuer unknown |
| `result` | enum | `ISSUED`, `REUSED`, `NO_MATCHING_RULE`, `ACCOUNT_DISABLED`, `VERIFICATION_FAILED`, `PROVIDER_KEYS_UNAVAILABLE`, `ROOT_URL_NOT_CONFIGURED` |
| `failureStep` | String | e.g. `token expired`, `audience mismatch` |
| `matchedRule` | String | rule name if any |
| `ruleReasons` | `List<String>` | one per non-matching rule |
| `normalizedClaims` | NormalizedClaims | |
| `rawHeader`, `rawClaims` | String (JSON) | decoded; signature never stored (FR-035); ≤ 16 KiB; marked "unverified" when verification failed |
| `signatureVerified` | boolean | |

## ChangeEntry

`time`, `user`, `action` (`CREATED`, `UPDATED_SCOPE`, `RULE_ADDED`, `RULE_UPDATED`, `RULE_DELETED`,
`RULES_REORDERED`, `TOKEN_CREATED`, `TOKEN_REVOKED`, `DISABLED`, `ENABLED`, `RENAMED`, `IMPORTED`,
`CASC_APPLIED`), `details` (human-readable diff; never token values).

## ServiceAccountAuthentication (`auth`, runtime)

Spring `AbstractAuthenticationToken`: principal/name = account id, no authorities, `isAuthenticated()`
true, fields `accountUuid`, `tokenType` (`STATIC` / `EXCHANGED` / `IMPERSONATED`), `ExchangedToken`
payload (exchanged only). Effective scope is computed from the registry at every permission check.

## ServiceAccountUserProperty

Hidden `UserProperty` on the backing `User`: `accountUuid`, `folderFullName`. Its descriptor is not
user-configurable (`isEnabled()` false for the configure page).

## ServiceAccountCause

`extends Cause.UserIdCause`: `accountId`, and for keyless access `providerDisplayName`, `repository`,
`branch`, `workflow`, `runId`. Short description: "Started by service account {0}" (+ "via {provider}:
{repository}@{branch}, workflow {workflow}, run {runId}").

## ServiceAccountsConfiguration (CasC holder)

`List<ServiceAccountDeclaration>`: `folder`, `name`, `description`, `enabled`, `scope`, `rules`
(provider referenced by `displayName` or `issuerUrl`). Reconciled per R-15.
