# Data Model: Inbound Webhook Triggers

Hook configuration is owned by a Jenkins `Job` and serialized with that job's configuration. Delivery records and the delivery-ID index are stored separately under the job root so that bounded history updates do not rewrite hook configuration. Secret material is stored using Jenkins `Secret` handling; only a create/regenerate response may reveal a generated secret.

## Hook

One configured inbound endpoint belonging to exactly one job.

| Field | Type | Validation / behavior |
|---|---|---|
| `id` | opaque string | Generated from cryptographically secure random bytes; unique and unguessable; immutable after creation. Used for inbound route lookup. |
| `name` | string | Required, non-empty display name. |
| `provider` | enum | `GITHUB`, `GITLAB`, `BITBUCKET_CLOUD`, or `GENERIC`. |
| `secret` | Jenkins `Secret` | Required. Generated securely by default; one-time reveal on creation/regeneration. A GitLab hook may accept a user-supplied secret. Never included in listing/detail/export API responses. |
| `selectedEvents` | set of strings | At least one required. Generic values are owner-configured free text. |
| `refPattern` | optional string | Case-sensitive whole-string glob over the provider's extracted ref; `*` and `?` wildcards. |
| `parameterMappings` | ordered list of `ParameterMapping` | Target parameter names must be non-empty; each path uses the supported selector grammar below. Provider defaults can be edited. |
| `additionalTargets` | list of full job names | No empty names; own job is always an implicit target. Resolve at delivery time so deleted/moved targets are reported as failures rather than silently ignored. |
| `callbackUrl` | optional URI | Only HTTP(S); no malformed URI or embedded user-info. Per-request callback can override it according to the specified precedence. |
| `enabled` | boolean | Defaults to true. Disabled hooks still authenticate incoming requests and record valid deliveries as disabled. |
| `ownerId` | Jenkins user ID | Required. Does not change on ordinary edit; changes only via explicit ownership transfer. Current permission is checked for every target before scheduling. |
| `createdAt`, `createdBy` | timestamp, user ID | Immutable creation audit data. |
| `updatedAt`, `updatedBy` | timestamp, user ID | Updated on every successful configuration mutation. |
| `auditHistory` | ordered list of `HookAuditEntry` | Records creation, changed field names, secret regeneration, and explicit owner transfer. Secret values are never recorded. |

Validation: a job can contain at most 20 hooks; hook IDs are unique across the controller; event selection cannot be empty; mapping paths and target names are validated when saved. A hook's secret and identifier do not appear in `toString`, exported JSON, exception messages, or audit entries.

## ParameterMapping

| Field | Type | Validation / behavior |
|---|---|---|
| `parameterName` | string | Required build parameter name. |
| `jsonPath` | string | Restricted selector: `$`, named child property (`$.ref`), array index (`$.items[0]`), and quoted property (`$['ref name']` or `$["ref name"]`). No wildcard, filter, or recursive operators. |
| `source` | enum | `PROVIDER_DEFAULT` or `OWNER_DEFINED`; retained for UI provenance only. |

Missing paths, unsupported path syntax, nulls, and non-scalar values omit only that mapping and add a processing diagnostic. Scalar text values are truncated at 4 KB measured as UTF-8 bytes. Query-string parameters are applied after body mapping and replace same-named values. For each target, unknown parameter names are dropped; defined parameters are converted through the target's `ParameterDefinition` where applicable.

## Delivery

One inbound request, or one explicit redelivery of an earlier request. Each stored record has an internal `recordId`; `providerDeliveryId` is the external deduplication key and is not itself the record identity.

| Field | Type | Validation / behavior |
|---|---|---|
| `recordId` | opaque string | Unique for every stored record, including duplicates and redeliveries. |
| `hookId` | string | References the owning Hook. |
| `providerDeliveryId` | string | Provider-supplied ID when present; otherwise securely generated. Deduplication key scoped to hook and retained-history window. |
| `receivedAt` | timestamp | Time controller accepted/recorded the request. |
| `sourceAddress` | string | Best-effort remote address from the servlet request; do not trust forwarding headers unless configured by Jenkins infrastructure. |
| `headers` | ordered name/value collection | Captured for diagnosis; provider authentication header values are replaced with a fixed mask before persistence/rendering. |
| `queryParameters` | ordered map | Captured request query values; query values override mapped body parameters. |
| `body` | bounded bytes/text | At most 5 MB; JSON or decoded GitHub form payload. Retained for read-authorized diagnosis and redelivery. |
| `event` | optional string | Normalized provider event or configured Generic default (`trigger`). |
| `ref` | optional string | Provider-specific normalized ref used for matching. |
| `outcome` | enum | `RECEIVED`, `QUEUED`, `PROCESSING`, `TRIGGERED`, `FILTERED`, `DUPLICATE`, `DISABLED`, `REJECTED`, `PROCESSING_FAILED`, or `SCHEDULING_FAILED`. Terminal outcomes retain a human-readable reason. |
| `reason` | optional string | Safe explanation for rejected, filtered, duplicate, disabled, or failed processing. Must not contain secrets. |
| `mappedParameters` | ordered map | Effective mapping before per-target parameter filtering; values are scalar text capped at 4 KB measured as UTF-8 bytes. |
| `buildAttempts` | list of `BuildAttempt` | Per-target status and, when started, run identity/result/URL. |
| `callback` | optional `CallbackResult` | Result callback target, attempts, final response metadata, and completion state. |
| `sourceRecordId` | optional string | For redelivery, points to the record that was redelivered. |
| `redelivery` | boolean | True only for an explicit user redelivery. Redelivery has a fresh providerDeliveryId and does not use the source's deduplication key. |

