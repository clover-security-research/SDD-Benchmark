# Data Model: Add from Link and Folder Feeds

All records are owned by the Files app. IDs are database-generated opaque identifiers. Time values are stored in UTC; schedule evaluation uses the instance timezone captured for the feed. Sensitive source credentials and signing secrets are encrypted at rest. Trigger capability tokens are stored as hashes for lookup plus an encrypted copy for authorized display; request nonces are stored as hashes.

## LinkImport

Represents one user-requested download into a destination folder.

| Field | Type | Rules |
|---|---|---|
| id | integer/opaque ID | Primary key |
| folderId | file node ID | Stable folder node; must resolve for requester at execution |
| requesterId | user ID | Authenticated actor; transfer usage is attributed to this person |
| sourceUrl | text | HTTP(S) only; no userinfo; must pass host policy |
| authMode | enum | none, basic, bearer |
| encryptedCredentials | nullable text | Encrypted while queued/running; erased after terminal retention window |
| targetName | string | Sanitized Files name; chosen by user |
| status | enum | pending, running, succeeded, failed, cancelled |
| progressBytes | integer | Monotonic actual bytes received |
| expectedBytes | nullable integer | Advisory response length only |
| resultFileId | nullable file node ID | Set only after publication |
| resultName | nullable string | Actual keep-both name |
| errorCode | nullable enum | Stable UI error category; no secret or credential detail |
| errorMessage | nullable string | Safe, actionable localized summary |
| startedAt, completedAt | nullable timestamp | UTC |
| transferredBytes | integer | Includes failed transfer bytes for budget accounting |

Validation: destination must still grant upload permission; name must satisfy Files filename rules; actual content cannot exceed the configured maximum or remaining daily budget. Failure and cancellation never publish staged bytes.

## FolderFeed

Represents one managed source and its one current file.

| Field | Type | Rules |
|---|---|---|
| id | integer/opaque ID | Primary key |
| folderId | file node ID | Stable ordinary Files folder; moves/renames preserve association |
| fileId | nullable file node ID | Current managed file; set after initial successful publish |
| creatorId | user ID | Original creator, retained for display/history |
| responsibleUserId | user ID | Current budget owner and lifecycle owner |
| displayName | string | Required; defaults to selected filename |
| sourceUrl | text | HTTP(S) only; omit userinfo; allowlisted under current policy on every run |
| authMode | enum | none, basic, bearer |
| encryptedCredentials | nullable text | Encrypted at rest; never returned by read APIs |
| scheduleType | enum | hourly, daily, weekly, trigger |
| scheduleHour, scheduleMinute, scheduleWeekday | nullable integers | Local instance timezone; validated for selected schedule type |
| scheduleTimezone | string | IANA timezone captured at creation |
| minimumIntervalSeconds | derived/runtime policy | Effective interval cannot be less than current admin minimum |
| nextRunAt | nullable timestamp | UTC; null when paused or trigger-only |
| status | enum | active, paused, deleted |
| pauseReason | nullable enum | user, repeated_failures, creator_access_lost, account_disabled, policy |
| consecutiveFailures | integer | Reset on successful run; pause at five |
| lastRunAt | nullable timestamp | UTC |
| lastResult | nullable enum | succeeded, unchanged, failed, skipped_budget, rejected_policy |
| lastBytes | integer | Actual bytes for latest run |
| contentSha256 | nullable fixed string | Digest of last successfully published file bytes |
| triggerTokenHash | nullable fixed string | Hash of random capability; indexed for endpoint lookup |\n| encryptedTriggerToken | nullable text | Encrypted copy for authorized trigger URL display in feed details |
| encryptedSigningSecret | nullable text | Encrypted; only returned once when configured/rotated |
| createdAt, updatedAt | timestamp | UTC |
| deletedAt | nullable timestamp | Soft-delete only if required to retain run/audit references |

Relationships: folder feed has many FeedRun records and zero/one current File node. Creator and current responsible person are separate because creator identity persists after takeover.

Validation: uniqueness on active feed file association; at most one active run lease per feed; feeds cannot target group-folder or external-storage mounts. Editing a feed preserves credentials when credential fields are omitted; explicit clear removes them. Display name may be edited independently of file name.

