# Data Model: Inbound Webhook Triggers

**Feature**: `001-inbound-webhook-triggers` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All classes live in package `jenkins.webhooks` (module `core`). Persistence uses XStream through `XmlFile`, as everywhere else in core. Field names below are the serialized XML element names.

---

## 1. `WebhooksJobProperty` (extends `JobProperty<Job<?, ?>>`)

Container stored in the job's `config.xml` (research R3).

| Field | Type | Notes |
|---|---|---|
| `hooks` | `CopyOnWriteList<Webhook>` | 0..20 entries (FR-002). Order = display order. |

Validation:
- At most 20 hooks. Adding a 21st is refused with "A job can have at most 20 webhooks".
- Hook IDs are unique within the job and across the instance (enforced by `WebhookRegistry`, R4).

Behaviour:
- `reconfigure(req, form)` returns `this`, so the property survives the regular Configure form.
- `setOwner(job)` runs XML reconciliation when `Items.currentlyUpdatingByXml()` (R4).
- The property is dropped from `config.xml` when the list becomes empty (`Job.removeProperty`).

---

## 2. `Webhook` (one hook)

| Field | Type | Required | Validation / Notes |
|---|---|---|---|
| `id` | `String` | yes | 32 lowercase hex chars, generated (`SecureRandom`). Immutable except for copy/collision regeneration (R4). |
| `name` | `String` | yes | 1–100 chars, unique per job (case-insensitive), trimmed. |
| `preset` | `WebhookPreset` enum | yes | `GITHUB`, `GITLAB`, `BITBUCKET_CLOUD`, `GENERIC`. Immutable after creation (changing the preset changes the signature scheme, so the user creates a new hook). |
| `secret` | `hudson.util.Secret` | yes | Generated: 32 random bytes, Base64URL (43 chars). GitLab may be user-entered: 8–256 printable chars. Never rendered (FR-005). |
| `events` | `List<String>` | yes (≥1) | For non-Generic presets, each value must be in `preset.knownEvents()`. Generic: free text, 1–100 chars each, max 50. |
| `refPattern` | `String` | no | Ant-style glob (R10), max 500 chars; empty = no ref filter. |
| `mappings` | `List<ParameterMapping>` | no | Max 50 rows. Pre-filled from `preset.defaultMappings()`. |
| `allowedUrlParameters` | `List<String>` | no | Parameter names matching `[A-Za-z_][A-Za-z0-9_.-]{0,99}`, max 50. `callback_url` is allowed here only as the reserved callback source (never passed to builds). |
| `additionalJobs` | `List<String>` | no | Job full names, max 50 (FR-027). Must not include the hook's own job. Validated against the owner (FR-011). |
| `callbackUrl` | `String` | no | Absolute `http`/`https` URL, max 2,000 chars. |
| `allowedCallbackPrefixes` | `List<String>` | no | Each an absolute `http`/`https` URL prefix that includes at least scheme + host + `/` (for example `https://deploy.orbis.internal/api/requests/`). Max 20. A bare `https://` is rejected so a prefix can never be a wildcard. |
| `enabled` | `boolean` | yes | Default `true`, except for copied hooks (`false`). |
| `owner` | `String` (user ID) | yes | See FR-010, FR-012 and the state transitions below. |
| `createdBy` / `createdAt` | `String` / `long` (epoch ms) | yes | Set once. |
| `lastEditedBy` / `lastEditedAt` | `String` / `long` | no | Updated on every save. |
| `history` | `List<HookHistoryEntry>` | yes | Newest last. Capped at 200 entries (oldest dropped). |

Derived (not persisted): `getUrl()` = `Jenkins.getRootUrl() + "webhook/" + id + "/"`, and `getJob()` (the owning job).

**Guarded fields** (a change to any of them by a non-owner transfers ownership, FR-010): `events`, `refPattern`, `mappings`, `allowedUrlParameters`, `additionalJobs`, `callbackUrl`, `allowedCallbackPrefixes`, `enabled`. A `name` change alone does **not** transfer ownership, because the name only affects display. Changing the secret is a separate action (Regenerate) that requires Item/Configure but does not alter what builds start, so it does not transfer ownership either.

