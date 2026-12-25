# Data Model

See [spec.md](spec.md) Key Entities. Fields below are the persisted/in-memory shape.

## ServiceAccount (per folder, `service-accounts.xml`)
- `name` (string, unique in folder, `[A-Za-z0-9._-]+`), `id` = `<folderFullName>/<name>` (derived, never stored so rename/move follows).
- `enabled` (bool, default true), `createdBy`, `createdAt`.
- `grants`: ordered list of **Grant**; first is always the owning folder (cannot be removed).
- `rules`: ordered list of **TrustRule**.
- `staticTokens`: list of **StaticToken**.
- `changes`: bounded list of **ChangeRecord**.
- Validation: name unique per folder; ≥1 grant; permissions ⊆ allow-list (FR-004); saver holds every permission in every folder (FR-006).

## Grant
- `folderFullName` (stored as folder identity so it follows rename/move; removed if folder deleted), `permissions` (set of permission ids).

## WorkloadIdentityProvider (global)
- `id`, `displayName`, `issuerUrl` (HTTPS, unique), `type` ∈ {GITHUB_ACTIONS, GITLAB_CI}.
- Runtime only: cached JWKS (`kid` → key), `lastFetched`, `lastError`.

## TrustRule
- `id` (stable UUID), `name`, `providerIds` (≥1), conditions: `repository` (required), `branch`, `environment`, `events`, `workflow` (each exact or glob; empty ignored).
- `limitTo` (optional subset of grants), `lifetimeMinutes` (15 … controller max; default 60).
- Validation: repository non-empty; ≥1 provider; limitTo ⊆ account scope and ⊆ saver's permissions.
- Order is the list order (first match wins).

## NormalizedClaims (derived, not stored except in history)
`repository`, `branch`, `environment`, `event`, `workflow`, plus run id, provider id.

## StaticToken
`uuid`, `name`, `hash` (SHA-256), `createdAt`, `expiresAt` (≤ 90 days), `revoked`, `lastUsedAt`/`lastUsedFrom`/`useCount` (in-memory, flushed lazily).

## ExchangedTokenRecord (registry index)
`tokenId`, `accountId`, `ruleId`, `providerId`, `repository`, `branch`, `runId`, `issuedAt`, `expiresAt`, `revoked`. The token string itself is never stored.

## ExchangeHistoryEntry (per account, max 200, verified only)
`time`, `providerId`, `result` (ISSUED/REUSED/NO_MATCH/DISABLED…), `matchedRuleId`, `perRuleReasons`, `normalizedClaims`, `rawClaims`, `rawIdToken` (visible to owners/admins until `exp`).

## ChangeRecord
`time`, `actor`, `action`, `details`.

## ServiceAccountCause (on builds)
`accountId`; for exchanged tokens also `provider`, `repository`, `branch`, `workflow`, `runId`.

## ServiceAccountConfiguration (global)
`providers`, `maxTokenLifetimeMinutes` (default 720, range 15–1440).

## State transitions
- Account: enabled ⇄ disabled → deleted (tokens purged).
- Static token: active → expired | revoked.
- Exchanged token: issued → (reused while ≥10 min left) → expired | revoked | invalidated by disable / rule delete / scope change (checked live).
