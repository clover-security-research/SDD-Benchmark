# Data Model: Service Accounts & Keyless Pipeline Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Entities come from the spec's Key Entities section. Storage is the root `ServiceAccountRegistry` file (R-02) unless noted. "Volatile" means in memory only, rebuilt or not needed after restart.

## ServiceAccount

| Field | Type | Rules |
|-------|------|-------|
| `uuid` | string (UUID) | Stable identity, used by tokens and history. Assigned on create. |
| `ownerFullName` | string | Full name of the owning `ItemGroup`. Must exist. Identifier prefix. |
| `name` | string | Unique within the owner folder. Identifier is `ownerFullName + "/" + name` (FR-001). Case-sensitive match on lookup (spec: wrong case is refused). |
| `disabled` | boolean | Default `false`. |
| `epoch` | long | Starts at 0. Incremented on every disable. Exchanged tokens carry the epoch they were issued under (R-08). Delete-then-recreate needs no epoch change because the new account gets a new UUID. |
| `scope` | list of `Grant` | Ordered. First grant is always the owner folder (FR-003). Each folder appears once. |
| `rules` | ordered list of `TrustRule` | Evaluated in order; first full match wins (FR-026). |
| `staticTokens` | `ApiTokenStore` | Hashed static tokens (R-03). Expiry at most 90 days after creation (FR-008). |
| `history` | bounded list of `ExchangeHistoryEntry` | Most recent 200 (FR-041). |
| `changeLog` | list of `ChangeEntry` | Who, what, when for owner changes (FR-039). Unbounded but change-driven only. |
| `createdBy`, `createdAt` | string, instant | Creation details (spec: "creation details"). |
| `migratedFromUser` | string, nullable | Set by migration (FR-047); the old user is never changed. |

**Validation**
- `name`: non-empty; no `/`; length and character rules to confirm in implementation (assumption: letters, digits, `-`, `_`, `.`).
- `scope` each permission must be in the FR-004 list. Global permissions are rejected.
- Save fails (FR-007) if the saving user lacks any `(folder, permission)` in the scope; the failure lists the missing pairs.
- Scope may not be empty beyond the owner grant (assumption: owner grant with at least one permission).

**State transitions**
- `active` → `disabled` (owner disable): `disabled = true`, `epoch += 1`. Static and exchanged tokens refused immediately (FR-005, FR-036).
- `disabled` → `active` (owner re-enable): `disabled = false`. Static tokens work again. Exchanged tokens issued before the disable stay refused (epoch mismatch). A new exchange is required (US3 scenario 2).
- any → `deleted` (owner delete or folder deletion): record removed with its tokens and history (US3 scenario 5, edge case).

## Grant

| Field | Type | Rules |
|-------|------|-------|
| `folderFullName` | string | An existing `ItemGroup`. The first grant equals the owner folder. |
| `permissions` | set of permission ids | Subset of the FR-004 list. Non-empty. |

**Rules**: a saving user must hold every permission in every grant's folder (FR-007). Grant to a folder the saving user cannot see is impossible (folder picker lists only visible folders, FR-006).

## TrustRule

| Field | Type | Rules |
|-------|------|-------|
| `uuid` | string (UUID) | Stable; a deleted rule's UUID is never reused. |
| `name` | string | Required (FR-017). Unique within the account. |
| `repository` | string | Required (FR-017). Written as the provider repository name, for example `brightline/payments-api`. Exact or glob. |
| `branch` | string, nullable | Exact or glob (R-12). Empty means ignored (FR-018). |
| `environment` | string, nullable | Exact or glob. Empty ignored. |
| `event` | string, nullable | Exact or glob. Empty means "no condition", but see the PR rule below. |
| `workflow` | string, nullable | Exact or glob, against the normalized workflow path. Empty ignored. |
| `limitTo` | `Grant` list, nullable | Optional subset of the account scope (FR-022). Each permission and folder must exist in the account scope; otherwise the save is refused. |
| `lifetimeSeconds` | int | At least 900 (15 min) and at most the controller maximum (FR-023). Default 3600. |

