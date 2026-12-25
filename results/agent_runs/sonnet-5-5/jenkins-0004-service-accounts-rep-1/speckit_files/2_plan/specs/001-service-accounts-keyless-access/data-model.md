# Data Model

Persisted as XML (see plan Storage). `★` = in-memory only.

## ServiceAccount
| Field | Type | Rules |
|---|---|---|
| ownerFolder | String (full name) | non-root `ItemGroup`; changes on rename/move |
| name | String | `[A-Za-z0-9._-]+`, unique per folder (FR-001) |
| id | derived `ownerFolder/name` | must not equal existing real `User` id (FR-002) |
| scope | List<Grant> | first grant = own folder, non-empty permission set; order preserved |
| rules | List<TrustRule> | ordered; names unique |
| disabled | boolean | disabled ⇒ all tokens rejected (FR-005) |
| generation ★/persisted int | bumped on folder rename/move, forces exchanged-token invalidation |
| createdBy / createdAt | String / Instant | |
State: `Enabled ⇄ Disabled → Deleted` (deleted terminal; all tokens rejected).

## Grant
`folder: String` (full name), `permissions: Set<Permission>` ⊆ OfferedPermissions (FR-004). Implication: grant of Item/Read implied by Item/Configure only via `Permission.impliedBy` as Jenkins defines. Inert flag (computed) if folder missing/invisible.
Validation at save (FR-006): for every grant, saver holds every permission in that folder (Administer exempt); error lists missing per folder.

## TrustRule
`name` (unique per account), `revision` (UUID, regenerated on any edit/rename), `repository` (mandatory, literal owner/group part, case-insensitive, rejects lone wildcard), `branch`, `environment`, `event`, `workflow` (exact/glob; `*` per segment, `**` across), `providers: Set<providerId>` (empty = all), `limitTo: List<Grant>?` (⊆ account scope), `lifetime: Duration` (15 min ≤ x ≤ controller max, default 1 h).
Evaluation order = list order; first full match wins; empty conditions ignored; missing claim ⇒ condition fails.

## StaticToken
`uuid`, `name`, `expiry` (≤ 90 days from creation), `hash` (SHA-256 of value, as `ApiTokenStore`), `createdAt`, `revoked`. Stats (`lastUsed`, `useCount`) kept in memory, flushed debounced to `tokens-stats.xml` (not the account config, FR-030).

## WorkloadIdentityProvider
`id`, `displayName`, `issuer` (https URL), `type` (GITHUB_ACTIONS | GITLAB_CI), `revision`, `jwks` ★ (cached keys, refreshed hourly / once on unknown kid). Global: `maxTokenLifetime` (15 min–24 h; default 12 h).

## ExchangedToken (stateless)
Claims: `v`, `acct`, `acctGen`, `rule`, `ruleRev`, `provider`, `providerRev`, `scope` (effective = rule.limitTo ?? account scope), `repo`, `branch`, `run`, `iat`, `exp` (≤ 24 h, capped to current max at issue). Valid iff HMAC ok ∧ not expired ∧ account exists, enabled, generation matches ∧ rule revision exists unchanged ∧ provider revision matches. Effective permissions = token.scope ∩ account.currentScope.

## ExchangedTokenRecord ★
key `(account, rule, provider, repository, branch, runId)` → `(token, exp)`; reusable if ≥ 10 min remain.

## ExchangeHistoryEntry (capped 200 / account, newest first)
`time`, `provider`, `result` (SUCCESS | DENIED_NO_RULE | DENIED_EXPIRED | …), `matchedRule?`, `ruleReasons: Map<rule, reason>`, `normalizedClaims`, `rawClaims`, `identityToken` (visible to non-owners only after its `exp`). Only signature-verified attempts recorded.

## AuditEntry
`time`, `actor`, `action` (account/rule/token/scope change), `detail`. Same store, not counted in the 200.
