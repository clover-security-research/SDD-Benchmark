# Data Model: Inbound Webhook Triggers

This model is implemented in Jenkins core. Job configuration is the source of truth for hooks; the controller registry and in-memory delivery indexes are derived/runtime indexes. See [the HTTP contract](contracts/webhook-http.md) for the public request and response shape.

## Hook

One configured receiver attached to a buildable Jenkins job.

| Field | Type | Required | Rules |
|---|---|---:|---|
| `id` | string | yes | Random globally unique identifier with at least 128 bits of entropy; used in `/webhook/{id}/`; regenerated when a job is copied. |
| `name` | string | yes | Non-empty, trimmed, unique within its job. |
| `provider` | enum | yes | `github`, `gitlab`, `bitbucket-cloud`, or `generic`. |
| `secret` | Jenkins `Secret` | yes | High-entropy generated value, except GitLab may use an owner-supplied value; encrypted in job configuration and omitted from API/CLI exports. |
| `ownerUserId` | string | yes | Jenkins user ID whose authority is used for queued builds; changed only by explicit ownership transfer. |
| `events` | list of string | yes | One or more provider events; Generic accepts free-text event names; Generic's absent event defaults to `trigger`. |
| `referencePattern` | string | no | Optional glob checked against the provider/event-specific reference. |
| `parameterMappings` | list of mapping | yes | JSON path to Jenkins parameter name; defaults include branch, revision and sender when available. Generic defaults use `$.ref` and `$.callback_url`. |
| `additionalJobNames` | list of string | no | Full Jenkins item names; each is resolved and authorized independently for each delivery. |
| `callbackUrl` | URI string | no | Default result destination; HTTP(S) only, no URI user-info, and subject to administrator host restrictions when configured. |
| `enabled` | boolean | yes | Defaults to `true`; a disabled hook records authenticated requests as disabled without scheduling builds. |
| `historyLimit` | integer | yes | Effective per-hook retention; defaults to global setting (500); positive and bounded by administrator policy. |
| `changeHistory` | list of HookChange | yes | Creation, edits with changed field names, secret regeneration, and ownership transfer; must not include old or new secret values. |

**Relationships**: One `Job` has zero to 20 hooks. Each hook has zero or more deliveries. Hook ID is indexed by the controller registry to its owning job and hook. Job copy assigns new IDs to copied hooks; job rename updates registry entries; hook or job deletion removes registry entries and associated retained deliveries.

**Validation**:

- Reject creation of a 21st hook, duplicate hook names within a job, duplicate IDs, blank event selections, malformed mappings, and invalid callback URIs.
- Check `Item.CONFIGURE` for create/edit/enable/disable/delete/secret regeneration/ownership transfer.
- Secret cleartext is returned only by the create response and never from a subsequent read/list operation.
- Each target name must resolve to a buildable job at processing time; missing or unauthorized targets are recorded without preventing authorized targets from starting.
- The hook owner is resolved afresh for each processing attempt; missing identities never become `SYSTEM`.

### HookChange

Each retained change-history entry contains `changedAt` (UTC instant), `actorUserId` (Jenkins user ID), `operation` (`created`, `edited`, `secret-regenerated`, or `ownership-transferred`), and `changedFields` (field names only). For an ownership transfer, `changedFields` includes `ownerUserId`; the old/new secret values are never retained in this audit record. Deletion removes the hook and its history, so it does not leave a hook-level change entry.

## Delivery

One recorded receipt, replay, rejected request, or provider retry for a hook.

| Field | Type | Required | Rules |
|---|---|---:|---|
| `recordId` | string | yes | Jenkins-generated unique ID for this history row. Every receipt, duplicate, and redelivery gets a distinct value. |
| `deliveryId` | string | yes | Provider delivery ID when supplied, otherwise Jenkins-generated; redelivery always receives a new ID. |
| `hookId` | string | yes | Hook that received or originated the replay. |
| `receivedAt` | instant | yes | Controller receipt time in UTC. |
| `sourceAddress` | string | no | Source address observed by Jenkins; presented as recorded metadata, not an authentication claim. |
| `requestHeaders` | map of string to string | yes | Captured headers with signature/token/authentication fields redacted before display/export. |
| `queryParameters` | map of string to string list | yes | Decoded query values; build parameter projection uses the last value when a key occurs multiple times. |
| `requestBody` | bytes | yes | Raw bounded body retained for debugging and authenticated redelivery; maximum 5 MB. |
| `event` | string | no | Provider-specific event name or Generic `event`; missing Generic value is `trigger`. |
| `reference` | string | no | Extracted branch/ref value used for filtering and default parameter mapping. |
| `status` | enum | yes | Processing lifecycle: `pending`, `processing`, or `complete`; callback lifecycle is tracked separately. |
| `outcome` | enum | no | Final delivery outcome: `triggered`, `filtered`, `duplicate`, `disabled`, `rejected`, or `failed`; pending records have no final outcome. |
| `reason` | string | no | Safe diagnostic for filter, authentication, parse, target, queue, or processing outcome; never includes secret values. |
| `mappedParameters` | map of string to string | yes | Resolved mappings after query override; unresolved JSON paths are omitted and values are truncated to 4 KB. |
| `targetResults` | list of Build result | yes | Primary and additional job start results, including per-target authorization or lookup failure. |
| `callback` | Callback outcome | no | Destination reference, state, timing, attempts, final response status and up to 4 KB response text. UI/API must redact sensitive URL components. |
| `redeliveryOf` | string | no | `recordId` of the authenticated historical delivery being replayed. |
| `redeliveredBy` | string | no | Jenkins user ID that initiated redelivery, retained for audit. |
| `processingStartedAt` | instant | no | Set when a worker claims the record. |
| `completedAt` | instant | no | Set when filtering/build selection finishes; callback can remain pending independently. |

