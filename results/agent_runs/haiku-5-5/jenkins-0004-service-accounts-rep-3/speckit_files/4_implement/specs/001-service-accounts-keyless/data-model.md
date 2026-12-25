# Data Model: Service Accounts & Keyless Pipeline Access

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Entities follow the spec's Key Entities section. Each entry adds validation rules and, where relevant, its persisted shape (`$JENKINS_HOME/service-accounts.xml`, see R-10) and its lifecycle. Field names are the Java names used in `jenkins.security.serviceaccount`.

## ServiceAccount

| Field | Type | Rules |
|---|---|---|
| `id` | String, derived | `<folderFullName>/<name>`. Folder full name is the item-group path, e.g. `team-payments` or `team-payments/sub`. The root (controller) is not a valid folder for a service account, which keeps `id` always containing a folder (spec edge case: no collision with human users). |
| `name` | String | Required. 1–50 chars. `[A-Za-z0-9._-]`, unique within its folder (FR-001). Not `.` or `..`. |
| `folder` | String | Full name of the owning item group. Must exist when saved. |
| `disabled` | boolean | Default `false` (FR-007). |
| `scope` | `List<ScopeGrant>` | Ordered. **First element is always the owning folder** (FR-003). Each folder appears at most once. Empty is not allowed. |
| `rules` | `List<TrustRule>` | Ordered. First matching rule wins (FR-025). May be empty (then no exchange can succeed, and the static token still works). |
| `staticTokens` | `List<StaticToken>` | See StaticToken. |
| `createdBy` | String | Human user id of the creator. |
| `createdAt` | Instant | Set on create. |

**Invariants**
- `scope[0].folder == folder`.
- Every grant's permissions are in the allowed set (`ServiceAccountPermissions`, FR-005). `Overall/Read` is implicit and added on the root only (A13); it is not stored as a grant.
- Each *Limit to* of each rule is a subset of `scope` (folder and permission), checked on save (FR-020, FR-006).

**Lifecycle**: created → (enabled ⇄ disabled) → deleted. Deletion cascades to static tokens, exchanged-token records, and reuse entries (FR-008). Import creates a new account and leaves the source user unchanged (A4).

## ScopeGrant

| Field | Type | Rules |
|---|---|---|
| `folder` | String | Full name of an item group. A grant on a missing folder grants nothing and shows a warning (edge case). |
| `permissions` | `Set<String>` (permission ids) | Non-empty. Each id must be in the allowed set (FR-005). |

**Effective check (per request)**: a request for permission `P` on item `I` is granted if some grant `g` in the *effective* scope has `P` in `g.permissions` and `I`'s full name equals `g.folder` or starts with `g.folder + "/"`.

## TrustRule

| Field | Type | Rules |
|---|---|---|
| `id` | String (UUID) | Stable across reorder and rename. Used to bind exchanged tokens (see ExchangedToken). |
| `name` | String | Required, unique within account. |
| `repository` | String | Required (FR-016). Exact or `*` pattern (FR-017). Matched case-insensitively (A10). Shown with each provider's written form (FR-019). |
| `branch` | String | Optional. Exact or glob. Case-sensitive (A10). For GitHub PRs, `base_ref` (A9). |
| `environment` | String | Optional. Exact or glob. |
| `event` | String | Optional. Exact or glob. For matching PRs, must be `pull_request` or empty (FR-018, A9). |
| `workflow` | String | Optional. Exact or glob. Case-sensitive. |
| `limitTo` | `List<ScopeGrant>` | Optional subset of the account's scope (FR-020). Evaluated against the account's **current** scope on each use (edge case). |
| `lifetimeSeconds` | int | 900 to the controller maximum (FR-021). Default 3600. Clamped at issuance to the controller maximum (A11). |

**Matching rules**
- An empty condition is ignored (FR-016). A condition on a claim the token lacks does not match (edge case).
- Glob: `*` only, matches any run of characters; `release/*` matches `release/1.2`, not `main`.
- Conditions are ANDed. The first rule in order whose conditions all match is used.

**Saving validation**: repository required; each condition non-empty pattern if set; `limitTo` permission check against the saver (FR-006, A8); `lifetimeSeconds` range.

## StaticToken

| Field | Type | Rules |
|---|---|---|
| `name` | String | Required, unique within account. |
| `hash` | String | SHA-256 of the token value. The value is never stored (FR-009). |
| `expiresAt` | Instant | 1 to 90 days from creation (FR-009). Default 30 days (A12). |
| `createdAt`, `createdBy` | Instant, String | |
| `lastUsedAt` | Instant, nullable | Updated on successful authentication, at most once per minute to limit writes (FR-010). |

**Validation**: `expiresAt` within 1–90 days. The raw value is shown once at creation and not retained.

**Lifecycle**: active → revoked (removed from list) or expired (refused on use). Account disabled → all refused, re-enabled → accepted again if not expired (US5-5).

## WorkloadIdentityProvider

| Field | Type | Rules |
|---|---|---|
| `id` | String | Stable id (UUID), used by rules' provider binding and tokens. |
| `displayName` | String | Required. |
| `issuer` | String | `https` URL. Required. Presets: `https://token.actions.githubusercontent.com` (GitHub Actions), `https://gitlab.com` (GitLab CI). Self-hosted GitLab and GitHub Enterprise Server allowed (FR-013). |
| `type` | enum | `GITHUB_ACTIONS` or `GITLAB_CI`. Determines claim normalization (FR-026). |
| `keys` | `KeySet`, in-memory only | `jwks_uri`, JWK list by `kid`, `fetchedAt`, `lastError`. Not persisted (A15: last-good keys are kept in memory; after restart the provider refetches on start). |

