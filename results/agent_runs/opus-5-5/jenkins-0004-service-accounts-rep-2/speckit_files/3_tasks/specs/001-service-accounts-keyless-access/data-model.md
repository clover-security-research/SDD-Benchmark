# Data Model: Service Accounts & Keyless Pipeline Access

**Feature**: `001-service-accounts-keyless-access` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

All Java types are in package `jenkins.security.serviceaccounts` (sub-packages noted) of the `core` module.
Persisted types are serialized with XStream via `hudson.XmlFile`; field names below are the XML element names.
"Folder" means an `AbstractItem` that is a `DirectlyModifiableTopLevelItemGroup` ([research R2](./research.md#r2-what-a-folder-is-given-core-does-not-depend-on-the-folders-plugin)).

## Entity overview

```text
WorkloadIdentityConfiguration (GlobalConfiguration, 1 per controller)
 ├── providers: List<WorkloadIdentityProvider>
 ├── maxTokenLifetime, invalidatedBefore
 └── (HMAC key in ConfidentialStore)

Folder (owned by Folders plugin)
 └── service-accounts/<name>/
      ├── config.xml   → ServiceAccount
      │                   ├── scope: List<Grant>            (grant[0] = owning folder)
      │                   ├── rules: List<TrustRule>        (ordered)
      │                   ├── staticTokens: List<StaticToken>
      │                   └── changeLog: List<ChangeLogEntry>
      ├── usage.xml    → ServiceAccountUsage (last use per token / account)
      └── history.xml  → ExchangeHistory (relevant ≤200, other ≤50, unverified counters)

In memory only: ServiceAccountRegistry snapshot (AccountState), ProviderKeyCache, ExchangedToken (decoded),
ServiceAccountAuthentication, ServiceAccountMetrics
```

---

## ServiceAccount

Persisted in `<folder rootDir>/service-accounts/<name>/config.xml`.

| Field | Type | Rules |
|---|---|---|
| `name` | `String` | Required; `Jenkins.checkGoodName`; ≤ 64 chars; `[A-Za-z0-9._-]+`, must not start with `.`; unique in folder (case per `User.idStrategy()`). Immutable after creation. |
| `id` | derived | `<folder.getFullName()>/<name>`. Not stored; recomputed from location (so it follows rename/move). |
| `generation` | `String` | Random 128-bit, base64url (22 chars). Set at creation, never changes. Distinguishes delete-and-recreate. |
| `enabled` | `boolean` | Default `true`. |
| `enabledSince` | `long` (epoch ms) | Time of creation or of the last disabled→enabled transition. Exchanged tokens with `iat < enabledSince` are refused (FR-007). |
| `scope` | `List<Grant>` | 1–20 grants; `scope[0].folder` = owning folder (always present, permissions may be empty); folders unique. |
| `rules` | `List<TrustRule>` | 0–50, ordered, names unique within the account. |
| `staticTokens` | `List<StaticToken>` | 0–20. Never exported via CasC/REST. |
| `createdBy` / `createdAt` | `String` / `long` | User id of creator (or `SYSTEM` for CasC/import). |
| `version` | `long` | Incremented on every human/CasC edit; optimistic-concurrency token for forms. Not bumped by usage/history. |
| `changeLog` | `List<ChangeLogEntry>` | Last 100 entries: `time`, `userId`, `action` (enum), `summary` (plain text). |

**Derived/transient**: `owningFolder` (`AbstractItem`), `movedAt` (epoch ms of the last rename/move seen since
load; tokens with `iat < movedAt` refused — see Exchanged token).

**Validation (on every save path: UI, CasC, import)**:
- No global permission in any grant (FR-005); only the offered item permissions ([PermissionCatalog](#permissioncatalog)).
- Every grant folder exists and is a folder; the root cannot be granted (FR-004).
- Rules' `limitTo` is a subset of the scope (a rule whose `limitTo` exceeds the scope after a scope edit is saved but
  its effective scope is the intersection; the editor flags it).
- UI saves additionally run the [privilege check](#scopecheckresult) and the version check.

**State transitions**:

```text
           create                disable               enable (enabledSince := now)
 (none) ──────────▶ ENABLED ─────────────▶ DISABLED ─────────────▶ ENABLED
                       │                      │
                       └──────── delete ──────┴──▶ (deleted; directory removed, index entry dropped)
 folder rename/move: id changes, movedAt := now, every StaticToken.issuedForId ≠ id → refused until re-issued
 folder delete: account deleted with the folder directory
```

## Grant

Embedded in `ServiceAccount.scope` and in `TrustRule.limitTo`.

| Field | Type | Rules |
|---|---|---|
| `folder` | `String` | Folder full name. Updated by `ItemListener.onLocationChanged` in all accounts that reference it; grant removed by `onDeleted` (FR-009). |
| `permissions` | `SortedSet<String>` | Permission ids (`Permission.getId()`, e.g. `hudson.model.Item.Build`). Must be in `PermissionCatalog`. |

Coverage semantics (in `ScopedACL`): a grant on folder F covers F and every descendant item, except below an
intermediate folder for which a `ScopeInheritanceBlocker` returns `true`. A permission is allowed if it is in the
grant or implied by one in the grant (`Permission.impliedBy`).

## TrustRule

| Field | Type | Rules |
|---|---|---|
| `name` | `String` | Required, unique within account, ≤ 64 chars. |
| `providers` | `List<String>` | ≥ 1 provider id (`WorkloadIdentityProvider.id`). Unknown ids are kept but flagged; they never match (Story 6 #3). |
| `repository` | `String` | Required glob. Segments before the last `/` must contain no `*`. Compared case-insensitively. |
| `branch`, `environment`, `event`, `workflow` | `String` (nullable) | Optional globs; empty = ignored; case-sensitive. |
| `limitTo` | `List<Grant>` (nullable) | Optional subset of the account scope (FR-018). |
| `lifetimeMinutes` | `int` | 15 ≤ value ≤ controller max (in minutes); default 60. If the max is later lowered, effective lifetime = `min(value, max)` and the editor flags the rule. |
| `revision` | `String` | Random base64url, regenerated whenever any field of the rule changes (reordering alone does not change it; see below). |

Rule order is the list order. Reordering does not change any rule's revision (tokens were issued under rule
semantics that did not change); editing any field or renaming does. Deleting a rule removes it, so tokens bound to
its name fail; re-creating a rule with the same name gets a new revision.

**Matching** (in order; first match wins):
1. `providers` contains the token's provider id (and that provider is registered).
2. Every non-empty condition matches the corresponding normalized claim ([GlobPattern](#globpattern)).
3. PR guard: if normalized `event == "pull_request"`, `event` condition must be non-empty, match, and literally
   contain `pull_request` (FR-021).

Per-rule non-match reasons are recorded as `RuleEvaluation(ruleName, matched, reasons[])`, e.g.
`Branch: expected "main", got "feature/x"`, `Event: pull-request runs require an explicit pull_request condition`,
`Provider: rule does not list gitlab-com`.

## StaticToken

| Field | Type | Rules |
|---|---|---|
| `uuid` | `String` | Random UUID; identifies the token for revocation. |
| `name` | `String` | Required, unique within account, ≤ 64 chars. |
| `value` | `ApiTokenStore.HashValue`-compatible (`version` = `11`, `hash` = SHA-256 hex) | Hash of the full token string. Plain value is shown once in the creation response only. |
| `creationDate` | `Date` | |
| `expirationDate` | `Date` | Required; `creationDate < expiration ≤ creationDate + 90 days`. |
| `issuedForId` | `String` | Account id at creation; must equal current id at use (folder-move invalidation). |
| `createdBy` | `String` | User id. |

Last use lives in `ServiceAccountUsage` (not here). Format of the plain value: see
[contracts/token-formats.md](./contracts/token-formats.md).

Lifecycle: `ACTIVE → EXPIRED` (time) | `ACTIVE/EXPIRED → (revoked: removed)` | `ACTIVE → INVALIDATED_BY_MOVE`
(derived when `issuedForId ≠ id`; shown in UI; only removal possible).

## ServiceAccountUsage

`usage.xml`; flushed at most once per minute by `ServiceAccountUsageFlusher` (`AsyncPeriodicWork`), only for dirty
accounts. Fields: `lastUsed: Map<tokenUuid, epoch ms>`, `accountLastUsed: long`, `lastExchange: long`. In-memory
`ConcurrentHashMap` is authoritative between flushes (FR-012).

## ExchangedToken *(not persisted)*

Self-contained, HMAC-signed ([contracts/token-formats.md](./contracts/token-formats.md)). Decoded payload:

| Claim | Meaning |
|---|---|
| `v` | Format version, `1`. |
| `jti` | Random 96-bit id (attribution, logging; never stored server-side). |
| `acc` | Account id at issue. |
| `gen` | Account generation. |
| `rule`, `rrev` | Rule name and revision. |
| `scope` | Effective scope at issue: list of `{f: folder, p: [permission ids]}`. |
| `prov` | Provider id. |
| `repo`, `br`, `env`, `evt`, `wf`, `run` | Normalized claims + run id for attribution. |
| `iat`, `exp` | Seconds since epoch. `exp = iat + min(rule.lifetime, maxTokenLifetime)`. |

**Acceptance check** (all in memory; FR-030/FR-031): prefix + HMAC valid (constant-time compare) → account
`acc` exists with `gen` → enabled and `iat ≥ enabledSince/1000` → `iat ≥ movedAt/1000` → rule `rule` exists with
`rrev` → `iat ≥ invalidatedBefore` → `now < exp` → `now − iat ≤ maxTokenLifetime`.
**Effective scope** = `scope ∩ account.scope ∩ rule.limitTo` (or `∩ account.scope` if rule has no `limitTo`).

## WorkloadIdentityProvider

`Describable`, stored in `WorkloadIdentityConfiguration.providers`.

| Field | Type | Rules |
|---|---|---|
| `id` | `String` | Stable slug, unique; derived from display name on creation (e.g. `github-actions`, `gitlab-com`). Referenced by rules. |
| `displayName` | `String` | Required. |
| `issuer` | `String` | Required, `https://` absolute URL without query/fragment; unique across providers. |
| `type` | `ProviderType` | `GITHUB_ACTIONS` or `GITLAB_CI` (selects claim mapping and repository-name hint, FR-017). |

Presets: GitHub Actions (`https://token.actions.githubusercontent.com`, `GITHUB_ACTIONS`), GitLab.com
(`https://gitlab.com`, `GITLAB_CI`). None registered by default.

**ProviderKeyCache** (in memory, per provider): `keys: Map<kid, PublicKey+alg>`, `lastSuccess`, `lastAttempt`,
`lastError`, `inFlight: CompletableFuture`. States: `NEVER_FETCHED → OK ⇄ STALE(last good keys in use, error shown)`;
`NEVER_FETCHED`/`FAILED_NO_KEYS` → exchanges refused (`401 provider keys unavailable`).

## WorkloadIdentityConfiguration

`GlobalConfiguration`, category Security, `@Symbol("workloadIdentity")`.

| Field | Type | Rules |
|---|---|---|
| `providers` | `List<WorkloadIdentityProvider>` | See above. |
| `maxTokenLifetimeMinutes` | `int` | 15–1440, default 720 (12 h) (FR-015). |
| `invalidatedBefore` | `long` (epoch s) | Set to `now` by "Invalidate all exchanged tokens"; default 0. |

## ServiceAccountsConfiguration *(CasC facade, not shown in UI)*

`GlobalConfiguration`, `@Symbol("serviceAccounts")`; property `accounts: List<ServiceAccountSpec>`
(`folder`, `name`, `enabled`, `scope`, `rules`). Getter exports all accounts without static tokens; setter
reconciles (create/update; accounts absent from the list are left untouched — CasC does not delete). See
[contracts/casc-schema.md](./contracts/casc-schema.md).

## ExchangeHistory

`history.xml` per account; written asynchronously (debounced, ≤ every 5 s).

| Field | Type | Rules |
|---|---|---|
| `relevant` | ring of `ExchangeHistoryEntry`, ≤ 200 | Verified tokens whose normalized repository matches (case-insensitive, glob) a `repository` of any rule of the account. |
| `other` | ring of `ExchangeHistoryEntry`, ≤ 50 | Verified tokens from other repositories. |
| `unverifiedCounts` | `Map<FailureCategory, long>` | Attempts failing before/at signature verification (unregistered issuer, malformed, bad signature, unknown kid). |

**ExchangeHistoryEntry**: `id` (random), `time`, `providerId`, `result` (`ISSUED`, `NO_MATCHING_RULE`,
`ACCOUNT_DISABLED`, `EXPIRED`, `NOT_YET_VALID`, `AUDIENCE_MISMATCH`, `ROOT_URL_MISSING`), `matchedRule`,
`ruleEvaluations: List<RuleEvaluation>`, `normalizedClaims`, `rawHeaderJson`, `rawPayloadJson` (e-mail claims masked
at storage), `issuedExpiry` (if issued). Never: the signature, the compact JWT, or the issued Jenkins token
(FR-035). Expired/not-yet-valid/audience failures are recorded (signature already verified).

## NormalizedClaims

`repository`, `branch` (nullable), `environment` (nullable), `event`, `workflow` (nullable), `runId`, `providerId`,
plus `subject` and `actor` for display. Mapping per provider type in [research R10](./research.md#r10-claim-normalization-and-rule-matching-fr-016fr-021).

## GlobPattern

Immutable compiled pattern: `*` → `[^/]*`, `**` → `.*`, other characters literal (`Pattern.quote`); optional
case-insensitive flag (Repository). Max length 256.

## PermissionCatalog

Static list (resolved at runtime by id, so optional plugins are handled) of offered permissions (FR-005):
`Item.READ`, `Item.DISCOVER`, `Item.BUILD`, `Item.CANCEL`, `Item.WORKSPACE`, `Item.CONFIGURE`, `Item.CREATE`,
`Item.DELETE`, `Run.UPDATE`, `Run.DELETE`, `Run.ARTIFACTS`, `Run/Replay` (`hudson.model.Run.Replay`, present only
with Pipeline), `Credentials/View` (`com.cloudbees.plugins.credentials.CredentialsProvider.View`, present only with
Credentials). Item/Configure, Item/Create and Item/Workspace are flagged "allows running code / reading files".

## ScopeCheckResult

Result of the privilege check: `Map<folderFullName, SortedSet<permissionId>> missing`; empty = OK. Rendered as
"In `platform/shared-deploy` you lack: Item/Configure, Item/Build".

## ServiceAccountAuthentication *(in memory, per request)*

`AbstractAuthenticationToken`; `getName()`/principal = account id; `getAuthorities()` = empty; `getCredentials()` =
`null` (token never retained); `tokenType` (`STATIC`/`EXCHANGED`); `effectiveScope: List<Grant>`;
`attribution` (`ExchangeAttribution`: provider, repository, branch, workflow, run, rule, jti) for exchanged tokens;
`staticTokenName` for static tokens. Not serializable to the HTTP session (no session is created).

## ServiceAccountCause

`hudson.model.Cause`, persisted in `build.xml`: `accountId`, `generation`, `tokenType`, `staticTokenName`,
`attribution` (above, without `jti`), `scopeSnapshot: List<Grant>`. `getShortDescription()` e.g.
"Started by service account team-payments/deployer via GitHub Actions brightline/payments-api@main
(workflow .github/workflows/deploy.yml, run 123/1)".

## ServiceAccountRegistry snapshot (in memory)

`AccountState` (immutable): `id`, `generation`, `enabled`, `enabledSince`, `movedAt`, `scope`, `rules:
Map<name, RuleState(revision, limitTo, lifetime)>`, `staticTokens: Map<uuid, (hash, expiry, issuedForId)>`.
Indexes: `byId` (keys normalized with `User.idStrategy().keyFor`), `byGeneration`. Rebuilt atomically on any change.

## ServiceAccountMetrics (in memory)

`LongAdder` counters: `exchanges[providerId][result]`, `authentications[STATIC|EXCHANGED]`,
`failedAuthentications[STATIC|EXCHANGED]`; gauge `activeAccounts` (enabled accounts with use in the last 30 days).
