# Data Model: Service Accounts & Keyless Pipeline Access

**Feature**: 001-service-accounts-keyless | **Date**: 2026-12-24 | **Inputs**: [spec.md](./spec.md) Key Entities, [research.md](./research.md)

Persisted entities live in `$JENKINS_HOME/service-accounts.xml` (D2). Runtime entities live only in memory (D5, D15). Names are Java type names in `jenkins.security.serviceaccount` (see plan.md Project Structure).

## Entities

### ServiceAccount (persisted)

| Field | Type | Rules |
|---|---|---|
| `id` | String | `<group full name>/<name>`, immutable after creation. Unique across the controller. |
| `name` | String | Non-empty; no `/`; unique within its group. |
| `ownerGroup` | String | Full name of the owning `ItemGroup`. Equals the prefix of `id`. |
| `enabled` | boolean | `false` = disabled. |
| `disabledAt` | Instant, nullable | Set when disabled; kept after re-enable (D5). |
| `grants` | List<ScopeGrant> | Ordered. First grant always has `folder` = `ownerGroup`. |
| `rules` | List<TrustRule> | Ordered (FR-019). |
| `staticTokens` | List<StaticToken> | Hashed; see below. |
| `history` | List<AuditEntry> | Admin changes; unbounded, but each is small. |
| `createdBy`, `createdAt` | String, Instant | Set once. |

**Validation**: at least one grant; first grant folder equals `ownerGroup`; no duplicate folder in `grants`; `id` and `name` checked for `/`, whitespace and length (≤ 100).

### ScopeGrant (persisted, value object)

| Field | Type | Rules |
|---|---|---|
| `folder` | String | Full name of an `ItemGroup` that exists when saved. |
| `permissions` | Set<ScopePermission> | Non-empty. Each value must be in the allowed list (FR-004); Overall/Read is implicit and not stored. |

### ScopePermission (enum-like, value)

Allowed values, mapped to Jenkins permissions: `ITEM_READ`, `ITEM_DISCOVER`, `ITEM_BUILD`, `ITEM_CANCEL`, `ITEM_WORKSPACE`, `ITEM_CONFIGURE`, `ITEM_CREATE`, `ITEM_DELETE`, `RUN_UPDATE`, `RUN_DELETE`, `RUN_REPLAY`, `RUN_ARTIFACTS`, `CREDENTIALS_VIEW` (only when the Credentials plugin is present, D17). Global permissions are not representable (FR-004).

### StaticToken (persisted)

| Field | Type | Rules |
|---|---|---|
| `uuid` | String | Stable id shown in UI. |
| `name` | String | Unique within the account; ≤ 100 characters. |
| `hashedValue` | String | Hash of the plain value, as in `ApiTokenStore` (D3). Plain value never stored. |
| `expiresAt` | LocalDate | Creation date plus at most 90 days (FR-009). |
| `revoked` | boolean | Revoked tokens are refused. |
| `lastUsedAt` | Instant, nullable | Updated in memory; flushed on a debounced schedule (D5). |

**State**: `active` → (`expired` when `now > expiresAt`) or `revoked`. Expired and revoked tokens are kept, never deleted automatically (edge case: history stays visible).

### TrustRule (persisted)

| Field | Type | Rules |
|---|---|---|
| `id` | String (UUID) | Never reused. Deleting a rule removes its id from the registry, so tokens minted through it are refused (FR-008). |
| `name` | String | Unique within the account. |
| `repository` | String | Required (FR-014). Glob allowed. |
| `branch` | String, nullable | Glob. Empty = not constrained. |
| `environment` | String, nullable | Glob. Empty = not constrained. |
| `event` | String, nullable | Exact or glob. Empty = not constrained. A PR run matches only if this names the PR event (FR-016). |
| `workflow` | String, nullable | Glob. Empty = not constrained. |
| `limitTo` | List<ScopeGrant>, nullable | Subset of the account's scope. Saving fails if it exceeds the account's scope (FR-017). Null = full scope. |
| `lifetime` | Duration | 15 minutes ≤ value ≤ controller maximum; default 1 hour (FR-018). |

**Validation**: `repository` required; glob syntax checked (`*`, `?` only); `limitTo` ⊆ account scope, checked with the same per-folder permission rule as FR-005.

### IdentityProvider (persisted, controller-level)