**Lifecycle**: registered → keys fetched (async) → refreshed hourly → removed. Removal stops exchanges from the issuer and refuses existing tokens issued through it on next use (A14).

**Validation**: issuer must be https and must match the discovery document's `issuer`. `jwks_uri` host must equal the issuer host (R-5).

## IdTokenClaims (normalized, not persisted except via history)

Derived from a verified ID token (FR-026).

| Field | GitHub Actions source | GitLab CI source |
|---|---|---|
| `repository` | `repository` | `project_path` |
| `branch` | `base_ref` if set, else `ref` minus `refs/heads/` | `ref` when `ref_type` is `branch` |
| `environment` | `environment` | `environment` |
| `event` | `event_name` | `pipeline_source`; `merge_request_event` → `pull_request` |
| `workflow` | `workflow_ref` (file path) | `ci_config_ref_uri` (file path) |
| `runId` | `run_id` | `pipeline_id` (documented as run id) |
| `subject`, `issuer`, `audience`, `iat`, `exp`, `nbf` | verified claims | verified claims |

Raw claims are kept in the history entry only (owners see the raw ID token; FR-038).

## ExchangedToken (persisted record; the token value itself is never stored)

| Field | Type | Rules |
|---|---|---|
| `hash` | String | SHA-256 of the opaque token value. Lookup key. |
| `accountId` | String | |
| `ruleId` | String | Used on every request to read the rule's *Limit to* and to check it still exists. |
| `providerId` | String | Checked on every request (FR-034). |
| `reuseKey` | String | Derived from the R-8 key. Used to rebuild the reuse index after restart. |
| `repository`, `branch`, `workflow`, `runId` | String | Recorded on builds (FR-035). |
| `issuedAt`, `expiresAt` | Instant | `expiresAt` = min(now + rule lifetime clamped to controller maximum, ID token `exp`). |

**Lifecycle**: minted (persisted) → live → expired (pruned) or invalidated (rule deleted, provider removed, account disabled/deleted: refused on use, record pruned). Mint happens only when no live token with ≥10 min left exists for the reuse key (FR-028). A live token with less than 10 min left is replaced and the new one becomes the reuse target (US6-3).

**Reuse index**: `Map<reuseKey, ExchangedToken>` in memory, rebuilt from records on load. Access under `compute`, per R-8.

## ExchangeHistoryEntry (in memory, bounded to 200 per account, R-7)

| Field | Rules |
|---|---|
| `time` | Instant. |
| `providerId`, `providerType` | Nullable if issuer unknown. |
| `result` | `SUCCESS` or `FAILURE`. |
| `reason` | On failure: one of `UNKNOWN_ISSUER`, `BAD_SIGNATURE`, `EXPIRED`, `NOT_YET_VALID`, `WRONG_AUDIENCE`, `DISABLED_ACCOUNT`, `UNKNOWN_ACCOUNT`, `NO_MATCHING_RULE`, `KEYS_UNAVAILABLE`, `MALFORMED` (FR-030). |
| `matchedRule` | On success: rule name. |
| `ruleFailures` | On `NO_MATCHING_RULE`: per rule, the first condition that did not match (FR-036). |
| `normalizedClaims` | Visible to folder members (FR-037). |
| `rawIdToken` | Visible to folder owners only (FR-038, A7). Shown and copyable only on owner pages. |

Oldest entry dropped beyond 200.

## AuditEntry (persisted, bounded to 500 per account, R-11)

| Field | Rules |
|---|---|
| `time`, `who`, `action`, `target` | Owner changes to accounts, rules, and tokens (FR-042). |
| `detail` | Summary of change (not secret values). |

## Authorization state per request (derived, not stored)

`ServiceAccountAuthentication` holds the account id, the token kind (static or exchanged), the rule id (exchanged only), and the **effective scope**. The effective scope is computed on each request as:

- static token: account's current scope;
- exchanged token: intersection of account's current scope and the rule's current *Limit to* (or the full account scope if the rule has no *Limit to*).

Any request whose effective scope is empty is refused with 403 (SC-002 is preserved: nothing outside scope).

## State transitions summary

| Object | From → To | Trigger | Effect on next use |
|---|---|---|---|
| Account | enabled → disabled | owner disables | static and exchanged tokens refused; exchanges refused (FR-007) |
| Account | disabled → enabled | owner re-enables | tokens accepted again if not expired (US5-5) |
| Account | any → deleted | owner deletes | all tokens and reuse entries removed; tokens refused (FR-008) |
| Scope grant | removed or permission removed | owner edits | tokens refused for that scope on next use (FR-033) |
| TrustRule | deleted | owner deletes | exchanged tokens from that rule refused (FR-034); no new exchanges for it |
| TrustRule | *Limit to* narrowed | owner edits | effective scope narrows on next use |
| Provider | removed | admin removes | exchanges from its issuer refused; its tokens refused (A14) |
| Folder | renamed or deleted | external | grant on missing folder grants nothing; account refused under old id (edge case) |