State transitions: active to paused for user action, fifth consecutive failure, creator access loss, account disable, or policy; paused to active only by an eligible folder member, who becomes responsible after lifecycle pauses. Deletion prevents future execution and removes the associated feed when its target file is deleted.

## FeedRun

One initial, scheduled, manual, or external-trigger attempt.

| Field | Type | Rules |
|---|---|---|
| id | integer/opaque ID | Primary key |
| feedId | feed ID | Parent feed |
| kind | enum | initial, scheduled, manual, trigger |
| actorUserId | nullable user ID | Null for scheduled/trigger callers without an account |
| callerAddress | nullable network address | Required for trigger audit data; stored only as needed for audit retention |
| overrideUrl | nullable text | Request-scoped only; do not copy to Feed.sourceUrl |
| overrideName | nullable string | Request-scoped only; do not change the saved target name |
| status | enum | queued, running, succeeded, unchanged, failed, skipped_budget, rejected_policy, cancelled |
| startedAt, completedAt | nullable timestamp | UTC |
| transferredBytes | integer | Actual network bytes, including failed attempts |
| contentSha256 | nullable fixed string | Digest received for this attempt |
| changed | nullable boolean | True only when a newly published digest differs |
| errorCode | nullable enum | Safe stable category |

Validation: one active run per feed; worker verifies feed is active and policy/access still permits the run. Overrides are validated independently and are never persisted into feed configuration.

## DailyTransferUsage

Aggregated transfer accounting per user and instance-local calendar date.

| Field | Type | Rules |
|---|---|---|
| userId | user ID | Import requester or feed responsible user at run start |
| localDate | date | Instance timezone date at run start |
| bytesTransferred | integer | Actual bytes, including failed runs |
| reservedBytes | integer | Optional known-length reservations; released on completion/failure |
| updatedAt | timestamp | UTC |

Key: userId plus localDate. Zero administrator daily limit means unlimited. A failed or rejected stream still contributes bytes actually received.

## OptInUsageAggregate

Daily feature-level aggregates collected only when usageMetricsEnabled is true. Do not persist raw URLs, user IDs, folder IDs, file names, or source credentials in this table.

| Field | Type | Rules |
|---|---|---|
| localDate | date | Instance timezone date |
| metric | enum | link_import, feed_schedule, daily_run_count, run_size, unchanged_run, repeat_large_upload |
| dimension | nullable string | Schedule type only for feed_schedule |
| count | integer | Count for the metric and date |
| byteHistogram | nullable serialized bounded buckets | Used to calculate median run size without retaining per-run identity |
| updatedAt | timestamp | UTC |

Key: localDate, metric, and dimension. For repeat_large_upload, increment only when a same-name file over 50 MiB is imported into the same folder within 48 hours; retain no file or folder identifier in the aggregate.

## AdministratorPolicy

Typed instance-wide settings stored through the Files app configuration mechanism.

| Field | Type | Rules |
|---|---|---|
| enabled | boolean | Master switch; default true |
| feedsEnabled | boolean | Feed switch; default true |
| allowedInternalHosts | list of exact hosts/domain patterns | Default empty; wildcard matches a subdomain only at a label boundary |
| maxFileBytes | integer | Default 2 GiB; 1 MiB through 50 GiB |
| dailyBytesPerPerson | integer | Default 10 GiB; zero means unlimited |
| minFeedIntervalSeconds | integer | Default one hour; one hour through one week |
| usageMetricsEnabled | boolean | Explicit opt-in for local aggregate collection; default false |

Admin setting mutations are audited. Policy updates apply to queued work at execution time.

## Supporting records and invariants

- Trigger replay nonce: hashed nonce and feed ID with expiry; unique per feed and signature window.
- Trigger rate window: atomic count keyed by feed and minute/window; reject call 31 and later within the rolling minute.
- Run lease: feed ID, run ID, lease expiry, and fencing/version token to serialize workers and prevent stale publishers.
- File deletion listener removes its feed; folder rename/move does not alter its node ID association.
- Account lifecycle handling applies to the current responsible user (initially the creator): losing upload access or account disable pauses the feed; account deletion transfers responsibility to an active folder owner, otherwise leaves the feed paused for takeover.
