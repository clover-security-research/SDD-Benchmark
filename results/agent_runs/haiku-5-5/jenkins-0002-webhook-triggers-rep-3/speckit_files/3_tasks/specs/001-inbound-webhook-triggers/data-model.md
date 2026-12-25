# Data Model: Inbound Webhook Triggers

**Feature**: `001-inbound-webhook-triggers` | **Date**: 2026-12-24
**Inputs**: [spec.md](spec.md) (Key Entities, FR-003 to FR-062), [research.md](research.md)

Java type names are given in `code`. Persisted forms are noted per entity.

---

## 1. WebhookJobProperty (persisted in the job's `config.xml`)

Attached to any buildable job as a `JobProperty` (research R3). Holds the job's hooks.

| Field | Type | Rules |
|---|---|---|
| `hooks` | `List<WebhookHook>` | 0 to 20 entries (FR-002). Adding a 21st is refused with a clear message (spec edge case). |

Persisted by the job's configuration like any other property, so copy, export and import carry it (FR-012).

---

## 2. WebhookHook (value stored inside WebhookJobProperty)

| Field | Type | Rules |
|---|---|---|
| `id` | `String` | Random 128-bit identifier, lowercase hex (32 characters). Unique across all jobs. Forms the URL path segment (FR-003). Never changes after creation. |
| `name` | `String` | Required, 1 to 100 characters, unique within the job. |
| `preset` | `WebhookPreset` enum | `GITHUB`, `GITLAB`, `BITBUCKET_CLOUD`, `GENERIC`. Fixed at creation (FR-003). |
| `secret` | `hudson.util.Secret` | Stored encrypted at rest (R3). Generated on creation (256-bit, base64url). GitLab may use an owner-supplied value of at least 16 characters (FR-006). Never displayed after creation (FR-004). |
| `ownerId` | `String` | User id of the owner. Changed only by Take ownership (FR-009). Must be set. |
| `events` | `List<String>` | Non-empty. For GitHub, GitLab, Bitbucket Cloud: a subset of the preset's known events (FR-023). For Generic: free text entries. |
| `refPattern` | `String` | Optional glob (R12). Empty matches every ref (FR-024). |
| `mappings` | `List<ParameterMapping>` | Preset defaults at creation: `BRANCH`, `GIT_SHA`, `SENDER` (FR-026). Names must be unique within the list. |
| `alsoStartJobs` | `List<String>` | Full job names. Each is resolved at delivery time (FR-038). |
| `callbackUrl` | `String` | Optional. If set, must be `http` or `https` (FR-042). |
| `enabled` | `boolean` | Default `true`. A disabled hook answers "accepted" and records outcome `disabled` (FR-018). |
| `audit` | `List<HookAuditEntry>` | Append-only history (FR-011). Never contains a secret value. |

**Validation rules**
- `name`, `events` (non-empty for presets other than Generic), `ownerId` are required on save.
- A `refPattern` with a path separator outside the glob syntax is accepted as literal text (the matcher is exact).
- A `callbackUrl` with any scheme other than `http` or `https` is refused on save. A callback URL taken from
  a delivery that fails this rule is not sent, and the delivery records the reason (spec edge case).

---

## 3. ParameterMapping (value inside WebhookHook)

| Field | Type | Rules |
|---|---|---|
| `parameter` | `String` | Build parameter name. Non-empty. |
| `path` | `String` | Path into the delivery body (R11): `$`, `.name`, `[n]`, `["quoted"]`. Must parse at save time. |

A reserved mapping named `callback_url` supplies the callback URL (FR-041). It is not sent as a parameter.

---

## 4. WebhookPreset (enum, code only)

