# Data Model: Inbound Webhook Triggers

**Feature**: `001-inbound-webhook-triggers` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

All classes live in package `jenkins.webhooks` (core). Persistence uses XStream (`Items.XSTREAM2` for job
configuration, `XmlFile` for delivery records). Field names below are the XStream element names.

---

## 1. WebhooksJobProperty (`JobProperty<Job<?, ?>>`)

Container of a job's hooks, stored in the job's `config.xml` under `<properties>`.

| Field | Type | Notes |
|---|---|---|
| `hooks` | `CopyOnWriteList<Hook>` | 0–20 entries (FR-002). Order = creation order. |

Rules:
- Present only when the job has ≥ 1 hook (removed when the last hook is deleted) so jobs without hooks keep an
  unchanged `config.xml`.
- `reconfigure(...)` returns `this` (job configure form never touches hooks).
- `setOwner(job)` while `Items.currentlyUpdatingByXml()` runs the seal/ownership rules (research R11) and the
  20-hook and 50-also-start limits; also-start permission failures abort the submission.
- `getJobActions(job)` returns nothing; actions come from `WebhooksActionFactory`.

## 2. Hook

| Field | Type | Validation / default |
|---|---|---|
| `id` | `String` | 27-char base64url random, immutable, unique instance-wide (registry). |
| `name` | `String` | Required, 1–100 chars, unique per job (case-insensitive). |
| `preset` | `HookPreset` | `GITHUB`, `GITLAB`, `BITBUCKET_CLOUD`, `GENERIC`. |
| `secret` | `hudson.util.Secret` | Required. Generated 64 hex chars; GitLab may paste ≥ 16 chars. |
| `events` | `List<String>` | Forge presets: subset of preset's known events, ≥ 1. Generic: free text, empty = all. |
| `refPattern` | `String` | Optional glob (R13). Blank = match all. |
| `mappings` | `List<ParameterMapping>` | ≤ 100 rows; parameter names unique. Preset defaults pre-filled. |
| `alsoStart` | `List<String>` | Job full names, ≤ 50 (FR-003), duplicates removed on save. |
| `callbackUrl` | `String` | Optional absolute http/https URL. |
| `allowedCallbackPrefixes` | `List<String>` | Absolute http/https URL prefixes. If empty and `callbackUrl` set → effective default `scheme://host[:port]/` of `callbackUrl` (FR-030). |
| `enabled` | `boolean` | Default `true` (copied hooks: `false`). |
| `owner` | `String` | User ID. |
| `created` | `HookAudit` | `{time, userId}` |
| `lastEdited` | `HookAudit` | `{time, userId}` |
| `history` | `List<HookHistoryEntry>` | Append-only; capped at 200 entries (oldest dropped). |
| `seal` | `String` | Base64 HMAC (R11). Not shown anywhere. |
| `ownerWarning` | `String` (transient-computed) | e.g. "owner `x` no longer exists" / "owner lacks Item/Build"; drives **Take ownership** warning (US6-4). |

Field classes:
- **Ownership-relevant** (FR-007): `preset`, `secret`, `events`, `refPattern`, `mappings`, `alsoStart`,
  `callbackUrl`, `allowedCallbackPrefixes`.
- **Neutral**: `name`, `enabled`.

Never exported: `secret`, `seal`.

### ParameterMapping

| Field | Type | Validation |
|---|---|---|
| `parameter` | `String` | Matches `[A-Za-z_][A-Za-z0-9_.-]*`; `callback_url` is the reserved target (FR-022). |
| `path` | `String` | Parsed by `PayloadPath` on save (`$`, `.name`, `[n]`, `['name']`). |

Preset defaults (FR-021, FR-022):

| Preset | `BRANCH` | `GIT_SHA` | `SENDER` | `callback_url` | Ref source (FR-020) |
|---|---|---|---|---|---|
| GitHub | `$.ref` | `$.after` (push) | `$.sender.login` | — | `$.ref` |
| GitLab | `$.ref` | `$.checkout_sha` | `$.user_username` | — | `$.object_attributes.target_branch`, fallback `$.ref` |
| Bitbucket Cloud | `$.push.changes[0].new.name` | `$.push.changes[0].new.target.hash` | `$.actor.nickname` | — | `$.push.changes[0].new.name` |
| Generic | `$.ref` | `$.sha` | `$.sender` | `$.callback_url` | `$.ref` |

(US2 example `GIT_SHA ← $.head_commit.id` is a user edit; defaults are editable.)

### HookHistoryEntry

