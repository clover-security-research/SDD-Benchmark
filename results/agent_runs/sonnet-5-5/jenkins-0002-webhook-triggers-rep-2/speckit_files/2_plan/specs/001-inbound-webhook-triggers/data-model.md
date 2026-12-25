# Data Model: Inbound Webhook Triggers

Storage locations are given per entity. Field names are the persisted/XStream names unless noted.

## Hook (in `WebhookJobProperty`, persisted in the job's `config.xml`)

| Field | Type | Rules |
|---|---|---|
| `id` | String | Random, ≥ 128 bits, URL-safe. Generated server-side at creation and immutable. Imported IDs are accepted only if they match the format and are unique across the instance (otherwise the hook is rejected). |
| `name` | String | Required, 1–100 characters, unique within the job. |
| `preset` | enum `GITHUB, GITLAB, BITBUCKET_CLOUD, GENERIC` | Immutable after creation. Defines the signature header, event header, delivery-ID header and ref path. |
| `secret` | `hudson.util.Secret` | Generated at creation. GitLab may be user-supplied. Replaced on regenerate. Encrypted at rest, never in any view, API, log or DTO. |
| `events` | Set&lt;String&gt; | Chosen from the preset list. Free text for Generic. An empty set means no event passes (the form requires at least one). |
| `refPattern` | String? | Glob (`*`, `**`, `?`). Empty means any ref. |
| `mappings` | List&lt;Mapping&gt; | `parameter` (job parameter name, or reserved `callback_url`) and `path` (JSONPath subset, validated on save). Parameter names are unique within the hook. Presets supply defaults (`BRANCH`, `GIT_SHA`, `SENDER`). |
| `alsoStart` | List&lt;String&gt; | Job full names. Adding one requires the editor to be able to build it (FR-043). |
| `callbackUrl` | String? | http(s) URL. Defines the allowed callback origin. |
| `enabled` | boolean | Default true. |
| `createdBy`, `createdAt`, `editedBy`, `editedAt` | String / long | Informational, set by the server. |

Constraints: at most 20 hooks per job. The `owner` is deliberately **not** a field here (see HookState).

## HookState (per job, `<jobDir>/webhooks/state.xml`)

| Field | Type | Rules |
|---|---|---|
| `hookId` | String | Key. |
| `owner` | String? | User ID. Written only by `HookOwnership` at create or Take ownership by the acting user. An absent owner means the hook runs nothing (reason recorded) until someone takes ownership. |
| `activity` | List&lt;ActivityEntry&gt; | `time`, `user`, `action` (`created`, `edited`, `secret-regenerated`, `ownership-taken`), `fields` (names only, never values). Capped at 200, newest kept. |
| `pendingCallbacks` | Map&lt;deliveryId, PendingCallback&gt; | See Delivery. Removed after the callback outcome is stored. |

## Delivery (`<jobDir>/webhooks/<hookId>/deliveries/<seq>.xml`)

| Field | Type | Rules |
|---|---|---|
| `id` | String | Provider's own (FR-015) or generated UUID. Redelivery: `<original>-r<n>`. |
| `seq` | long | Monotonic per hook, used for ordering and trimming. |
| `receivedAt` | long | Epoch ms. |
| `sourceIp` | String | `getRemoteAddr()` (no forwarded-header trust unless Jenkins already applies it). |
| `event` | String | Extracted per FR-012. |
| `headers` | Map&lt;String,String&gt; | **Credential headers are dropped at write time** and rendered `[redacted]` by `DeliveryView`. |
| `query` | String | Raw query string (not covered by the signature). |
| `body` | String (≤ 5 MB) | Raw body. `rejected` records store none. |
| `state` | enum `RECEIVED, PROCESSING, DONE` | Drives restart recovery. |
| `outcome` | enum `TRIGGERED, FILTERED, DUPLICATE, DISABLED, REJECTED, INTERRUPTED` | Final outcome. |
| `reason` | String? | Required for every outcome other than `TRIGGERED` (FR-024). |
| `mappedParameters` | List&lt;MappedParam&gt; | `name`, `value`, `source` (`mapping`, `query`), `resolved` (false if the path matched nothing). |
| `builds` | List&lt;StartedBuild&gt; | `job`, `number`, `url`. |
| `skipped` | List&lt;SkippedJob&gt; | `job` and a generic reason. |
| `redeliveryOf`, `requestedBy` | String? | Set on redelivery. |
| `callback` | CallbackResult? | `url`, `status`, `latencyMs`, `responseExcerpt` (≤ 4 KB), `attempts`, `note` (why the delivery-supplied URL was not used). Absent if no callback was due. |

**State transitions**: `RECEIVED` → `PROCESSING` (claim of the ID, atomic) → `DONE` with one outcome.

- `DUPLICATE`, `FILTERED`, `DISABLED` are reached directly from `PROCESSING` and never schedule.
- On restart, `RECEIVED` records are re-enqueued and `PROCESSING` ones become `INTERRUPTED`, unless builds were already recorded, in which case they are finished as `TRIGGERED`.

## RejectedAttempt (`.../rejected/<seq>.xml`, cap 50 per hook)

`time`, `sourceIp`, `reason` (`bad signature`, `malformed signature`, `too large`). No body, and headers are dropped. Never counted for duplicates, and never evicts real deliveries.

## PendingCallback (in HookState)

`deliveryId`, `waitingFor` (set of `job#number`), `results` (`job`, `number`, `result`, `url`), `callbackUrl` (already chosen and validated). Sent exactly once, when `waitingFor` becomes empty. Aborted or deleted builds count as `ABORTED`.

## WebhookCause

`hookName`, `deliveryId`, `sourceIp`, `ownerId`, optional `redeliveredBy`. Short description: "Started by webhook *name* (delivery *id*) from *source IP*".

## WebhookSettings (GlobalConfiguration)

`workers` (1–64, default 4), `historySize` (10–10,000, default 500), `callbackTimeoutSeconds` (1–120, default 10). The queue size (10,000), rejected cap (50) and body limit (5 MB) are fixed constants.

## Relationships

```text
Job 1 ── 0..1 WebhookJobProperty 1 ── 0..20 Hook
Hook 1 ── 1 HookState (owner, activity, pending callbacks)
Hook 1 ── 0..N Delivery (ring buffer) ── 0..N StartedBuild ─▶ Run (WebhookCause)
Hook 1 ── 0..50 RejectedAttempt
Hook 1 ── 0..N also-start ─▶ Job (by full name, checked at delivery time)
```

## Permission matrix (FR-044)

| Action | Permission |
|---|---|
| View hooks, activity, deliveries, JSON | `Item.READ` |
| Create/edit/delete/enable/regenerate | `Item.CONFIGURE` |
| Take ownership, convert from token, add an also-start job | `Item.CONFIGURE` plus `Item.BUILD` (on the job added, for also-start) |
| Redeliver | `Item.BUILD` |
| Instance settings and metrics | `Jenkins.ADMINISTER` |
| Send a delivery | Knowledge of the secret (no Jenkins identity) |