### 2a. `ParameterMapping`

| Field | Type | Validation |
|---|---|---|
| `parameter` | `String` | Name as above. Unique within the hook. |
| `path` | `String` | Parsed by `JsonPath` at save time. The grammar is `$` (`.name` \| `[n]` \| `['name']`)*. Max 500 chars. Invalid → form validation error. |

### 2b. `HookHistoryEntry`

| Field | Type | Notes |
|---|---|---|
| `type` | enum `CREATED`, `EDITED`, `SECRET_REGENERATED`, `OWNERSHIP_CHANGED`, `ENABLED`, `DISABLED`, `REGENERATED_ON_COPY` | |
| `user` | `String` | Acting user ID. |
| `timestamp` | `long` | |
| `changedFields` | `List<String>` | Field names only, never values (FR-008). |
| `previousOwner` / `newOwner` | `String` | For `OWNERSHIP_CHANGED`. Message: "ownership changed from A to B on edit" or "… by take ownership". |

### 2c. `WebhookPreset` (enum; behaviour, not persisted data)

| Preset | Signature header / form | Event source | Delivery ID header | Ref path |
|---|---|---|---|---|
| `GITHUB` | `X-Hub-Signature-256: sha256=<hex>` | `X-GitHub-Event` | `X-GitHub-Delivery` | `$.ref` |
| `GITLAB` | `X-Gitlab-Token: <secret>` | `X-Gitlab-Event` | `X-Gitlab-Event-UUID` | `$.object_attributes.target_branch` when event is `Merge Request Hook`, else `$.ref` |
| `BITBUCKET_CLOUD` | `X-Hub-Signature: sha256=<hex>` | `X-Event-Key` | `X-Request-UUID` | `$.push.changes[0].new.name` |
| `GENERIC` | `X-Jenkins-Signature: sha256=<hex>` | body `$.event`, default `trigger` | `X-Jenkins-Delivery` | `$.ref` |

Known events and default mappings: see research R17.

---

## 3. `DeliveryRecord` (persisted per delivery at `<job>/webhooks/<hookId>/deliveries/<seq>.xml`)

| Field | Type | Notes |
|---|---|---|
| `seq` | `long` | Per-hook sequence; file name. |
| `deliveryId` | `String` | `[A-Za-z0-9._-]{1,128}`, or `<orig>-r<n>` for redeliveries. Unique per hook within retained history. |
| `providerDeliveryId` | `String` | Only if the provider value was unusable (R9). Max 256 chars. |
| `hookId` | `String` | |
| `receivedAt` | `long` | |
| `acknowledgedAt` | `long` | For the acknowledgement-latency metric. |
| `sourceAddress` | `String` | `req.getRemoteAddr()`; for redeliveries, the redelivering request's address. |
| `method`, `contentType` | `String` | |
| `headers` | `List<HeaderEntry{name, value, redacted}>` | Redacted per FR-036 before storing. |
| `queryString` | `List<QueryEntry{name, value, redacted, disposition}>` | `disposition` ∈ `APPLIED`, `NOT_ALLOWED`, `RESERVED_CALLBACK`, `REDACTED`. |
| `bodyFile` | implicit `<seq>.body` | Raw bytes, ≤ 5 MB. Absent for rejected requests (which are not DeliveryRecords). |
| `signatureVerified` | `boolean` | `true` for every stored record (rejected requests use §4). Displayed as "signature check passed". |
| `event` | `String` | Extracted event, or null if not extractable. |
| `ref` | `String` | Extracted ref, or null. |
| `outcome` | `DeliveryOutcome` | See the state machine below. |
| `reason` | `String` | Human-readable, for example "event `issues` is not selected", "ref `refs/heads/feature/x` does not match `refs/heads/main`", "no ref in delivery", "body is not valid JSON: …". |
| `parameters` | `List<ParameterResolution>` | Per name: `source` (`BODY`, `QUERY`, `DEFAULT`), `value` (≤ 4 KB), `truncated`, `missing` (path found no value), `dropped` (per job: not defined / type not text / invalid value). |
| `targets` | `List<TargetJobResult>` | See §3a. |
| `callback` | `CallbackState` | See §3b. Null when no callback applies. |
| `originalDeliveryId` / `originalSeq` | `String` / `Long` | For `duplicate` and redeliveries. |
| `redeliveredBy` | `String` | User ID; set on redeliveries (runs as this identity, FR-009). |
| `runAs` | `String` | Identity used: the owner at processing time, or the redelivering user. |