| Field | Type | Notes |
|---|---|---|
| `time` | `long` | epoch ms |
| `userId` | `String` | acting user (`SYSTEM` for startup configuration) |
| `kind` | enum `CREATED`, `EDITED`, `SECRET_REGENERATED`, `OWNERSHIP_TAKEN`, `OWNERSHIP_MOVED`, `ENABLED`, `DISABLED`, `RENAMED`, `DISABLED_BY_SUBMISSION` | |
| `fields` | `List<String>` | changed field names for `EDITED` |
| `previousOwner` | `String` | for ownership changes |

### HookPreset (enum, strategy)

Per preset: `eventHeader`, `deliveryIdHeader`, `signatureHeader` + scheme, `knownEvents`, `refPaths`,
`defaultMappings`, `appliesQueryString` (Generic only), `redactedHeaders`.

| Preset | Event source | Delivery ID header | Proof |
|---|---|---|---|
| GitHub | `X-GitHub-Event` | `X-GitHub-Delivery` | `X-Hub-Signature-256: sha256=<hex HMAC(body)>` |
| GitLab | `X-Gitlab-Event` | `X-Gitlab-Event-UUID` | `X-Gitlab-Token: <secret>` |
| Bitbucket Cloud | `X-Event-Key` | `X-Request-UUID` | `X-Hub-Signature: sha256=<hex HMAC(body)>` |
| Generic | body `$.event`, default `trigger` | `X-Jenkins-Delivery` | `X-Jenkins-Signature: sha256=<hex HMAC(query + "\n" + body)>` |

## 3. Delivery

Stored as `<jobRootDir>/webhooks/<hookId>/deliveries/<seq>.xml` (+ `<seq>.body.gz`), or under `rejected/`
without body.

| Field | Type | Notes |
|---|---|---|
| `seq` | `long` | Per-hook sequence; URL segment. |
| `id` | `String` | Provider delivery ID, generated UUID if absent (FR-016), or `<original>-r<n>` for redeliveries. Max 200 chars; longer IDs are truncated and hashed suffix appended. |
| `hookId` | `String` | |
| `hookName` | `String` | Name at receipt time. |
| `receivedAt` | `long` | epoch ms |
| `sourceAddress` | `String` | `req.getRemoteAddr()` |
| `method` | `String` | Always `POST`. |
| `headers` | `List<HeaderEntry{name, value}>` | Redacted (FR-035): `X-Gitlab-Token`, `Authorization`, `Cookie`, `Proxy-Authorization` → `[redacted]`; signature headers (`X-Hub-Signature-256`, `X-Hub-Signature`, `X-Jenkins-Signature`) → `[signature valid]` / `[signature invalid]`. |
| `queryString` | `String` | Raw, as received. |
| `bodySize` | `long` | bytes |
| `bodyStored` | `boolean` | false for rejected/oversized |
| `contentType` | `String` | |
| `event` | `String` | Nullable (forge delivery without header). |
| `ref` | `String` | Extracted ref, nullable. |
| `fingerprint` | `String` | SHA-256 hex of preset id + signed material (R8). Absent for rejected. |
| `outcome` | `DeliveryOutcome` | See state machine. |
| `reason` | `String` | Human-readable, localized at render time from a `reasonKey` + args. Stored as `reasonKey` + `reasonArgs`. |
| `mappedParameters` | `List<MappedValue{name, value, status}>` | `status` ∈ `OK`, `NOT_FOUND`, `TRUNCATED`, `FROM_QUERY`. |
| `queryIgnored` | `boolean` | Forge presets with a non-empty query string (US7-3). |
| `jobs` | `List<JobStart>` | Per target job. |
| `callback` | `CallbackRecord` | Nullable. |
| `callbackNote` | `String` | e.g. "callback URL not allowed by hook configuration". |
| `originalSeq` / `originalId` | `long` / `String` | Redeliveries only. |
| `redeliveredBy` | `String` | User ID for redeliveries. |
| `redeliveryCount` | `int` | On the original: number of redeliveries made (for `-r<n>`). |
| `actingUser` | `String` | Hook owner (or redelivering user) used for the start. |

### JobStart

| Field | Type | Notes |
|---|---|---|
| `jobFullName` | `String` | |
| `status` | enum `STARTED`, `SKIPPED` | |
| `note` | `String` | `SKIPPED` → always "not started: job not found or not permitted" (FR-026) or "not started: job is not buildable". |
| `queueId` | `long` | |
| `buildNumber` | `Integer` | Filled when the build starts. |
| `result` | `String` | Filled when finished; `ABORTED` for cancelled-in-queue. |
| `parameters` | `List<NameValue>` | Parameters actually passed (FR-035). |

