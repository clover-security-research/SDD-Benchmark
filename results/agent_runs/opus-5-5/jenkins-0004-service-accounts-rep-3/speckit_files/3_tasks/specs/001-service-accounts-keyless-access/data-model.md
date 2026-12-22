# Data Model: Service Accounts & Keyless Pipeline Access

**Feature**: `001-service-accounts-keyless-access` | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

All classes are in `core/src/main/java/jenkins/security/serviceaccounts/` (OIDC parts in `.../serviceaccounts/oidc/`). Persisted classes are serialized with `Jenkins.XSTREAM2` via `XmlFile`. Field names below are the Java/XStream field names. "Folder" means the item type defined in research R2.

---

## 1. ServiceAccount

A non-human identity owned by one folder. It is held in memory by `ServiceAccountStore` and persisted at `$JENKINS_HOME/service-accounts/<uuid>/config.xml`.

| Field | Type | Notes |
|---|---|---|
| `uuid` | `String` (UUID v4) | Immutable. It is the directory name, and it is embedded in exchanged tokens so a re-created account with the same id never accepts old tokens. |
| `id` | `String` | `<owning folder full name at creation>/<name>`. It is **immutable for the account's lifetime**, even if the folder is renamed (Edge Cases), and it is unique among accounts and users. |
| `name` | `String` | Must be a valid item name (`Jenkins.checkGoodName`) with no `/`, whitespace or control characters. It is unique within the owning folder. |
| `enabled` | `boolean` | Defaults to `true`. |
| `createdBy` | `String` | User id of the creator, or `SYSTEM` for CasC. |
| `createdAt` | `long` | Epoch ms. |
| `scope` | `List<Grant>` | Ordered and non-empty. `scope[0]` is always the owning folder (FR-005). |
| `rules` | `List<TrustRule>` | Ordered; evaluated top to bottom. |
| `staticTokens` | `jenkins.security.apitoken.ApiTokenStore` | Holds only hashes and metadata; reuses the user API-token format (FR-016). |
| `exchangedTokensValidAfter` | `long` | Epoch ms. Tokens with `iat <= this` are rejected. It is set by *Revoke active tokens* and by *Disable* (R12). |
| `version` | `long` | Incremented on every save, for the optimistic concurrency check ("account changed, reload"). |
| `fromCasc` | `boolean` | `true` if last written by configuration-as-code (informational, shown in the UI). |

**Derived values (not persisted)**:
- `owningFolderFullName()` = `scope[0].folderFullName`.
- `reuseCache`: `ConcurrentHashMap<ReuseKey, IssuedToken>`.
- `effectiveScopeSnapshot` is memoized per `version`.

**Validation (on every save, whether through the UI, import, CasC or the API)**:
1. The name is valid and unique in the folder. The id must not equal any existing `User` id that lacks `ServiceAccountUserProperty`, and must not equal any other account's id (FR-004).
2. The owning folder must exist and be a folder. Accounts at the root are refused.
3. Every grant is valid (§2), and folders are unique within the scope.
4. Every rule is valid (§3), and rule names are unique within the account.
5. **Saver check (FR-010)**: Applies unless the current authentication is `ACL.SYSTEM2`. For every grant, `folder.getACL().hasPermission2(saver, p)` must hold for every `p`. If any don't, the save is refused and every missing `(permission, folder)` pair is listed.
6. **Management guard (FR-015)**: The current authentication must not be a `ServiceAccountAuthentication`.

**State transitions**:

```text
           create (owner/admin/CasC)
   (none) ───────────────────────────► ENABLED
                                         │  ▲
                          disable        │  │ enable
   (sets exchangedTokensValidAfter=now)  ▼  │ (static tokens valid again if unexpired;
                                       DISABLED  pre-disable exchanged tokens stay revoked)
   ENABLED/DISABLED ──delete / owning folder deleted──► (removed: dir deleted, User record deleted,
                                                          reuse cache cleared, index entries removed)
```

## 2. Grant

One folder plus a set of offered item permissions. Embedded in `ServiceAccount.scope`.

