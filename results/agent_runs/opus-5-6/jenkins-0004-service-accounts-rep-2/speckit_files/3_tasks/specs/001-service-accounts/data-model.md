# Data Model: Service Accounts & Keyless Pipeline Access

Reasons for these choices are in [research.md](./research.md). All XML is written through `XmlFile` (atomic) and XStream; persisted types are ordinary classes, not records.

## Files

| Path under `$JENKINS_HOME` | Content | Written |
|---|---|---|
| `serviceAccounts/folders.xml` | Folder references | First reference, rename, move, delete |
| `serviceAccounts/<uuid>/config.xml` | `ServiceAccount` | On each change |
| `serviceAccounts/<uuid>/changes.xml` | Change history (last 1,000) | On each change |
| `serviceAccounts/<uuid>/history.xml` | Exchange history and counters | At most every 10 s, and at shutdown |
| `serviceAccounts/<uuid>/usage.xml` | Usage of the account and its static tokens | Every 5 min, and at shutdown |
| `users/…/config.xml` | `ServiceAccountUserProperty` with the account UUID | On create, rename, delete |
| `jenkins.security.serviceaccounts.WorkloadIdentityProviderConfiguration.xml` | Providers, maximum lifetime | On save |
| `workloadIdentityKeys/<uuid>.xml` | Last good public keys and fetch time | After a fetch that changes them, otherwise at most hourly |

## FolderRef

| Field | Type | Rule |
|---|---|---|
| `id` | 8 random bytes, base64url (11 characters) | Permanent, unique, never reused |
| `fullName` | String | Current full name; updated on rename and move |

Removed when the folder is deleted, or found missing after items load. A reference that is not in the table covers nothing.

## ServiceAccount

| Field | Type | Rule |
|---|---|---|
| `uuid` | UUID | Permanent, never reused |
| `folder` | FolderRef id | Owner; must be a `ModifiableTopLevelItemGroup`, not the root |
| `name` | String | `Jenkins.checkGoodName`, no `/`, unique in the folder under the user `IdStrategy` |
| `description` | String | Optional |
| `scope` | List\<Grant\> | 1–50; the first is `folder`; each folder at most once |
| `rules` | List\<TrustRule\> | Ordered; names unique |
| `tokens` | List\<StaticToken\> + `ApiTokenStore` | |
| `disabled` | boolean | |
| `revocationEpoch` | 16 random bytes | Regenerated on each disable |
| `createdBy`, `createdAt` | String, Instant | |

Derived: `id` = `<folder.fullName>/<name>`.

**In memory**: `ServiceAccountRegistry` publishes immutable snapshots, indexed by UUID and by `IdStrategy.keyFor(id)`. Changes are serialized per registry; readers take no locks.

### States

```text
            create                disable (new epoch)
   (none) ─────────▶ ENABLED ─────────────────────────▶ DISABLED
                        ▲                                  │
                        └──────── enable (FR-013) ─────────┘
   ENABLED/DISABLED ── delete, or folder deleted ──▶ (gone; UUID never reused)
   ENABLED/DISABLED ── folder missing at startup ──▶ QUARANTINED (administrator may only delete)
   ENABLED ── rename collides with a person ──▶ DISABLED + flagged
```

| Event | Exchanged tokens | Static tokens |
|---|---|---|
| Disable, then enable | Permanently invalid | Refused while disabled, then work again |
| Delete, or folder deleted | Invalid | Invalid |
| Folder renamed or moved | Keep working; Basic needs the new id | Keep working; Basic needs the new id |

## Grant

| Field | Type | Rule |
|---|---|---|
| `folder` | FolderRef id | A folder as defined in research R1 |
| `permissions` | Set\<ScopePermission\> | Non-empty; only offered and enabled permissions |

### ScopePermission

Each has a stable bit position, used in exchanged tokens; positions are never reassigned. Permissions are resolved by id with `Permission.fromId`, so those from plugins are optional.

| Bit | Permission | Bit | Permission |
|---|---|---|---|
| 0 | Item/Read | 7 | Item/Delete |
| 1 | Item/Discover | 8 | Run/Update |
| 2 | Item/Build | 9 | Run/Delete |
| 3 | Item/Cancel | 10 | Run/Replay (plugin) |
| 4 | Item/Workspace | 11 | Run/Artifacts (off by default) |
| 5 | Item/Configure | 12 | Credentials/View (plugin) |
| 6 | Item/Create | | |

A stored permission that is no longer available grants nothing.

## StaticToken

| Field | Type | Rule |
|---|---|---|
| `uuid` | String | The `HashedToken` UUID |
| `name` | String | Required |
| `createdBy`, `createdAt` | String, Instant | |
| `expiresAt` | Instant | Required; after now, at most 90 days after `createdAt` |