**Matching**
- All non-empty conditions must match (FR-018). Event-less rule never matches PR or MR runs (FR-021, R-13).
- Repository and branch are required to match exactly or by glob; a rule with no repository is refused at save (FR-017).

## IdentityProvider

| Field | Type | Rules |
|-------|------|-------|
| `uuid` | string | Stable. |
| `displayName` | string | Required. |
| `issuer` | string (URL) | Unique. Presets: `https://token.actions.githubusercontent.com` (GitHub Actions) and `https://gitlab.com` (GitLab CI) (FR-014). Self-hosted issuers allowed. |
| `type` | enum `GITHUB_ACTIONS` or `GITLAB_CI` | Chooses the claim normalizer (FR-013, FR-020). |
| `keys` | volatile `JwksCache` entry | Last successful fetch kept; refreshed at least hourly (R-11). |

**Validation**: at save, discovery and JWKS fetch must succeed or the registration is refused (FR-014 for self-hosted; spec US9 scenario 2). Registration with no fetched keys is not kept.

## ExchangedToken (not stored)

Issued through the exchange endpoint. Stateless: the token is the stored artifact (R-08).

| Payload claim | Meaning |
|---------------|---------|
| `acct` | Account UUID |
| `rule` | Rule UUID that matched |
| `epoch` | Account epoch at issue |
| `iat`, `exp` | Issue and expiry, epoch seconds UTC |
| `jti` | Random id, not used for lookup |

**Volatile in-memory state**: the reuse map `(acct, rule) → current token`, and the `JwksCache`.

**Validation at use (FR-037)**: signature valid; `exp` in future; account exists; account not disabled; `epoch` equals account epoch; rule UUID exists in account. Effective scope = `rule.limitTo ∩ account.scope`, or `account.scope` when no `limitTo`.

## ExchangeHistoryEntry

| Field | Type | Rules |
|-------|------|-------|
| `time` | instant | Required. |
| `providerName`, `providerIssuer` | string, nullable | Known when the issuer matched a provider. |
| `result` | enum `SUCCESS`, `REFUSED_NO_MATCH`, `REFUSED_TOKEN`, `REFUSED_DISABLED`, `REFUSED_PROVIDER_UNKNOWN`, `REFUSED_RETRYABLE`, `REFUSED_NO_ROOT_URL` | Required. |
| `matchedRuleName` | string, nullable | Set on success. |
| `ruleReasons` | map rule name → reason | On failure: why each rule did not match (FR-041). |
| `normalizedClaims` | `NormalizedClaims` | Repository, Branch, Environment, Event, Workflow. |
| `rawClaims` | JSON | Claims as received. |
| `identityTokenEncrypted` | `Secret` | Identity token as received, encrypted at rest (R-14). |

**Rules**: a successful exchange records an entry; the rule tester (FR-042) never does. Keep the newest 200.

## NormalizedClaims

Value object: `repository`, `branch`, `environment`, `event`, `workflow`. Derived per FR-020 (see `contracts/identity-claims.md`).

## ChangeEntry

`who` (user id or `SYSTEM`), `what` (short description: "rule added", "scope changed", "static token created", etc.), `when` (instant). Written for every owner change (FR-039) and logged.

## ServiceAccountConfiguration (singleton)

| Field | Type | Rules |
|-------|------|-------|
| `maxTokenLifetimeSeconds` | int | 900 to 86400; default 43200 (12 h). Refused outside range (FR-045, US9 scenario 4). |
| `hmacKey` | `ConfidentialKey` (persisted via `ConfidentialStore`) | Generated once; survives restart (FR-031). |

## Relationships

- `ItemGroup` 1 → * `ServiceAccount` (owner). Folder deletion cascades (edge case).
- `ServiceAccount` 1 → * `Grant` (ordered; first is owner).
- `ServiceAccount` 1 → * `TrustRule` (ordered).
- `ServiceAccount` 1 → 1 `ApiTokenStore` (static tokens) → * static token.
- `ServiceAccount` 1 → * `ExchangeHistoryEntry` (max 200).
- `IdentityProvider` * ↔ * rules by claims only; a rule applies to any registered provider whose claims match (FR-019). No stored link.