### Delivery state transitions

```text
RECEIVED -> QUEUED -> PROCESSING -> TRIGGERED
                                  -> FILTERED
                                  -> SCHEDULING_FAILED
                                  -> PROCESSING_FAILED

RECEIVED -> DISABLED
RECEIVED -> REJECTED
RECEIVED -> DUPLICATE
```

`QUEUED` and `PROCESSING` are recoverable after restart; recovery re-enters processing without creating a second reservation for the same retained provider ID. A duplicate request creates its own record with `DUPLICATE` outcome and references the first record for that provider ID. If fan-out starts at least one target but fails to schedule another, the delivery is `TRIGGERED`; the failure remains visible on the affected `BuildAttempt`. If no target can be scheduled, it is `SCHEDULING_FAILED`.

Retention is per hook, defaults to 500 records, and removes the oldest records. Evicting a record also removes its provider ID from the deduplication index, matching the feature's stated deduplication guarantee.

## BuildAttempt (started build / target result)

One target job in a delivery's fan-out.

| Field | Type | Validation / behavior |
|---|---|---|
| `targetFullName` | string | Full Jenkins job name as configured. |
| `status` | enum | `SCHEDULE_FAILED`, `QUEUED`, `STARTED`, `COMPLETED`, or `RUN_FAILED`. |
| `reason` | optional string | Includes deleted/inaccessible job, revoked owner permission, unsupported parameter conversion, or queue refusal without leaking secret data. |
| `queueId` | optional string | Set if the queue accepted the task. |
| `runExternalizableId` | optional string | Stable Jenkins run identity persisted for restart-safe completion tracking. |
| `buildNumber` | optional integer | Set when a run has started. |
| `buildUrl` | optional string | Jenkins-relative run URL. |
| `result` | optional string | Jenkins build result once the run is complete. |

Each target is independently resolved and scheduled. One failure does not prevent attempts for other configured targets. A `RunListener` updates persisted status and contributes to delivery completion.

## CallbackResult

One logical result notification for a delivery that started one or more builds.

| Field | Type | Validation / behavior |
|---|---|---|
| `url` | URI | Selected from request query, mapped body value, then Hook default; HTTP(S) only. |
| `overallResult` | string | Aggregate Jenkins outcome after all started builds finish. |
| `attemptCount` | integer | One initial attempt plus up to three retries. |
| `lastHttpStatus` | optional integer | Final HTTP status, if a response was received. |
| `latencyMillis` | optional integer | Final attempt latency. |
| `responseText` | optional string | First 4 KB only. |
| `state` | enum | `PENDING`, `SUCCEEDED`, or `FAILED`. |
| `completedAt` | optional timestamp | Time final callback attempt completed. |

Callback payload contains hook identity/name, delivery ID, each started build's job/number/result/URL, and the overall result. No callback is sent if no build started. Response text is capped at 4 KB measured as UTF-8 bytes.

## InstanceWebhookSettings

One controller-wide settings object persisted through Jenkins `GlobalConfiguration`.

| Field | Type | Validation / behavior |
|---|---|---|
| `enabled` | boolean | Defaults to true; when false, inbound webhook functionality is disabled instance-wide. |
| `dispatcherWorkerCount` | positive integer | Bounded worker count for delivery processing and callback network work. |
| `perHookHistoryLimit` | positive integer | Defaults to 500; maximum retained delivery records per hook. Applying a lower value evicts each hook's oldest records and deduplication IDs. |
| `callbackTimeoutSeconds` | positive integer | Defaults to 10 seconds per attempt. |

The proxy setting remains Jenkins' existing global `ProxyConfiguration`; webhook settings do not duplicate it.

## HookAuditEntry

| Field | Type | Validation / behavior |
|---|---|---|
| `timestamp` | timestamp | When the edit was saved. |
| `actorId` | Jenkins user ID | Authenticated actor performing the mutation. |
| `action` | enum | `CREATED`, `FIELDS_CHANGED`, `SECRET_REGENERATED`, or `OWNER_TRANSFERRED`. |
| `changedFields` | list of field names | Present for field edits; never includes before/after secret data. |
| `previousOwnerId`, `newOwnerId` | optional user IDs | Present only for an ownership transfer. |

Audit entries are visible to job readers and are retained with the hook definition. Deleting a hook removes its hook-local audit/history with it, subject to the job's normal configuration deletion behavior.
