# Data Model: Shared Build Links

## SharedBuildLink

One grant to one Jenkins build. Persisted by `SharedBuildLinkManager` in the controller registry.

| Field | Type | Rules |
|---|---|---|
| `linkId` | opaque internal identifier | Unique registry key; not a holder credential. |
| `tokenHash` | byte/string digest | Unique digest of a cryptographically random bearer token; used for lookup. Never render or log it. |
| `encryptedDeliveryToken` | encrypted secret, optional | Only retained when delayed delivery/retry needs the link URL; cleared when no longer needed. |
| `buildExternalizableId` | string | Required stable Jenkins build identifier; resolve to the same build through renames/moves. Missing build makes the link unavailable and triggers cleanup. |
| `label` | string | Required, trimmed, non-empty, length-limited; HTML-escaped on output. |
| `sections` | set of enum | `SUMMARY` is implicit and always granted. Optional values: `CONSOLE`, `TESTS`, `ARTIFACTS`, `RELATED_BUILDS`, `RERUN`. Must be applicable and enabled when created. Current policy can hide a previously granted section. |
| `creatorId` | string | Snapshot of the Jenkins user ID at creation; informational and never required to resolve access. |
| `creatorDisplayName` | string | Creation-time display snapshot for management and audit. |
| `createdAt` | instant | Required UTC timestamp. |
| `expiresAt` | instant or null | Null only while its build is kept forever. Otherwise must be no later than the current policy maximum. |
| `foreverRetentionObserved` | boolean | Tracks whether this link was created for a build kept forever; when that retention state ends, set a normal maximum expiry from that transition. |
| `artifactDownloadLimit` | integer or null | Null means unlimited; otherwise one of 1, 3, 5, 10. Relevant only when `ARTIFACTS` is granted. |
| `completedArtifactDownloads` | non-negative integer | Increment once per completed file transfer, atomically. Resumed ranges for one transfer do not count again. |
| `viewCount` | non-negative integer | Count of valid holder page/API views, updated safely; does not include unavailable requests. |
| `state` | enum | `ACTIVE` or `REVOKED`; expiry/deletion/policy disablement are evaluated conditions, not destructive state rewrites, so re-enabling policy restores links still within expiry. |
| `createdWithPolicyVersion` | optional version/epoch | Diagnostic snapshot used to identify grants created under prior controller policy; it does not bypass current policy. |
| `deliveryRecords` | list of `DeliveryRecord` | Zero or more destination outcomes, including deferred delivery state. |
| `rerunRecords` | list of `RerunRecord` | Queued run identifiers/progress references issued through this grant. |

### Link validation and state transitions

- Creation validates user build-read access, effective share permission, applicable sections, job buildability for Re-run, label, expiry, download cap, and effective maximum lifetime.
- Creation starts in `ACTIVE`; revocation is terminal. Extend changes `expiresAt` only for an active expiring link and cannot exceed the current maximum measured from extension time. A duplicate creates a new token and record.
- Every public route resolves the token and checks active state, expiry, build retention/existence, and current global/job/folder policy before serving any content.
- Changing policy can hide grants without mutating them; re-enabling policy restores access only for active, unexpired links.
- The build's permanent-retention transition changes a null expiry to current time plus the then-effective maximum. Build/job deletion removes the links and associated delivery/rerun data.

## SharedBuildSharingPolicy

Effective policy is evaluated from controller to containing folders to job. More restrictive scope wins.

| Scope | Data | Rules |
|---|---|---|
| Controller | `enabled`, `maxLifetimeDays`, `disabledSections`, `publicBaseUrl`, rollout initialization marker, webhook destination restrictions | Max lifetime 1–180 days, default 30. Feature rollout default is enabled for new installs and disabled for upgrades until explicitly saved. Disabled sections are unavailable for both new and existing links. Public address is configured/trusted, not derived from an untrusted request Host header. |
| Folder | `sharingDisabled` (via `SharedBuildFolderPolicy` extension) | A folder owner may disable sharing for descendants. Core supplies the policy hook; a folder implementation supplies persistence and UI. |
| Job | `sharingDisabled` job property | A job owner may disable sharing for builds in that job. |
| Effective request policy | `canShare`, enabled sections, max lifetime, enabled state | Recomputed for link creation, extension, holder access, artifact transfer, and rerun. The creator's account status is not part of the decision. |

## DeliveryRecord

Represents one attempted delivery to an email address or supported incoming webhook.

| Field | Type | Rules |
|---|---|---|
| `destinationType` | enum | `EMAIL`, `SLACK`, `MICROSOFT_TEAMS`, `MATTERMOST`, `GOOGLE_CHAT`. |
| `destinationReference` | protected string | Email or webhook reference; mask in management UI and do not write secrets to logs. |
| `state` | enum | `PENDING_BUILD`, `SENDING`, `RETRY_WAIT`, `DELIVERED`, `FAILED`. |
| `attemptCount` | integer | Initial delivery plus at most three retries. |
| `nextAttemptAt` | instant or null | Durable retry schedule; waits follow 1, 5, then 15 minutes. |
| `lastStatus` | integer/string | SMTP or HTTP outcome. For webhook test send, return response status and a bounded, sanitized body. |
| `lastError` | string or null | Bounded and sanitized failure summary visible to authorized sharer. |

## AuditEvent

Append-only feature event associated with a link and actor snapshot.

| Field | Type | Rules |
|---|---|---|
| `eventId` | opaque identifier | Unique, monotonically ordered within the registry. |
| `linkId` | identifier | Link associated with the event; retain only within configured record-retention window. |
| `eventType` | enum | `CREATED`, `EXTENDED`, `REVOKED`, `DELIVERY_ATTEMPTED`, `DELIVERED`, `DELIVERY_FAILED`, `VIEWED`, `ARTIFACT_COMPLETED`. |
| `occurredAt` | instant | UTC time. |
| `actorId` / `actorDisplayName` | strings | Snapshot; holder events use an anonymous-holder marker and do not create a Jenkins user identity. |
| `details` | bounded map | Event-specific non-secret details such as destination type or section. Never include bearer tokens, full webhook secrets, artifact contents, or raw request headers. |

## ArtifactTransfer

Short-lived transfer accounting record for artifact caps and HTTP Range resumption.

| Field | Type | Rules |
|---|---|---|
| `transferId` | opaque identifier | Scoped to one link and artifact path; cannot authorize another resource. |
| `linkId` | identifier | Parent link. |
| `artifactPath` | normalized relative path | Reject absolute paths, traversal, and paths outside the build's artifact root. |
| `expectedLength` | non-negative integer or unknown | Used to determine successful completion where available. |
| `completed` | boolean | Transition to true once after the full transfer completes; the cap counter increments atomically at this transition. |
| `lastActivityAt` | instant | Used to expire abandoned transfers and reclaim state. |

## RelatedBuild and RerunRecord

- `RelatedBuild` is a derived view, not persisted link authority. Resolve current upstream/downstream relationships when requested. A related-build page receives Summary and only the originating link's Console/Tests grants; it never inherits Artifacts or Re-run.
- `RerunRecord` stores the new build's stable externalizable ID, queue/build state, and creation time. The holder can access progress only through the originating valid link and only while the page session is active. Parameter edits are restricted to string and choice definitions; other original values remain unchanged.