### 3a. `TargetJobResult`

| Field | Type | Notes |
|---|---|---|
| `jobFullName` | `String` | Rendered only if the viewer can see the job (FR-028). Otherwise "a job you cannot access". |
| `primary` | `boolean` | `true` for the hook's own job. |
| `status` | enum `SCHEDULED`, `MERGED`, `STARTED`, `COMPLETED`, `CANCELLED`, `SKIPPED` | |
| `skipReason` | `String` | For example "owner `alice` lacks Build on `svc-ledger`", "job not found", "job is disabled", "owner does not exist or is disabled". |
| `queueId` | `long` | From `ScheduleResult.getItem().getId()`. |
| `buildNumber` | `Integer` | Set on `onStarted`. |
| `result` | `String` | `Result.toString()` when completed. `NOT_BUILT` when cancelled before start. |
| `droppedParameters` | `List<String>` | Names not defined by this job. |

### 3b. `CallbackState`

| Field | Type | Notes |
|---|---|---|
| `destination` | `String` | The resolved URL. |
| `destinationSource` | enum `DELIVERY`, `HOOK_CONFIG` | |
| `rejectedDeliveryUrl` | `String`? | Not stored verbatim, only as a flag plus the reason "callback URL not allowed" (to avoid persisting arbitrary attacker input). The host is shown. |
| `state` | enum `WAITING_FOR_BUILDS`, `PENDING`, `IN_PROGRESS`, `SUCCEEDED`, `FAILED`, `NOT_APPLICABLE` | |
| `attempts` | `List<CallbackAttempt{at, statusCode?, error?, latencyMs, responseExcerpt (≤ 4 KB), redirectTo?}>` | Max 4 (1 + 3 retries), plus redirect hops recorded within an attempt. |
| `payloadResult` | `String` | The overall result that was sent. |

### 3c. `DeliveryOutcome` state machine

```text
                     (signature ok, hook disabled) ──► DISABLED      [terminal, 202]
                     (signature ok, ID already seen) ─► DUPLICATE    [terminal, 202]
request ─► verify ──►(signature ok, claimed) ─► RECEIVED ──(worker)──► FILTERED   [terminal]
            │                                    │                 ├─► TRIGGERED  [≥1 build scheduled or merged]
            │                                    │                 └─► ERROR      [parse error, or 0 builds started]
            │                                    └──(restart while RECEIVED)──► INTERRUPTED [terminal]
            └─(bad/missing secret)─► RejectedRequestRecord (§4)  [403; not a DeliveryRecord]
```

- `TRIGGERED` and `ERROR` deliveries carry a `CallbackState` that progresses `WAITING_FOR_BUILDS → PENDING → IN_PROGRESS → SUCCEEDED | FAILED`. `ERROR` goes straight to `PENDING` with empty builds and result `NOT_BUILT` (FR-029). `FILTERED`, `DUPLICATE`, `DISABLED` and `INTERRUPTED` get `NOT_APPLICABLE`. An interrupted delivery started no tracked builds; if a build was scheduled just before the crash, its `WebhookTriggerAction` still points to the delivery and the result is recorded, but no callback is sent.
- A backlog-full (503) request never becomes a record: the claim is rolled back.
- Redeliver is allowed from any outcome except rejected (rejected requests are not DeliveryRecords) (FR-040).

### 3d. `DeliveryLog` (in-memory per hook; not a persisted entity)

