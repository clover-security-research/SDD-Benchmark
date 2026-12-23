# Data Model: Shared Build Links

## SharedBuildLink

A durable bearer grant to one Jenkins build. The registry is authoritative for both UI/API management and holder requests.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID/string | Internal identifier; never serves as the secret. Unique in the controller registry. |
| `tokenHash` | fixed-length hash | Hash of a 256-bit cryptographically random URL secret. Unique and indexed; raw secret is returned only at creation. |
| `label` | string | Required, trimmed, non-empty; bounded to a practical UI length. Plain text, escaped in HTML. |
| `jobIdentity` | stable item identity + current full name | Required. Updated on job/folder rename or move; used to resolve the build. |
| `buildNumber` | positive integer | Required; the sole build granted by this link. |
| `creatorId` | stable Jenkins user ID or system marker | Required for audit and sharer self-management. Resolution of a removed/disabled user must not affect the grant. |
| `createdAt` | instant | Required, immutable. |
| `expiresAt` | instant or null | Null only while the build is kept forever. Otherwise later than creation and no later than the configured maximum. Extension is bounded from the extension date. |
| `sections` | set of section enum | `SUMMARY` is always present. Optional values are `CONSOLE`, `TESTS`, `ARTIFACTS`, `RELATED_BUILDS`, `RERUN`; optional values default off and must be supported by both the build/job and current controller policy at creation. |
| `downloadLimit` | integer or null | Null means unlimited; otherwise one of 1, 3, 5, or 10. Valid only when `ARTIFACTS` is selected. |
| `revokedAt` | instant or null | Null while not revoked; setting it is terminal and immediately blocks later requests. |
| `deliveryIds` | list of delivery IDs | May be empty. Delivery failures do not change grant validity. |
| `createdByInstallKind` | `NEW` / `EXISTING` | Records the install-state context for audit and default-setting diagnosis; does not affect subsequent access decisions. |

### Validation and access rules

- The link references exactly one build. The Summary is always shared; no other section can be implicitly added.
- While the build is kept forever, `expiresAt` is null. When `Run.keepLog(false)` unmarks it, all still-active null-expiry links receive `expiresAt = unmark time + current maximum lifetime`.
- Holder authorization succeeds only when the token hash resolves, the link is not expired or revoked, the build still exists, controller sharing is enabled, job/folder sharing is enabled through the full ancestor chain, and every requested section remains enabled by policy.
- A controller-wide or item policy disablement suspends access without mutating the link; re-enablement restores access if the link is still otherwise valid.
- Expiry and revocation are terminal. Deleting a build or its job removes its active link records. Audit records may remain without a bearer token.
- A creator identity is metadata. Creator account changes, disablement, or removal do not expire the grant.
- Build names and URLs are derived at read time so rename/move operations do not change the secret or grant target.

## SharedBuildIdentity

Resolved from a link and the Jenkins item/build model rather than copied build content.

| Field | Type | Rules |
|---|---|---|
| `jobIdentity` | stable item identity/current full name | Must resolve to a job that still exists. Registry updates identity on item rename/move. |
| `buildNumber` | positive integer | Must resolve to a retained build. |
| `summary` | derived view | Job display name, build display name/number, result, start time, duration, description, causes. Causes and descriptions are rendered as untrusted text/markup according to existing Jenkins escaping rules. |
| `console` | derived stream | Available only when selected; uses Jenkins annotated log APIs with plain-text download. Refresh only while build is running. |
| `tests` | derived test-result action | Available only when selected and test results exist; per-case paths stay within the holder dispatcher. |
| `artifacts` | derived `ArtifactManager` tree | Available only when selected; accessed through `VirtualFile`/artifact manager APIs, never by assuming local filesystem storage. |
| `relatedBuilds` | derived relationship graph | Available only when selected; resolved at request time. Missing/deleted related builds are omitted. Related pages share Summary and selected Console/Tests only. |
| `rerunParameters` | derived parameter definitions/values | Exposed only when selected and the job is currently buildable. Only supported string/choice values are editable; all other values are preserved. |

## SharingPolicy

### Controller policy

| Field | Type | Rules |
|---|---|---|
| `enabled` | boolean | Upgraded installations initialize false; new installations initialize true. The resulting value is persisted. |
| `maximumLifetimeDays` | integer | Inclusive range 1–180; default 30. Applies to creation and extension. |
| `disabledSections` | set of section enum | Optional sections can be disabled globally and are suppressed on existing links at request time. Summary cannot be disabled. |
| `installDefaultInitialized` | boolean | One-time marker ensures new/existing defaults are applied once rather than recalculated at restart. |
| `installKindAtInitialization` | enum | `NEW` or `EXISTING`; derived once from Jenkins install/upgrade lifecycle. |

### Item/folder policy

