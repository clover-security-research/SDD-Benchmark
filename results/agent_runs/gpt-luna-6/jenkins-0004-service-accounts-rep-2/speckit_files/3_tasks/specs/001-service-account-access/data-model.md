# Data Model: Service Account Access

This model describes durable state and the request-scoped identities derived from it. Durable records use Jenkins XStream-compatible Java model objects and the Jenkins core persistence APIs. Secret fields must never be serialized as ordinary plaintext strings.

## Service Account

**Owner**: one non-root `ItemGroup` that is also an `Item`.

| Field | Type | Validation / behavior |
| --- | --- | --- |
| `id` | UUID/string | Generated once; stable across owner rename and account rename; unique controller-wide. |
| `name` | string | Required, Jenkins-safe identifier; unique within owner; immutable ID remains the authentication key. |
| `enabled` | boolean | Defaults true. False rejects static and exchanged credentials immediately. |
| `ownerId` | UUID/string | Stable ID of the owning item group; owner data is physically stored below that group's persistence root. |
| `createdAt`, `createdBy` | timestamp, user ID | Set on create; retained for audit. |
| `updatedAt`, `updatedBy` | timestamp, user ID | Updated for every account, scope, rule, or token metadata change. |
| `grants` | ordered list of Folder Grant | Must include the owner as the first grant. No duplicate target folders. |
| `rules` | ordered list of Trust Rule | Stable rule IDs; first matching enabled rule is used. |
| `staticTokens` | list of Static Token metadata | Secret is shown once and stored only as a verifier. |
| `exchangeHistory` | newest-first list of Exchange Attempt | Retain at most 200 entries; submitted identity token encrypted at rest. |
| `revision` | monotonic integer | Increment on effective state changes; assists cache invalidation and token compatibility checks. |

The account's displayed name is derived as the current owner path plus account name. The account ID, not that path, is used by exchange requests and remains unchanged when the owner or account is renamed.

## Folder Grant

| Field | Type | Validation / behavior |
| --- | --- | --- |
| `folderId` | UUID/string | Stable ID resolved to a live item group; invalid or deleted targets reject a save. |
| `permissions` | ordered set of permission IDs | Allowlist: Item/Read, Item/Discover, Item/Build, Item/Cancel, Item/Workspace, Item/Configure, Item/Create, Item/Delete, Run/Update, Run/Delete, Run/Replay, Run/Artifacts, and Credentials/View only when installed. No global administration, agent, or cloud permissions. |

Every proposed permission is checked against the configuring owner's current permission on that target folder. A grant applies to the target and its item descendants. The authorizer evaluates the currently configured Jenkins permission implication rules while also requiring the token's explicit grant. Removing a grant or permission immediately removes that access from static and exchanged credentials.

## Static Token

| Field | Type | Validation / behavior |
| --- | --- | --- |
| `id` | UUID/string | Non-secret lookup key, unique within account. |
| `name` | string | Required display label; unique within account. |
| `verifier` | hash/byte array | One-way verifier; constant-time comparison; never recoverable for redisplay. |
| `createdAt`, `createdBy` | timestamp, user ID | Audit metadata. |
| `expiresAt` | timestamp | Required; after creation and no more than 90 days from creation. |
| `revokedAt`, `revokedBy` | optional timestamp, user ID | Present means credential is rejected immediately. |
| `lastUsedAt` | optional timestamp | Updated on successful auth. |
| `useCount` | integer | Incremented on successful auth. |

The generated secret is returned once at creation. Static token authorization uses the account's current scope, not a creation-time snapshot.

## Identity Provider

Stored in controller-global configuration, independent of account records.

| Field | Type | Validation / behavior |
| --- | --- | --- |
| `id` | UUID/string | Stable identifier used by history and normalized claim records. |
| `name` | string | Required administrator-facing label. |
| `type` | enum | `github-actions` or `gitlab-ci`. |
| `issuer` | URI | Required exact issuer match; HTTPS except explicitly supported local/test setups. Unique after URI normalization. |
| `metadataUrl` / `jwksUrl` | URI | Preset or validated derived endpoint; never taken from untrusted JWT claims. Fetches use controller proxy, bounded timeouts, response cap, cache, and unknown-key refresh. |
| `enabled` | boolean | Disabled provider cannot verify or exchange tokens. |
| `createdAt`, `updatedAt`, actor IDs | audit metadata | Provider changes are auditable. |

Provider key sets and metadata are runtime caches, not authoritative durable state. A key-fetch outage fails closed and reports a provider-unavailable category.

## Trust Rule

Belongs to one service account and has stable `id` and explicit `order`.