| Field | Type | Notes |
|---|---|---|
| `uuid` | `String` | Stable identifier, referenced by exchanged tokens and *Limit to*, so both survive renames. |
| `folderFullName` | `String` | Rewritten by `ServiceAccountItemListener.onLocationChanged` (FR-009). |
| `permissions` | `Set<String>` | `Permission.getId()` values, for example `hudson.model.Item.Build`. |

**Offered permissions (FR-006)** are defined in `OfferedPermissions` as an allowlist: `Item.READ`, `Item.DISCOVER`, `Item.BUILD`, `Item.CANCEL`, `Item.WORKSPACE`, `Item.CONFIGURE`, `Item.CREATE`, `Item.DELETE`, `Run.UPDATE`, `Run.DELETE`, `Run.REPLAY` (only if registered, `Permission.fromId` non-null), `Run.ARTIFACTS`, and `com.cloudbees.plugins.credentials.CredentialsProvider.View` (only if `Permission.fromId` resolves it). Any other id is rejected at save, whether it arrives through the UI, CasC, import or the API. An unresolvable id on load (credentials plugin removed) is kept, ignored for checks, and shown as "unavailable".

**Matching rule (FR-012)**: Grant `g` covers item `i` when `i.getFullName().equals(g.folderFullName)` or `i.getFullName().startsWith(g.folderFullName + "/")`. Permission `p` is granted when some `q` in `g.permissions` satisfies `q == p` or `q` implies `p`, following `p.impliedBy` transitively.

## 3. TrustRule

Embedded in `ServiceAccount.rules`.

| Field | Type | Notes |
|---|---|---|
| `uuid` | `String` | Stable; embedded in tokens. A token is rejected once no rule with this UUID exists. |
| `revision` | `int` | Incremented on any edit to the rule; part of the reuse key (FR-033). |
| `name` | `String` | Required, unique within the account, ≤ 100 chars. |
| `providerIds` | `List<String>` | UUIDs of `WorkloadIdentityProvider`. At least one is required, and each must be registered at save time (D5). |
| `repository` | `String` (glob) | Required. Patterns made only of wildcards and `/` are refused (R11). |
| `branch` | `String` (glob) | Optional. |
| `environment` | `String` (glob) | Optional. |
| `event` | `String` (glob) | Optional. Only the literal `pull_request` makes the rule eligible for PR events (FR-028). |
| `workflow` | `String` (glob) | Optional. |
| `limitTo` | `List<Grant>` or `null` | Optional subset scope (FR-029). Each element is a `Grant` with its own `uuid`, a folder that equals **or is below** a scope grant's folder, and a permission subset of that covering grant's permissions. Folder renames are tracked like scope grants. `null` means the full scope. |
| `lifetimeMinutes` | `int` | 15 … controller maximum; defaults to 60 (FR-030). A value above the current maximum is kept, but tokens are capped and the editor shows a warning. |

**Validation**:
- Every glob must be ≤ 256 chars, with no control characters, and must compile.
- `limitTo` must be a subset of `scope`. Each `limitTo` folder must equal, or be below, the folder of some scope grant whose permissions ⊇ the `limitTo` permissions. This is how US4 limits a PR rule to `team-payments/pr-checks` under a `team-payments` scope.
- The lifetime must be in range.
- Re-validated whenever the scope changes. A scope edit that would leave a `limitTo` non-subset is refused, and the offending rules are listed.

## 4. WorkloadIdentityProvider (controller-wide)

Held in `WorkloadIdentityConfiguration` (`GlobalConfiguration`, persisted to `$JENKINS_HOME/jenkins.security.serviceaccounts.oidc.WorkloadIdentityConfiguration.xml`).