| Value | Signature or token header | Event header | Delivery id header | Ref source | Default mappings |
|---|---|---|---|---|---|
| `GITHUB` | `X-Hub-Signature-256` (HMAC-SHA256) | `X-GitHub-Event` | `X-GitHub-Delivery` | body `ref` | `BRANCH`=`$.ref`, `GIT_SHA`=`$.after`, `SENDER`=`$.sender.login` |
| `GITLAB` | `X-Gitlab-Token` (secret as-is) | `X-Gitlab-Event` | `X-Gitlab-Event-UUID` | MR target branch, or push/tag `ref` | `BRANCH`, `GIT_SHA`, `SENDER` per GitLab payload fields |
| `BITBUCKET_CLOUD` | `X-Hub-Signature` (HMAC-SHA256) | `X-Event-Key` | `X-Request-UUID` | push change branch name | `BRANCH`, `GIT_SHA`, `SENDER` per Bitbucket payload fields |
| `GENERIC` | `X-Jenkins-Signature` with `sha256=` prefix (HMAC-SHA256) | body `event` (default `trigger`) | `X-Jenkins-Delivery` | body `ref` | none (user-defined) |

The `GITHUB` default for `SENDER` is `$.sender.login`; the other presets' field paths are taken from each
provider's documented payload and are fixed in code.

---

## 5. WebhookDelivery (persisted as one XML file per delivery)

Location: `<job root>/webhooks/<hookId>/deliveries/<storeId>.xml` (R16). `storeId` is a generated unique id.

| Field | Type | Rules |
|---|---|---|
| `storeId` | `String` | Generated. Used as the file name. |
| `senderDeliveryId` | `String` | The sender's id from the preset header (FR-017). If absent, a generated UUID is used. Used for duplicate detection. |
| `hookId` | `String` | The hook this delivery belongs to. |
| `receivedAt` | `long` (epoch ms) | Time of receipt (FR-060). |
| `stages` | `Map<String, Long>` | Time each stage completed: `received`, `filtered`, `mapped`, `started`, `completed` (FR-060). |
| `sourceAddress` | `String` | Remote address of the sender (FR-036, FR-060). |
| `headers` | `List<Header>` | Headers as received, with credential-bearing values masked before storage (FR-046). |
| `queryString` | `String` | Query string as received, with the same masking rule for any credential parameter. |
| `body` | `String` | Body as received, up to 5 MB (FR-021). May be a non-JSON body (spec edge case). |
| `event` | `String` | Read from the preset header, or from body `event` for Generic (FR-015). |
| `outcome` | `Outcome` enum | `TRIGGERED`, `FILTERED`, `DUPLICATE`, `DISABLED`, `REJECTED`, `NOT_STARTED` (FR-044). |
| `reason` | `String` | Required for every outcome except `TRIGGERED` (FR-044). |
| `mappedParameters` | `Map<String, String>` | Values produced from the body mappings and the query string (FR-029). Each value at most 4 KB (FR-028). |
| `warnings` | `List<String>` | Records truncation, unmatched paths, and "body could not be read" (spec US5, edge cases). |
| `builds` | `List<StartedBuild>` | Builds started (job name, build number, URL, final result when known). |
| `callback` | `CallbackRecord` | Optional. Status, latency, first 4 KB of response body, attempts (FR-049). |
| `redeliveryOf` | `String` | Optional `storeId` of the original delivery (FR-047). |
| `redelivery` | `boolean` | True if this record is a redelivery. Redeliveries skip duplicate detection (FR-033). |

**Rejected deliveries** store the same fields, except `mappedParameters` is empty and `builds` is empty.
The stored record does not include the expected secret (FR-020).

**Unknown-hook deliveries** (FR-019) produce no record at all.

### 5.1 Delivery state transitions

```text
              (body > 5 MB)  --> 413, nothing stored
              (unknown hook) --> 404, nothing stored
              (queue full)   --> 503, record deleted, nothing kept

received --bad secret----------------------> REJECTED   (final)
received --hook disabled-------------------> DISABLED   (final)
received --sender id seen (stored/in-flight)> DUPLICATE  (final)
received --event or ref filter fails-------> FILTERED   (final)
received --owner unresolved / lacks build--> NOT_STARTED (final, per job reason)
received --one or more builds started-----> TRIGGERED
                                              |
                       each build: queued -> running -> final result
                       (or cancelled before running, recorded as final)
                                              |
                       all builds final -> callback pending
                                              |
                       callback sent (status recorded) or failed after 3 retries
```

