# Data Model: Service Accounts & Keyless Pipeline Access

**Feature**: `001-service-accounts-keyless-access` | **Date**: 2026-12-24

All types live in `jenkins.security.serviceaccounts` (module `core`). Persistent types are
serialized with XStream through `XmlFile`, like other core records. Types that are not API for
plugins are `@Restricted(NoExternalUse.class)`. Decisions referenced as R*n* are in
[research.md](research.md).

## On-disk layout

```text
<folder rootDir>/service-accounts/
├── home.xml                    # FolderHome: folder id
└── <account name>/
    ├── account.xml             # ServiceAccount (scope, rules, static token hashes, state)
    ├── usage.xml               # last use / counters, flushed periodically
    ├── exchange-history.xml    # verified ring (200) + unverified ring (50)
    └── changes.xml             # change history (500)

<item rootDir>/service-accounts-ref.xml   # id file for items referenced by an exclusion

$JENKINS_HOME/jenkins.security.serviceaccounts.ServiceAccountsConfiguration.xml   # providers, limits, switch
$JENKINS_HOME/service-accounts/keys/<provider id>.json                            # cached key set + fetch time
$JENKINS_HOME/service-accounts/provider-changes.xml                               # provider change history
$JENKINS_HOME/secrets/…                                                           # HMAC key for exchanged tokens
```

## Entities

### ServiceAccount

| Field | Type | Rules |
|---|---|---|
| `uid` | UUID | generated at creation, never reused; the identity tokens refer to (FR-042) |
| `name` | String | `[A-Za-z0-9][A-Za-z0-9._-]{0,62}`; unique in the folder (case-insensitive); no `/` (FR-001) |
| owning folder | derived | the folder whose directory contains the record; never the controller root |
| `id` | derived | `<folder full name>/<name>`; changes when the folder is renamed or moved |
| `enabled` | boolean | default `true` |
| `exchangeGeneration` | long | +1 on disable and on "revoke all exchanged tokens"; never decreases |
| `scope` | List&lt;Grant&gt; | ordered; element 0 always targets the owning folder (FR-004) |
| `rules` | List&lt;TrustRule&gt; | ordered; first match wins |
| `staticTokens` | List&lt;StaticToken&gt; | |
| `createdBy`, `createdAt` | String, Instant | user id of the creator (display only) |

Validation at creation: name pattern and uniqueness; `id` must not equal an existing user id
(R2); the creator must pass the "no more than you have" check (R5).

**States**: `enabled ⇄ disabled → deleted`.

| Transition | Who | Effect |
|---|---|---|
| create | folder owner / administrator | new `uid` |
| disable | folder owner / administrator (always allowed) | `enabled=false`, `exchangeGeneration++`; every token refused at once |
| enable | folder owner holding the full scope | `enabled=true`; static tokens work again, earlier exchanged tokens stay invalid |
| delete | folder owner / administrator (always allowed) | record and directory removed, `uid` dropped from the registry |
| folder renamed/moved | system | derived `id` changes; nothing else |
| folder deleted | system | as delete, for every account of the folder |

### Grant

| Field | Type | Rules |
|---|---|---|
| `folderId` | UUID | id from the target folder's `home.xml` |
| `folderName` | String | last known full name, display only, refreshed on location change |
| `permissions` | Set&lt;permission id&gt; | subset of the catalogue (R15); anything else rejected at construction |
| `exclusions` | Set&lt;(item ref id, permission id)&gt; | descendants the approver could not access (R5) |
| `approvedBy`, `approvedAt` | String, Instant | who last approved this grant |

A grant whose `folderId` resolves to no loaded folder is **lapsed**: it grants nothing and is shown
as such. Owners of the target folder may remove a grant that points at their folder (FR-009).

### Permission catalogue

Fixed list, each with a stable bit index used in exchanged tokens:
Item/Read, Item/Discover, Item/Build, Item/Cancel, Item/Workspace, Item/Configure, Item/Create,
Item/Delete, Run/Update, Run/Delete, Run/Artifacts, Run/Replay\*, Credentials/View\*
(\* offered only when registered by a plugin). Bit indexes are append-only.

### StaticToken

| Field | Type | Rules |
|---|---|---|
| `uuid` | UUID | |
| `name` | String | 1–100 chars, unique per account |
| `hash` | String | SHA-256 hex of the token value; the value itself is never stored (FR-013) |
| `createdAt`, `expiresAt` | Instant | `expiresAt` mandatory, ≤ 90 days after creation, default 30 |
| `createdBy` | String | |

Usage (`lastUsed`, `useCount`) is kept in `usage.xml`, not in `account.xml`.
States: `active → expired` (time) or `→ revoked` (removed from the list).

### WorkloadIdentityProvider

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | generated; a re-added issuer gets a new id |
| `displayName` | String | non-empty, unique |
| `issuer` | String | `https://…`, unique (exact string), no query or fragment |
| `type` | enum | `GITHUB_ACTIONS`, `GITLAB_CI` — selects the claim normalizer |
| key set (not in config) | JWKS + `fetchedAt` | cached in memory and in `keys/<id>.json`; unusable when older than 24 h |

### ServiceAccountsConfiguration (controller-wide)