### CallbackRecord (FR-033)

| Field | Type |
|---|---|
| `url` | `String` |
| `state` | enum `PENDING`, `SENT`, `FAILED`, `REFUSED` |
| `statusCode` | `Integer` |
| `latencyMs` | `Long` |
| `attempts` | `int` |
| `responseExcerpt` | `String` (≤ 4 KB) |
| `error` | `String` (e.g. "redirect to disallowed URL", "destination address not allowed", "connection refused") |
| `sentAt` | `Long` |

### DeliveryOutcome state machine

```text
                 ┌──────────── auth fails ─────────────► rejected (403, stored without body in rejected/)
 request ──► (size ok? hook found?) 
                 │ auth ok
                 ├─ hook disabled ─────────────────────► disabled   (202)
                 ├─ same id / fingerprint (non-rejected)► duplicate  (202)
                 ├─ queue full ────────────────────────► failed "controller busy" (503)
                 └─ enqueued ──► received (202) ──┬─► filtered   (event / ref / no event type)
                                                  ├─► failed     (invalid JSON, owner missing/not permitted, error)
                                                  ├─► triggered  (≥ 0 jobs started; per-job notes)
                                                  └─► interrupted (still `received` at startup)
 redeliver (Item/Build) ──► received ──► (same as above, no auth/duplicate checks)
```

Oversized body (> 5 MB) → `413`, stored as `rejected` ("body too large") without body — only after hook lookup
succeeds (unknown hook → `404`, nothing recorded). Transitions are one-way; `triggered` deliveries additionally
evolve their `jobs[*]` and `callback` sub-records.

Redeliver is offered when `outcome != rejected` (US8-4).

## 4. DeliveryLog (per hook, runtime + `state.xml`)

| Field | Type | Notes |
|---|---|---|
| `nextSeq` | `long` | persisted in `webhooks/<hookId>/state.xml` |
| index | `LinkedHashMap<Long, IndexEntry{id, fingerprint, outcome}>` | in memory, lazy load |
| `byId`, `byFingerprint` | `Map<String, Long>` | non-rejected only |
| `lock` | `ReentrantLock` | duplicate check + record atomic (FR-025) |

Pruning keeps the newest `historySize` accepted and `rejectedHistorySize` rejected deliveries; pending callbacks
are not pruned until sent.

## 5. WebhookCause (`hudson.model.Cause`)

| Field | Type |
|---|---|
| `hookId`, `hookName`, `deliveryId`, `sourceAddress`, `jobFullName` | `String` |
| `deliverySeq` | `long` |

`getShortDescription()`: "Started by webhook {hookName} (delivery {deliveryId}) from {sourceAddress}".
For redeliveries: "Started by webhook {hookName} (redelivery {deliveryId} by {user})".

## 6. WebhookAuthorizationAction (`InvisibleAction`, queue-only)

| Field | Type |
|---|---|
| `userId` | `String` |

Consumed by `WebhookQueueItemAuthenticatorProvider` (R10). `shouldSchedule` compares `userId` so items for
different identities are not merged.

## 7. WebhookGlobalConfiguration (`GlobalConfiguration`, `@Symbol("webhooks")`)

| Field | Default | Range |
|---|---|---|
| `workerCount` | 4 | 1–64 |
| `historySize` | 500 | 10–10,000 |
| `rejectedHistorySize` | 100 | 10–10,000 |
| `callbackTimeoutSeconds` | 10 | 1–120 |
| `allowPrivateCallbackDestinations` | false | — |

Persisted in `$JENKINS_HOME/jenkins.webhooks.WebhookGlobalConfiguration.xml`.

## 8. HookRegistry (runtime only)

`ConcurrentHashMap<String hookId, String jobFullName>`; rebuilt at startup; ID collisions detected on
load/submission (R11).

## Relationships

```text
Job 1 ── 0..1 WebhooksJobProperty 1 ── 0..20 Hook 1 ── 0..* HookHistoryEntry
Hook 1 ── 0..* Delivery (accepted, ≤ historySize) + 0..* Delivery (rejected, ≤ rejectedHistorySize)
Delivery 1 ── 0..51 JobStart ── 0..1 Run (via WebhookCause)
Delivery 1 ── 0..1 CallbackRecord
Delivery (redelivery) * ── 1 Delivery (original)
```