| Field | Type | Notes |
|---|---|---|
| `uuid` | `String` | Stable; referenced by rules and tokens. |
| `displayName` | `String` | Required. |
| `issuer` | `String` | Must be `https://…`. Normalized (no trailing slash, lower-case scheme and host) and unique (FR-020). |
| `type` | `ProviderType` enum | `GITHUB_ACTIONS` or `GITLAB_CI`. Selects the claim mapping (FR-026) and the repository-format hint (FR-027). |
| *transient* `keys` | `JwkSet` | The last good key set, with fetch time. |
| *transient* `lastRefreshError` | `String` | `null` when healthy. |
| *transient* `lastOnDemandRefresh` | `AtomicLong` | Limits refreshes for unknown `kid` (FR-022). |

**Configuration fields**: `providers: List<WorkloadIdentityProvider>`; `maxTokenLifetimeMinutes: int` (15–1440, default 720) (FR-024).

**Presets**: GitHub Actions, `https://token.actions.githubusercontent.com`, type `GITHUB_ACTIONS`. GitLab.com, `https://gitlab.com`, type `GITLAB_CI`.

**Lifecycle**: Registered (keys pending) → Healthy (keys cached) ⇄ Stale (refresh failing; old keys still used; admin monitor active) → Removed. Once a provider is removed, its exchanges are refused and its live tokens are rejected on the next request.

## 5. Static token (metadata view)

Stored as `ApiTokenStore.HashedToken` inside `ServiceAccount.staticTokens`. The fields used are `uuid`, `name`, `creationDate`, `expirationDate` (required, 1–90 days after creation) and `value` (a SHA-256 hash).

Usage statistics (`StaticTokenStats`, persisted in `token-stats.xml`) are a map from token UUID to {`lastUseDate`, `useCount`}. They are updated in memory and flushed every 5 min and at shutdown (FR-019).

**Index**: `ServiceAccountStore.staticTokenIndex: ConcurrentHashMap<String sha256Hex, String accountUuid>`, used to resolve Bearer static tokens.

## 6. Exchanged token (self-contained, not persisted)

Wire format: `jsa_<b64url(payload)>.<b64url(HMAC-SHA256)>` (see [contracts/token-formats.md](contracts/token-formats.md)).

| Payload key | Meaning |
|---|---|
| `v` | Format version (1). |
| `aid` / `au` | Account id / account UUID. |
| `rid` / `rrev` | Rule UUID / rule revision at issue time. |
| `sc` | Effective scope at issue time: `[{ "g": grantUuid, "p": [permissionId…] }]`, where `g` is the UUID of a `limitTo` grant if the rule has *Limit to*, otherwise of a scope grant. |
| `pv` | Provider UUID. |
| `repo`, `br`, `ev`, `wf`, `run` | Normalized workload identity. |
| `iat`, `exp` | Epoch ms. `exp = iat + min(rule.lifetime, controller max)`. |
| `jti` | Random 128-bit id, used for the Active-tokens panel and logs. |

**IssuedToken** (in-memory only; the reuse cache and the Active tokens panel, FR-038): the token string, `jti`, rule name, provider display name, repository, branch, run, issued and expiry. **ReuseKey** = (rule UUID, rule revision, provider UUID, repository, branch, event, workflow, run). Entries are reused only when `exp - now ≥ 10 min` (FR-033).

**Per-request validation (FR-036)**, from memory only:
1. Prefix, length ≤ 8 KB, structure, and MAC (constant time).
2. `now < exp`.
3. Account found by `au`, `id == aid`, and enabled.
4. `iat > exchangedTokensValidAfter`.
5. The provider `pv` is still registered.
6. A rule with `rid` still exists.
7. Effective permissions: permission `p` on item `i` is granted iff **(a)** some `sc` entry, resolved by UUID to its *current* folder (scope grant or rule `limitTo` grant; unresolvable entries are ignored), covers `i` with `p`; **(b)** some current scope grant covers `i` with `p`; and **(c)** if the rule currently has `limitTo`, some `limitTo` grant covers `i` with `p`.

## 7. ServiceAccountAuthentication

A Spring Security `AbstractAuthenticationToken`, not persisted. It holds `accountUuid` and `accountId` (the `getName()` principal), `kind` (`STATIC` / `EXCHANGED`), `staticTokenUuid` and `staticTokenName`, or the decoded exchanged-token payload. Its authorities are an **empty list**. `isAuthenticated()` is `true`. Permission checks always re-read the current account state (§6 steps 3–7) through `ServiceAccountACL`.