| Field | Type | Rules |
|---|---|---|
| `enabled` | boolean | default `true`; off refuses every token and exchange |
| `maxTokenLifetimeMinutes` | int | 15 … 1440, default 720 |
| `providers` | List&lt;WorkloadIdentityProvider&gt; | empty by default |
| `declaredAccounts` | List | configuration-as-code input only (folder, name, scope, rules); never tokens |

### TrustRule

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | |
| `name` | String | unique within the account |
| `providerIds` | Set&lt;UUID&gt; | at least one registered provider (FR-019, FR-020) |
| `repository` | pattern | required; first segment literal; case-insensitive |
| `branch`, `environment`, `event`, `workflow` | pattern, optional | case-sensitive; empty = ignored |
| `repositoryPin` | String, optional | platform's permanent repository id; must equal the claim when set |
| `limitTo` | List&lt;Grant-like (folderId, permissions)&gt;, optional | must be a subset of the account scope when saved |
| `lifetimeMinutes` | int | 15 … controller maximum, default 60 |
| `revision` | derived | digest of providerIds, conditions, pin, limitTo — carried by tokens (R6) |

Matching (per rule, in list order): provider listed → pull-request gate (run is PR ⇒ `event` must be
the literal `pull_request`; rule with literal `pull_request` ⇒ run must be PR) → pin →
each set condition against its normalized claim (absent claim ⇒ no match).

### NormalizedClaims (value object, not persisted on its own)

`repository`, `repositoryId`, `branch`, `environment`, `event`, `workflow`, `pullRequest` (boolean),
`ref`, `runId`, `runAttempt`. For pull-request runs `branch` is the target branch and may be absent.
Derivation per provider type: research R10.

### ExchangedToken (payload; never stored as a value)

| Field | Meaning |
|---|---|
| `jti` | token id |
| `acc`, `gen` | account uid, account exchange generation at issue |
| `rule`, `rev` | rule id and revision |
| `prov` | provider id |
| `iat`, `exp` | issue and expiry (epoch seconds) |
| `scope` | list of (folder id, permission bit mask) = effective scope at issue |
| `repo`, `repoId`, `ref`, `branch`, `event`, `wf`, `run`, `attempt` | provenance from the verified identity token |

`ActiveTokenRecord` (metadata of the above without signature) is kept in memory for reuse and for
the "active exchanged tokens" panel; persisted lazily.

Validity (every permission check, in memory): MAC ok ∧ now &lt; `exp` ∧ feature on ∧ account `acc`
exists ∧ enabled ∧ `gen` current ∧ rule `rule` exists with `rev` ∧ provider `prov` registered ∧
`iat` + controller maximum &gt; now.

### ExchangeHistoryEntry

| Field | Notes |
|---|---|
| `id`, `time` | |
| `providerId`, `providerName` | |
| `outcome` | `ISSUED`, `REUSED`, `NO_MATCHING_RULE`, `ACCOUNT_DISABLED` |
| `matchedRule` | name, when issued |
| `ruleResults` | per rule: name + the first failed condition and the compared values |
| `normalized` | NormalizedClaims |
| `claims` | received claim set as JSON text, ≤ 8 KiB, no header, no signature |
| `tokenId` | id (not value) of the issued/reused token |

`UnverifiedAttempt`: `time`, `remoteAddress`, `category`
(`UNKNOWN_ISSUER`, `BAD_SIGNATURE`, `MALFORMED`, `EXPIRED`, `WRONG_AUDIENCE`, `STALE_KEYS`). No content.

### ChangeRecord

`time`, `actor` (user id, or `configuration-as-code`/`system`), `action`
(e.g. `ACCOUNT_CREATED`, `SCOPE_CHANGED`, `RULE_ADDED`, `TOKEN_REVOKED`, `PROVIDER_REMOVED`),
`summary` (before/after of non-secret fields).

### ServiceAccountCause (build attribution)

`accountId` (id at trigger time), `accountUid`, `tokenKind` (`STATIC`/`EXCHANGED`), and for
exchanged tokens `providerName`, `repository`, `branch`, `workflow`, `runId`. Persisted in the
build record with the usual `CauseAction`.

## Relationships

```text
Folder (ItemGroup item) 1 ── * ServiceAccount 1 ── * Grant * ── 1 Folder (by folder id)
                                      │ 1 ── * TrustRule * ── * WorkloadIdentityProvider
                                      │ 1 ── * StaticToken
                                      │ 1 ── * ExchangeHistoryEntry / UnverifiedAttempt / ChangeRecord
ExchangedToken * ── 1 ServiceAccount, 1 TrustRule, 1 WorkloadIdentityProvider   (by id, validated live)
Build * ── 0..1 ServiceAccountCause
```

## In-memory structures (no persistence)

| Structure | Purpose |
|---|---|
| `ServiceAccountRegistry` | uid → immutable account snapshot; id → uid; folder id → live folder; item ref id → live item; static-token hash → (uid, token uuid) |
| reuse table | reuse key → `ActiveTokenRecord` |
| rate-limit buckets | per remote address, per account (bounded, expiring) |
| usage counters | per static token and per account, flushed by periodic work |
| key sets | provider id → keys + fetch time |
| metrics | counters by provider × result and by token type |