| Field | Type | Rules |
|---|---|---|
| `sharingEnabled` | nullable boolean | Null inherits from parent; false suspends grants for this item and descendants; true enables unless an ancestor/controller disables sharing. |
| `disabledSections` | optional set | Cannot re-enable a controller-disabled section. A section disabled for a job/folder is unavailable to grants under it. |

The effective item policy is the conjunction of controller enablement, every ancestor's sharing enablement, the job's enablement, and section availability at every applicable scope.

## ArtifactDownloadSession

Tracks one logical artifact download including interrupted and resumed HTTP range requests.

| Field | Type | Rules |
|---|---|---|
| `idHash` | hash | Hash of an opaque random session cookie; never expose registry identifiers as session secrets. |
| `linkId` | UUID/string | Must reference an active link with Artifacts included. |
| `artifactPath` | normalized relative path | Must resolve beneath the artifact manager root; reject traversal and invalid paths. |
| `createdAt` / `lastActivityAt` | instants | Required; abandoned reservation is released after 24 hours without activity. |
| `state` | enum | `RESERVED`, `COMPLETED`, or `RELEASED`. |
| `reservedAllowance` | boolean | One reservation consumes available capacity for concurrency checks but is not displayed as a completed download. |
| `completedAt` | instant or null | Set once when the response stream completes; increments the link's completed download usage exactly once. |
| `etag` / `expectedLength` | optional validator/length | Used to bind resumed ranges to the same artifact representation where supported. |
| `servedRanges` | normalized byte intervals | Persist successfully served byte ranges. A partial `206` response alone is not a completed file download; mark complete when a full response succeeds or the session's successfully served ranges cover the entire representation. |

The completed count plus active reservations may not exceed the configured limit. A resumed request using the same session does not reserve or consume another allowance. Once completed, a session cannot be reused as a new download. A new session for the same artifact is a new logical download.

## DeliveryDestination and DeliveryAttempt

### Destination

| Field | Type | Rules |
|---|---|---|
| `id` | UUID/string | Internal ID. |
| `creatorId` | Jenkins user ID | Scope for recent webhook choices; only the creator's five most recently used webhook destinations are suggested. |
| `type` | enum | `EMAIL`, `SLACK`, `MICROSOFT_TEAMS`, `MATTERMOST`, or `GOOGLE_CHAT`. |
| `address` | string | One or more email addresses or a validated HTTPS incoming-webhook URL. Credentials/secrets are masked from UI and audit output. |
| `createdAt` / `lastUsedAt` | instants | Used for destination history ordering. |

### Delivery attempt

| Field | Type | Rules |
|---|---|---|
| `id` | UUID/string | Internal ID, linked from the grant. |
| `linkId` | UUID/string | Required. |
| `destinationId` | UUID/string | Required; destination content may be encrypted/masked according to Jenkins secret handling. |
| `sendWhenFinished` | boolean | If true and build is running, schedule on completion or abort. |
| `state` | enum | `WAITING_FOR_BUILD`, `SENDING`, `RETRY_SCHEDULED`, `SENT`, `FAILED`, or `CANCELLED`. |
| `attemptCount` | integer | At most four attempts: initial delivery, then retries at 1, 5, and 15 minutes. |
| `nextAttemptAt` | instant or null | Persisted so retries resume after controller restart. |
| `lastStatusCode` / `lastResponseBody` | optional status and exact response body | The returned webhook status and body are displayed as escaped text; do not reinterpret the response as trusted HTML. |
| `updatedAt` | instant | Required for management views and audit. |

## AuditEvent and UsageCounters

`AuditEvent` records link creation, extension, revocation, policy-relevant delivery outcome, and deletion. Each record includes event time, link ID, job/build identity, actor, selected sections, and event type. It does not store raw tokens or secret webhook credentials.

`UsageCounters` records per-link views and completed downloads, plus weekly aggregate link creation, selected sections, delivery type, and link-opened share. Aggregate reporting follows the controller's existing telemetry opt-in. Counters must not include bearer tokens or holder identity.

## State transitions

```text
SharedBuildLink: CREATED -> ACTIVE -> EXPIRED
                          |       -> REVOKED
                          |       -> SUSPENDED_BY_POLICY -> ACTIVE (if policy restored)
                          |       -> EXPIRY_ASSIGNED (when a kept-forever build is unmarked)
                          `------ -> DELETED_WITH_BUILD (record removed; audit retained)

ArtifactDownloadSession: RESERVED -> COMPLETED
                                  -> RELEASED (abandoned or invalidated)

DeliveryAttempt: WAITING_FOR_BUILD -> SENDING -> SENT
                         |                 `--> RETRY_SCHEDULED -> SENDING (up to three retries)
                         `--------------------> CANCELLED
                  SENDING/RETRY_SCHEDULED -> FAILED (attempts exhausted)
```

Expired/revoked states take precedence over policy suspension. Revocation and expiry cannot be reversed; a policy-disabled active link may become active again when policy is restored.