| Field | Type | Rules |
|---|---|---|
| `displayName` | String | Required. |
| `type` | enum | `GITHUB_ACTIONS` or `GITLAB_CI`. |
| `issuer` | String (URL) | Unique across providers (duplicate refused). Presets: `https://token.actions.githubusercontent.com`, `https://gitlab.com`. Self-hosted allowed. |
| `jwks` (runtime) | in memory | Cached keys; see JwksCache below. Not persisted. |

Controller-level settings (same file, FR-013): `maxTokenLifetime` (default 12 h, range 15 min to 24 h), and `rootUrl` is read from Jenkins, not stored here.

### AuditEntry (persisted, per account)

`time` (Instant), `editor` (user id, or `anonymous`), `action` (enum: created, edited, disabled, enabled, deleted, token-created, token-revoked, rule-added, rule-edited, rule-deleted, rule-reordered, scope-changed), `summary` (String). No token values (FR-038).

## Runtime entities (memory only)

### AccountSnapshot (registry, immutable)

Built from `ServiceAccount` on load and on every admin edit; replaced atomically.

| Field | Notes |
|---|---|
| `id`, `enabled`, `disabledAt` | Copied from the account. |
| `grants` | Map folder → permission set. |
| `rules` | Map rule id → rule with its effective `limitTo` map. |
| `staticTokensByUuid` | Hash + expiry + revoked flag, for Basic and Bearer static checks. |

### ServiceAccountAuthentication (per request)

The Authentication attached to a request authenticated by a service-account token. Holds: account id, token kind (`STATIC` or `EXCHANGED`), token uuid or `jti`, effective scope (computed in D5 step 5), and provenance (`provider`, `repository`, `branch`, `workflow`, `run`, `event`) when exchanged. Never a `User`.

### ExchangedTokenPayload (self-contained, D4)

`v` (version, 1), `acct`, `rule` (UUID), `jti`, `iat`, `exp`, `grants` (issue-time grants after Limit-to), `prov`, `repo`, `branch`, `workflow`, `run`, `event`. Encoded as base64url JSON, followed by a MAC (D4). Contains no secret.

### JwksCache

Per provider: `kid` → RSA public key, `fetchedAt`, `lastError`. Refreshed hourly and once on unknown `kid` (D10). If never fetched, exchanges from that issuer are refused with "keys not yet available for issuer".

### LiveTokenEntry (D15)

Key: (account id, rule id, repository, branch, run). Value: token string, `exp`. Pruned when `exp - now < 10 min` or expired.

### ExchangeAttempt (history, D21)

`time`, `provider` (issuer or display name), `result` (`ISSUED` or `REFUSED`), `matchedRule` (name, on success), `reasons` (one per rule on refusal, or the gate reason such as "account disabled" or "issuer not registered"), `normalizedClaims`, `rawClaims`. **No identity token field exists** (FR-033). Ring buffer of 200 per account (FR-032).

## Relationships

- Account 1 — N ScopeGrant (ordered, first = own group).
- Account 1 — N TrustRule (ordered).
- Account 1 — N StaticToken.
- Account 1 — N AuditEntry.
- Account 1 — N ExchangeAttempt (in memory, capped at 200).
- TrustRule 0..1 — 1 Limit-to list (subset of Account grants).
- IdentityProvider is controller-level; a TrustRule applies to every provider (FR-015), so it has no provider reference.
- ExchangedToken references Account and TrustRule by id only; it is validated against current state on each use (D5).

## Derived rules (single source of truth)

- **Effective scope** of any token = token grants ∩ account grants (current) ∩ rule Limit-to (current, if any). Intersection is per folder: a permission survives only if present in all three for that folder (FR-007).
- **Token refused** when: signature or static hash fails; expired; account missing or disabled; `iat` ≤ `disabledAt` for exchanged tokens; rule id missing (exchanged); static token revoked or expired.
- **PR isolation**: normalized Event is PR ⇒ only rules whose `event` names the PR event can match (FR-016).

## State transitions

- **Account**: `enabled` ⇄ `disabled` (disabling records `disabledAt`; re-enabling clears nothing that would revive older exchanged tokens). `deleted` is terminal and revokes all tokens.
- **Static token**: `active` → `expired` (by date) or `revoked` (terminal).
- **Trust rule**: `present` → `deleted` (terminal; id never reused).
- **Folder (ItemGroup)**: deleting it deletes its accounts (D16). Renaming or moving it is refused while accounts exist (D16, spike S6).