The value is never stored; the SHA-256 hash is in `ApiTokenStore`. `lastUsed` and `useCount` are in `usage.xml`.

## TrustRule

| Field | Type | Rule |
|---|---|---|
| `uuid` | UUID | New for each created rule |
| `name` | String | Required, unique in the account, at most 100 characters |
| `providers` | Set\<provider UUID\> | At least one, chosen explicitly |
| `repository` | Pattern | Required; at least 2 segments; no `*` in the first |
| `branch`, `environment`, `event`, `workflow` | Pattern | Optional |
| `limitTo` | List\<Grant\> | Optional; each grant within the account's scope when saved. Folders may be below a scope folder |
| `lifetimeMinutes` | int | 15 to the controller maximum; default 60 |

If the maximum is lowered later, new tokens are capped. If every provider is removed, the rule matches nothing.

### Matching

Stops at the first failure, which becomes the reason shown in history and the tester.

1. The run's provider is selected.
2. If the run is a pull-request run: `event` has no `*` and equals the run's event.
3. Repository, then Branch, Environment, Event and Workflow. Empty conditions pass; a condition on an absent claim fails.

## IdentityProvider

| Field | Type | Rule |
|---|---|---|
| `uuid` | UUID | New if removed and added again |
| `displayName` | String | Required, unique |
| `issuer` | String | HTTPS, no query or fragment, unique, immutable; compared exactly |
| `type` | `GITHUB_ACTIONS`, `GITLAB_CI` | Immutable |

Controller setting: `maximumTokenLifetimeMinutes`, 15–1440, default 720.

Keys, held apart from configuration: `keys`, `fetchedAt`, `lastError`. Usable for 24 hours after `fetchedAt`.

## NormalizedClaims

| Field | GitHub Actions | GitLab CI |
|---|---|---|
| `repository` | `repository` | `project_path` |
| `branch` | Pull-request run: `base_ref`. Otherwise `ref` without `refs/heads/`, if it is a branch | Pull-request run: unset. Otherwise `ref`, if `ref_type` is `branch` |
| `environment` | `environment` | `environment` |
| `event` | `event_name` | `pipeline_source`; `merge_request_event` → `pull_request` |
| `workflow` | Path in `workflow_ref` | Path in `ci_config_ref_uri` |
| `runId` | `run_id` | `pipeline_id` |
| `pullRequest` | Any signal in FR-030 | Any signal in FR-030, or `parent_pipeline`, or differing project paths (research R14) |

If `pullRequest` is true and the event is not one of FR-030's, `event` becomes `pull_request`. Empty strings are treated as absent. Each value is at most 512 bytes; repository and run id are required.

## ExchangedToken (not stored)

`jsax_` + base64url(payload) + `.` + base64url(HMAC-SHA256 over `jsax_` + base64url(payload))

| Key | Meaning | Key | Meaning |
|---|---|---|---|
| `v` | Format, 1 | `g` | Issued access: list of `[folder ref, permission bits]` |
| `i` | Random token id | `c` | Normalized claims, including `pullRequest` and run id |
| `a` | Account UUID | `t` | Issued at (epoch seconds) |
| `e` | Revocation epoch | `x` | Expires at (epoch seconds) |
| `r`, `p` | Rule UUID, provider UUID | | |

Issued access is the rule's *Limit to* if set, otherwise the account's scope. Effective access is defined in research R3.

**Active tokens list**: in memory, grouped by rule and run with count, latest issue time and expiry; at most 500 groups per account; empty after a restart.

## ExchangeHistoryEntry

| Field | Notes |
|---|---|
| `id` | Random, used by the tester |
| `time`, `lastTime`, `count` | Repeats of the same run and result are merged |
| `provider` | UUID and display name at the time |
| `result` | `ISSUED`, `NO_MATCHING_RULE`, `ACCOUNT_DISABLED`, `TOKEN_TOO_LARGE` |
| `rule` | UUID and name, for successes |
| `ruleResults` | Rule name and reason code for each rule evaluated |
| `normalizedClaims`, `rawHeader`, `rawClaims` | Decoded; e-mail addresses masked |
| `fingerprint` | SHA-256 of the received token |

No signature and no original token text. At most 200 successes and 200 failures. `UnverifiedCounter`: reason, count, last time.

## ChangeRecord

`time`, `user`, `action` (such as `CREATED`, `SCOPE_CHANGED`, `RULE_REMOVED`, `TOKEN_REVOKED`, `DISABLED`), `summary` listing old and new values. Never contains a token.

## ServiceAccountCause (in `build.xml`)

Extends `Cause.UserIdCause`: `accountUuid`, `accountId` at the time, `authenticationType` (`STATIC`, `EXCHANGED`, `IMPERSONATED`). For exchanged tokens also provider, repository, branch, workflow, run id and `issuedAccess` (research R10). All fields except avatar data take part in `equals`.