**Relationships**: A delivery belongs to one hook. A delivery may reference one original delivery through `redeliveryOf`, and it may have many `Build result` records. Provider duplicate detection uses `(hookId, deliveryId)` among retained original receipts. The separate `recordId` allows each duplicate attempt to remain visible.

**State transitions**:

```text
pending -> processing -> complete
                 |          |
                 |          +-- outcome: triggered | filtered | disabled | duplicate | rejected | failed
                 +-- retry/recovery to pending when interrupted before durable completion

callback: not-configured -> not-required
        or pending -> succeeded | failed
```

For a callback, `pending` persists across retries and controller restarts; `succeeded` or terminal `failed` records attempts, latency, response status, and bounded response text. A callback failure does not overwrite build results or the delivery's build outcome.

**Validation and durability**:

- Read no more than 5 MB for a request; oversized requests cannot trigger a build.
- Authenticate before parsing or replay eligibility. Redelivery skips the secret check only because it is created from a previously authenticated retained record and requires `Item.READ`.
- Persist a receipt before returning an acknowledgement. Keep an atomic per-record representation under the owning job root and prune oldest retained records to the effective hook history limit.
- Redact known credential headers (`Authorization`, GitHub/Bitbucket signature headers, GitLab token/signature headers, and Generic signature header) from rendered/API history.
- Deduplicate authenticated provider retries only while the source `deliveryId` remains in retained history. Unauthenticated records do not reserve IDs. Redelivery has a fresh `deliveryId` and is never treated as a provider duplicate.

## Build Result

One job selected for execution by a delivery.

| Field | Type | Required | Rules |
|---|---|---:|---|
| `jobFullName` | string | yes | Full Jenkins item name selected for the delivery. |
| `state` | enum | yes | `denied`, `missing`, `queued`, `started`, or `completed`. |
| `queueItemId` | string | no | Jenkins queue identity if scheduled. |
| `buildNumber` | integer | no | Set after the run starts. |
| `result` | enum | no | Jenkins run result once complete. |
| `url` | string | no | Relative Jenkins run URL for UI/API; absolute URL can be constructed for callbacks. |
| `reason` | string | no | Safe per-target failure detail; for denied/missing targets, no build is queued. |
| `startedAt` | instant | no | Time first build starts. |
| `completedAt` | instant | no | Run completion time. |

Build results are correlated using a serializable webhook cause containing hook ID, delivery record ID, and delivery ID. A `RunListener` updates completion state and finalizes the callback when all queued targets have reached a terminal state.

## Callback Outcome

| Field | Type | Required | Rules |
|---|---|---:|---|
| `destination` | URI string | yes when selected | Delivery `callback_url` mapping/query takes precedence over the hook default; HTTP(S), no user-info, optional admin host allow-list. |
| `state` | enum | yes | `pending`, `succeeded`, `failed`, or `not-required`. |
| `attemptCount` | integer | yes | One initial attempt plus at most three retries. |
| `httpStatus` | integer | no | Final response status when available. |
| `latencyMillis` | integer | no | Elapsed time for the final attempt and total callback duration. |
| `responseText` | string | no | Up to 4 KB from final response, safely encoded and redacted for display. |
| `lastAttemptAt` | instant | no | Last attempt time. |
| `failureReason` | string | no | Connection/timeout/server failure summary without credentials. |

The callback payload contains hook ID, delivery ID, overall delivery/build outcome, and each scheduled build's job, number, result, and URL. If no build was scheduled, it reports the final filtered/disabled/failed outcome without waiting for a run.

## Webhook Global Configuration

| Field | Type | Required | Rules |
|---|---|---:|---|
| `enabled` | boolean | yes | Instance-wide enable switch; default enabled. |
| `hidden` | boolean | yes | Hides job configuration/action affordances when disabled by an administrator. |
| `workerCount` | integer | yes | Positive bounded size for the delivery worker pool. |
| `defaultHistoryLimit` | integer | yes | Defaults to 500 retained records per hook. |
| `callbackTimeoutSeconds` | integer | yes | Positive; defaults to 10 seconds per attempt. |
| `callbackAllowedHosts` | list of host patterns | no | Optional outbound destination allow-list, applied to delivery destinations and every redirect. |

Only users with global configuration permission may update these values. Operational measures include delivery counts by final outcome, acknowledgement latency summary, worker queue depth, time-to-build-start summary, and callback success/failure counts.