| Field | Type | Validation / behavior |
| --- | --- | --- |
| `id` | UUID/string | Stable identifier stored in exchanged-token metadata and history. |
| `name` | string | Required and unique in account. |
| `enabled` | boolean | Disabled rule is skipped. |
| `conditions` | ordered map of canonical claim to pattern | Repository is required. Optional Branch, Environment, Event, Workflow. Each configured condition must match; patterns are case-sensitive full-string globs (`*`, `?`). |
| `scopeLimit` | optional ordered list of Folder Grant | If absent, account scope applies. If present, must be a subset of current account scope, with no new folders or permissions. |
| `lifetimeSeconds` | integer | At least 900 seconds and at most current controller maximum; newly created rule defaults to 3600 seconds. |
| `createdAt`, `createdBy`, `updatedAt`, `updatedBy` | audit metadata | Retain changes. |
| `revision` | monotonic integer | Increment on edits. |

The controller maximum defaults to 43,200 seconds and is configurable from 900 to 86,400 seconds. First-match order is deterministic and displayed/editable by account owners. A PR/MR claim must match an explicit Event condition.

## Exchanged Token

This is a durable server-side credential record, not a human user or a self-contained JWT.

| Field | Type | Validation / behavior |
| --- | --- | --- |
| `id` | UUID/string | Non-secret lookup key. |
| `secretVerifier` | hash/byte array | Verifies presented opaque credential in constant time. |
| `reusableSecret` | encrypted bytes | Present only while token is eligible for retry reuse; decryptable only with Jenkins confidential key material. |
| `accountId`, `providerId`, `ruleId` | IDs | Foreign references resolved on every auth. Missing account/provider/rule or disabled account/rule rejects. |
| `scopeAtIssue` | ordered list of Folder Grant | Immutable issuance ceiling; never widened after issuance. |
| `ruleRevisionAtIssue`, `accountRevisionAtIssue` | integer | Aid compatibility and cache invalidation; current state is still consulted on every authorization. |
| `normalizedJobIdentity` | canonical provider/repository/branch/workflow/run tuple | Defines eligible same-job retry reuse and preserves attribution. |
| `issuedAt`, `expiresAt` | timestamps | Expiry must be within selected rule lifetime. Valid through restart until expiry if current state remains valid. |
| `revokedAt` | optional timestamp | Present means rejected immediately. |

Effective permissions are the intersection of the token's issuance scope, the account's current scope, and the current issuing rule's limits. A retry returns the existing secret only for the same normalized job context, compatible effective scope, and at least ten minutes remaining; all other valid exchanges mint a replacement.

## Exchange Attempt

One record per exchange or dry-run rule test; retained records are trimmed to 200 per account.

| Field | Type | Validation / behavior |
| --- | --- | --- |
| `id` | UUID/string | Stable audit correlation ID. |
| `occurredAt` | timestamp | UTC. |
| `providerId` | optional ID | Set after provider can be identified. |
| `result` | enum | Success or stable failure category (invalid request/token, unknown issuer, provider unavailable, disabled account, no matching rule, etc.). |
| `matchedRuleId` | optional ID | Set only on match. |
| `ruleResults` | ordered list | Per-rule outcome and safe mismatch reason; available in protected account history and rule tester. |
| `originalClaims` | JSON object | Verified claim set with token secrets omitted. |
| `normalizedClaims` | canonical claim object | Repository, branch, environment, event, workflow, and run identity where present. |
| `identityTokenCiphertext` | encrypted bytes | Submitted CI identity token retained encrypted as required; only revealable through folder-reader-protected history. |
| `credentialId` | optional ID | References resulting/reused exchanged token for successful exchange; never contains the secret. |
| `requestCorrelationId` | string | Safe diagnostic handle returned in failure/success metadata. |

Do not log the original identity token, the opaque Jenkins credential, or encrypted values. Public unauthenticated responses contain stable failure categories but do not disclose individual rule patterns or claims.

## Service-Account Build Cause

Persisted Jenkins `Cause` subtype attached to builds started under a service-account authentication.

| Field | Type | Validation / behavior |
| --- | --- | --- |
| `accountId`, `accountDisplayName` | ID, string | Stable ID plus display value captured at build start. |
| `credentialKind` | enum | Static or exchanged. |
| `providerName` | optional string | Present for exchanged identity. |
| `repository`, `branch`, `workflow`, `runIdentity` | optional strings | Canonical claims available at build start. |

The cause retains build-time attribution if the account or provider is later renamed or deleted.

## State Transitions

- Account: `enabled → disabled → enabled`, or either state to `deleted`. Disable/delete rejects all associated credentials immediately.
- Static token: `active → expired` or `active → revoked`; terminal states cannot return to active. Replacement means creating a new token.
- Exchanged token: `active → expired`, `revoked`, `account-disabled`, `rule-removed`, or scope-limited by a reduction to current account/rule grants. It cannot gain authority after issuance.
- Provider: `enabled ↔ disabled`, or removed. Removing/disabling a provider prevents new exchanges; existing exchanged credentials remain governed by their expiry, account, and rule state unless the rule is removed.
- Rule: `enabled ↔ disabled`, edited with monotonically increasing revision, reordered, or removed. Removal invalidates its exchanged tokens immediately.