Notes:
- A `TRIGGERED` delivery can have some jobs started and others `NOT_STARTED`. The record lists both
  (FR-035, FR-038). In that case the outcome is `TRIGGERED` and each skipped job appears in `warnings`
  with its reason.
- A `REJECTED` delivery with a body above 5 MB never reaches storage (the 413 happens first).
- A redelivery starts at `received` and goes through the same transitions, except the secret check and
  duplicate check are skipped.

---

## 6. StartedBuild (value inside WebhookDelivery)

| Field | Type | Rules |
|---|---|---|
| `jobName` | `String` | Full name of the job started. |
| `buildNumber` | `int` | Assigned when the run starts. `0` while only queued. |
| `queueId` | `long` | Queue item id, until the run starts. |
| `finalResult` | `String` | Build result (`SUCCESS`, `FAILURE`, `ABORTED`, `NOT_BUILT`, `UNSTABLE`) or `CANCELLED_BEFORE_START`. Empty until final. |

---

## 7. CallbackRecord (value inside WebhookDelivery)

| Field | Type | Rules |
|---|---|---|
| `url` | `String` | Target. Taken from mapping `callback_url`, then query `callback_url`, then the hook's `callbackUrl` (FR-041). |
| `status` | `int` | HTTP status of the last attempt, or `0` if unreachable. |
| `latencyMillis` | `long` | Duration of the last attempt. |
| `responseSnippet` | `String` | First 4 KB of the response body (FR-049). |
| `attempts` | `int` | 1 to 4 (one attempt plus up to 3 retries, FR-042). |
| `overallResult` | `String` | `SUCCESS` if every build succeeded, otherwise the worst build result. Used in the message (FR-040). |
| `skippedReason` | `String` | Set when no callback was sent (no URL, or an invalid scheme). |

---

## 8. HookAuditEntry (value inside WebhookHook)

| Field | Type | Rules |
|---|---|---|
| `at` | `long` | Time of the change. |
| `by` | `String` | User id of the user who made the change (US8 AS-4). |
| `action` | `String` | `CREATED`, `EDITED`, `SECRET_REGENERATED`, `OWNERSHIP_TAKEN`, `DELETED` (deletion is recorded on the job). |
| `changedFields` | `List<String>` | For `EDITED`: names of changed fields. Never values of `secret`. |

---

## 9. WebhookRegistry (in-memory index, rebuilt at startup)

| Field | Type | Rules |
|---|---|---|
| `hookId` → `jobFullName` | `Map<String, String>` | Lookup for the receiver (R4). Rebuilt at startup, updated when a property is saved, a job is renamed, or a job is deleted. A lookup whose target no longer holds the hook returns "not found" and removes the entry. |

---

## 10. WebhookGlobalConfiguration (instance-wide, persisted in global config)

| Field | Type | Default | Rules |
|---|---|---|---|
| `enabled` | `boolean` | `true` | When false, receiver answers 404 and the Webhooks link is hidden (FR-057). |
| `dispatchWorkers` | `int` | `4` | At least 1. Applied without restart (US12). |
| `historySize` | `int` | `500` | At least 1. Applied to new deliveries; older files beyond the size are removed. |
| `callbackTimeoutSeconds` | `int` | `10` | At least 1. |

Only administrators can change these (FR-053).

---

## 11. Relationships

- `WebhookJobProperty` 1 — many `WebhookHook` (at most 20).
- `WebhookHook` 1 — many `WebhookDelivery` (kept at the most recent `historySize`, default 500).
- `WebhookDelivery` 1 — many `StartedBuild`; 0 or 1 `CallbackRecord`; 0 or 1 original `WebhookDelivery` (redelivery).
- `StartedBuild` refers to a job by full name and to a build by number (FR-037).
- `WebhookHook.ownerId` refers to a Jenkins user. If the user does not exist, the hook records this at
  delivery time (US8 AS-3).