## 8. ExchangeHistoryEntry

Stored per account, at most 200, in `exchange-history.xml`.

| Field | Type | Notes |
|---|---|---|
| `id` | `String` | Random; used for the re-test URL. |
| `firstSeen`, `lastSeen` | `long` | Epoch ms. |
| `count` | `int` | Coalescing counter for identical failures (FR-041). |
| `providerUuid`, `providerName` | `String` | |
| `result` | enum `ISSUED`, `REUSED`, `NO_MATCHING_RULE`, `ACCOUNT_DISABLED` | Only results recorded after the account has been identified. |
| `matchedRule` | `String` | Rule name, or `null`. |
| `ruleReasons` | `List<RuleReason>` | `{ruleName, condition, expected, actual, message}` for each non-matching rule. |
| `normalized` | `NormalizedClaims` | Repository, branch, environment, event, workflow, run. |
| `rawClaims` | `Map<String,String>` | Claim → JSON value, each capped at 2 KB. |
| `decodedHeader` | `Map<String,String>` | `alg`, `kid`, `typ`, … |

**Invariant (FR-040, D3)**: There is no field for the compact token, the signature, or any base64 segment.

**Coalescing key**: (providerUuid, repository, run, result, first reason). Only failures are coalesced.

## 9. NormalizedClaims

A value object holding `repository`, `branch` (possibly empty), `environment`, `event` (with `pull_request` normalized), `workflow` and `run`, plus `providerType`. It is produced by `ProviderType.normalize(...)` (research R11) and used by `RuleEvaluator`, the history, the rule tester and token minting.

## 10. ServiceAccountCause

Extends `hudson.model.Cause.UserIdCause` and is persisted in `build.xml`.

| Field | Notes |
|---|---|
| (inherited) `userId` | The account id. It stays readable after the account is deleted (US5-6). |
| `tokenKind` | `STATIC` / `EXCHANGED`. |
| `staticTokenName` | Static tokens only. |
| `provider`, `repository`, `branch`, `workflow`, `runId` | Exchanged tokens only (FR-039). |

## 11. ChangeRecord

Stored in `changes.xml`, bounded to 500 per account. Fields: `timestamp`, `actor` (user id or `SYSTEM`), `action` (enum `CREATED`, `UPDATED_SCOPE`, `RULE_ADDED`/`UPDATED`/`DELETED`/`REORDERED`, `TOKEN_CREATED`/`REVOKED`, `ACTIVE_TOKENS_REVOKED`, `DISABLED`, `ENABLED`, `EXTERNAL_GRANT_REMOVED`, `FOLDER_MOVED`, `IMPORTED`), and a `details` string. Every record is also logged at INFO (FR-050).

## 12. ServiceAccountUserProperty

A `UserProperty` marker on the `hudson.model.User` record with id = the account id. Its only field is `accountUuid`. The descriptor is not shown on the user configuration page. It is used by the People directory badge, by build-cause links and by the reserved-id checks (R4).

## Relationships

```text
WorkloadIdentityConfiguration 1 ─── * WorkloadIdentityProvider
ServiceAccountStore 1 ─── * ServiceAccount ─── 1 User (marker ServiceAccountUserProperty)
ServiceAccount 1 ─── 1..* Grant           (scope[0] = owning folder)
ServiceAccount 1 ─── * TrustRule ─── 1..* WorkloadIdentityProvider (by uuid)
TrustRule 1 ─── 0..* Grant (limitTo; folder within a scope grant subtree)
ServiceAccount 1 ─── * StaticToken (ApiTokenStore.HashedToken)
ServiceAccount 1 ─── 0..200 ExchangeHistoryEntry
ServiceAccount 1 ─── * IssuedToken (in memory only)
Run 1 ─── 0..1 ServiceAccountCause ──(account id string)──► ServiceAccount (may no longer exist)
```