- An index of `deliveryId → seq` plus `seq → (outcome, receivedAt)`, loaded lazily.
- `claim(id)`: atomic insert or report the duplicate. `release(id)`: rollback on 503.
- `prune(historySize)`: deletes the oldest terminal records and their bodies.

---

## 4. `RejectedRequestRecord` (persisted in `<job>/webhooks/<hookId>/rejected.xml`, ring buffer of 100)

| Field | Type | Notes |
|---|---|---|
| `at` | `long` | |
| `sourceAddress` | `String` | |
| `hookId` | `String` | |
| `presentedDeliveryId` | `String` | Escaped, truncated to 128 chars. |
| `reason` | `String` | "signature header missing", "signature does not match", "token query parameter is not accepted; sign the request" (US9-3), "unsupported content type". |

No headers, no body (FR-037).

---

## 5. `WebhookCause` (extends `hudson.model.Cause`; persisted in `build.xml`)

| Field | Type | Notes |
|---|---|---|
| `hookId`, `hookName` | `String` | |
| `deliveryId` | `String` | |
| `sourceAddress` | `String` | |
| `runAs` | `String` | User ID. |
| `redeliveredBy` | `String`? | |

`getShortDescription()`: "Started by webhook *name* (delivery *id*) from *addr*, running as *user*", or "…, redelivered by *user*" (FR-014). `equals`/`hashCode` cover hook and delivery, so `CauseAction` folds identical causes when the queue merges items.

## 6. `WebhookTriggerAction` (implements `InvisibleAction`, `FoldableAction`; persisted on queue item and run)

| Field | Type | Notes |
|---|---|---|
| `runAs` | `String` | Consumed by `WebhookQueueItemAuthenticator` (R5). |
| `deliveries` | `List<DeliveryRef{jobFullName, hookId, seq}>` | Grows when the queue folds another webhook request into the item. Used by the run and queue listeners to update records. |

When folding a request from a different identity, the existing item's `runAs` is kept. Both identities were checked for Build on this job, so no escalation results.

---

## 7. `WebhookGlobalConfiguration` (extends `GlobalConfiguration`; `$JENKINS_HOME/jenkins.webhooks.WebhookGlobalConfiguration.xml`)

| Field | Type | Default | Range |
|---|---|---|---|
| `workers` | `int` | 4 | 1–64 |
| `historySize` | `int` | 500 | 10–10,000 |
| `callbackTimeoutSeconds` | `int` | 10 | 1–120 |

Overall/Administer only (FR-045). `@Symbol("webhooks")` for JCasC.

## 8. `PendingDeliveries` journal (`$JENKINS_HOME/webhooks/pending.xml`)

| Field | Type | Notes |
|---|---|---|
| `entries` | `List<DeliveryRef{jobFullName, hookId, seq}>` | Added when a delivery reaches `TRIGGERED`/`ERROR` with a callback that applies. Removed when the callback is `SUCCEEDED`, `FAILED` or `NOT_APPLICABLE`. Job names are rewritten on `onLocationChanged`, and entries are removed on job or hook deletion. |

## 9. `WebhookRegistry` (in-memory)

`hookId → TrustedHookState{jobFullName, owner, guardedFingerprint (SHA-256 over canonical guarded fields)}`. Rebuilt at `JOBS_LOADED` and updated on every save path. It is used for endpoint routing (O(1) lookup) and XML reconciliation (R4).

---

## Relationships

```text
Job 1 ──── 0..1 WebhooksJobProperty 1 ──── 0..20 Webhook
Webhook 1 ──── 0..N HookHistoryEntry          (in config.xml)
Webhook 1 ──── 0..historySize DeliveryRecord   (in job dir; deleted with hook/job)
Webhook 1 ──── 0..100 RejectedRequestRecord    (in job dir)
DeliveryRecord 1 ──── 0..51 TargetJobResult ──► Run (via queueId/buildNumber)
Run / Queue.Item 1 ──── 0..1 WebhookTriggerAction ──► 1..N DeliveryRecord
Run 1 ──── 0..N WebhookCause (in CauseAction)
```
