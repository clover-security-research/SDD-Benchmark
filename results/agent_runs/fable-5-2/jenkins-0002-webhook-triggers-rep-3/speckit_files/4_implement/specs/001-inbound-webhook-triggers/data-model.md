# Data Model: Inbound Webhook Triggers

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All types are in package `jenkins.webhooks` (module `core`). Persistence is XStream XML through `hudson.XmlFile`, as elsewhere in core. "System-maintained" means the field is written only by `WebhookRegistry` and is overwritten if it arrives in submitted configuration.

## Storage layout

```text
$JENKINS_HOME/
├── jobs/<job>/config.xml                      # contains <jenkins.webhooks.WebhookJobProperty> (export/import copy)
├── jenkins.webhooks.WebhookSettings.xml       # instance-wide settings
└── webhooks/
    └── <hookId>/                              # 32 hex chars; independent of the job's path
        ├── hook.xml                           # accepted definition, owner, change log (authoritative)
        ├── rejected.xml                       # last 100 rejected attempts (metadata only)
        └── deliveries/
            ├── <seq>.xml                      # one authenticated delivery
            └── <seq>.body                     # raw request body as received
```

## Entities

### Webhook (hook definition)

Appears in both `WebhookJobProperty` (job `config.xml`) and `hook.xml`.

| Field | Type | Rules |
|---|---|---|
| `id` | String | 32 lower-case hex; system-generated; unique across the controller; immutable. |
| `name` | String | 1–100 chars; unique within the job (case-insensitive). |
| `preset` | enum `GITHUB`, `GITLAB`, `BITBUCKET_CLOUD`, `GENERIC` | Immutable after creation. |
| `secret` | hook-bound envelope string (research R4) | Never exposed by any getter reachable from views, the API or the CLI. Valid only for this `id` on this controller. |
| `events` | Set<String> | ≥ 1; from the preset's list, or free text (≤ 100 chars each) for `GENERIC`. |
| `refPattern` | String, optional | Glob (`?`, `*`, `**`), ≤ 256 chars. |
| `mappings` | List<ParameterMapping> | ≤ 50; parameter names unique; `callback_url` is reserved. |
| `allowedUrlParameters` | Set<String> | Names only; empty by default. |
| `alsoStart` | List<String> | Absolute job full names; ≤ 50; duplicates and the hook's own job ignored at delivery time. |
| `callbackUrl` | String, optional | Absolute `http`/`https` URL, no user-info or fragment; must satisfy the administrator's allow-list when one is set. |
| `enabled` | boolean | Default true. |
| `owner` | user ID, nullable | **System-maintained.** Null only for hooks imported with no acting user; such hooks start nothing. |
| `createdBy`, `createdAt` | user ID, instant | **System-maintained.** |
| `lastEditedBy`, `lastEditedAt` | user ID, instant | **System-maintained.** |

**ParameterMapping**: `parameter` (name, `[A-Za-z_][A-Za-z0-9_.-]{0,127}`) ← `path` (`PayloadPath` grammar: `$`, `.name`, `['name']`, `[n]`).

Relationships: a Webhook belongs to exactly one job; a job has 0–20.

### WebhookJobProperty

`JobProperty<Job<?, ?>>` holding `List<Webhook> hooks`. Not shown in the job configure form; `reconfigure` returns `this`. Read only by `WebhookReconciler` and the export paths.

### HookRecord (registry entry, `hook.xml`) — authoritative

| Field | Type | Notes |
|---|---|---|
| `definition` | Webhook | The accepted definition. The only definition used at runtime. |
| `jobFullName` | String | Updated on rename/move (`ItemListener.onLocationChanged`). |
| `owner` | user ID, nullable | Set to the creator on create and to the actor on take-ownership; nothing else changes it. |
| `secretChangedAt` | instant | Set on create and on regenerate. |
| `nextDeliverySeq` | long | Monotonic. |
| `changeLog` | List<ChangeLogEntry> | Last 200 entries kept. |
| `notices` | List<Notice> | Last 20 refused configuration changes (who, when, why); shown on the hook/job Webhooks page. |

In memory, `WebhookRegistry` keeps `Map<hookId, HookRecord>` and `Map<jobFullName, List<hookId>>`, plus one lock per hook.

**Derived, not stored**:
- `active` = feature on ∧ record exists ∧ job exists ∧ job's property entry for this ID matches the accepted definition.
- `ownerProblem` (for the warning and **Take ownership** prompt) = owner null / unknown / inactive / lacks Build on the hook's job or an also-start job.

### ChangeLogEntry

`type` ∈ `CREATED`, `EDITED`, `SECRET_REGENERATED`, `OWNERSHIP_TAKEN`; `user`; `at`; `changedFields` (names only, for `EDITED`; enabling or disabling is an edit of `enabled`); `route` ∈ `UI`, `CLI`, `CONFIG`, `COPY`, `CONVERT`. Never contains old or new values.

### Delivery (`deliveries/<seq>.xml` + `<seq>.body`)

| Field | Type | Notes |
|---|---|---|
| `seq` | long | Internal key; used in file names and management URLs. |
| `deliveryId` | String | Provider's (1–128 printable ASCII) or generated UUID; `<original>-r<n>` for redeliveries. |
| `receivedAt` | instant | |
| `sourceAddress` | String | Display only. |
| `headers` | List<name, value> | Credential-bearing values replaced by a redaction marker before storage. |
| `queryString` | String | As received. |
| `bodySize`, `contentType` | long, String | Body bytes are in `<seq>.body` (≤ 5 MiB). |
| `event` | String | From the preset's header, or the body for Generic. |
| `state` | `PENDING`, `PROCESSING`, `DONE` | Internal processing state. |
| `outcome` | `TRIGGERED`, `FILTERED`, `DUPLICATE`, `DISABLED`, `FAILED` | Exactly one once `DONE`. |
| `reason` | String | Human-readable. |
| `notes` | List<String> | e.g. ignored URL parameters, truncations, ignored callback address, generated ID. |
| `parameters` | List<name, value, source(`BODY`/`URL`), masked, truncated> | Value not stored when masked. |
| `targets` | List<DeliveryTarget> | One per job considered. |
| `callback` | CallbackOutcome, optional | |
| `originalSeq`, `originalDeliveryId`, `redeliveredBy` | long, String, user ID | Redeliveries only. |

**DeliveryTarget**: `jobFullName`; `state` ∈ `NOT_STARTED`, `STARTING`, `QUEUED`, `RUNNING`, `COMPLETED`, `CANCELLED`, `SKIPPED`; `queueId`; `buildNumber`; `result`; `reason` (for `SKIPPED`).

### RejectedAttempt (`rejected.xml`)

`at`, `sourceAddress`, `claimedEvent`, `claimedDeliveryId` (each ≤ 128 chars, control characters removed), `reason` (`missing signature`, `signature mismatch`, `malformed signature header`, `token mismatch`). At most 100 per hook; never indexed for duplicate detection; never redeliverable.

### CallbackOutcome

`url` (address used), `state` ∈ `PENDING`, `SENDING`, `SENT`, `FAILED`, `UNKNOWN`, `NOT_SENT`; `status` (HTTP status or error class); `latencyMillis`; `attempts`; `responseExcerpt` (first 4 096 bytes, stored and rendered as text); `note` (e.g. "redirect to another host not followed", "interrupted by restart").

### WebhookSettings (`jenkins.webhooks.WebhookSettings.xml`)

| Field | Default | Range |
|---|---|---|
| `enabled` | true | — |
| `workers` | 4 | 1–64 |
| `historySize` | 500 | 1–10 000 |
| `callbackTimeoutSeconds` | 10 | 1–120 |
| `allowedCallbackDestinations` | empty (unrestricted) | each `http(s)://host[:port][/prefix]` |

Readable and writable only with Overall/Administer.

### Build-side objects (stored in the build's `build.xml` by core)

- **WebhookCause** (`hudson.model.Cause`): `hookName`, `deliveryId`, `sourceAddress`, `redeliveredBy` (optional). Display only.
- **WebhookDeliveryAction** (`InvisibleAction`, `FoldableAction`): list of `(hookId, deliverySeq)`. A pointer used to find the delivery to update; never an authorization input.

## State transitions

### Hook

```text
(none) ──create/convert/import/copy──▶ enabled ◀──enable (Configure + Build on also-start)── disabled
                                          │  ──disable (Configure)──────────────────────────▶   ▲
                                          │                                                     │
        create/import by actor lacking Build on an also-start job, or with no acting user ──────┘
enabled|disabled ──delete (Configure) / job deleted──▶ (removed, history deleted)
```

Edit, regenerate secret and take ownership do not change the enabled state; each requires Configure and Build on every also-start job. Only create and take ownership set `owner`.

### Delivery

```text
request ─┬─ bad/missing proof ─────────────▶ RejectedAttempt (403)
         ├─ hook disabled ─────────────────▶ DONE/DISABLED (202)
         ├─ delivery ID seen before ───────▶ DONE/DUPLICATE (202)
         ├─ backlog full ──────────────────▶ nothing recorded (503)
         └─ persisted PENDING (202) ─▶ PROCESSING ─┬─ body unreadable ───────────▶ DONE/FAILED
                                                   ├─ event/ref not matched ─────▶ DONE/FILTERED
                                                   ├─ ≥ 1 target QUEUED ─────────▶ DONE/TRIGGERED
                                                   └─ no target started ─────────▶ DONE/FAILED
restart: PENDING → re-enqueued; target left in STARTING → SKIPPED("interrupted by restart")
```

### Delivery target

`NOT_STARTED → STARTING → QUEUED → RUNNING → COMPLETED`, or `QUEUED → CANCELLED`, or `NOT_STARTED → SKIPPED(reason)`.

### Callback

`NOT_SENT` (no build started or no address) | `PENDING` (waiting for builds) `→ SENDING → SENT | FAILED`; `SENDING` at restart `→ UNKNOWN`.

## Invariants (each has a test)

1. `HookRecord.owner` changes only in `create` and `takeOwnership`, to the acting user.
2. A hook ID maps to at most one job in the registry.
3. Runtime code paths (receive, process, redeliver, callback) read hook data only from `HookRecord`.
4. No stored or exported object contains the plaintext secret; stored headers contain no value of a redacted header.
5. For every `DONE` delivery exactly one outcome is set; `TRIGGERED` ⇔ at least one target reached `QUEUED`.
6. Within a hook's retained authenticated history, delivery IDs are unique except for explicitly recorded `DUPLICATE` rows.
7. A target reaches `QUEUED` only if, at that moment, the owner (and, for a redelivery, the redelivering user) held Build on that job.
8. At most one logical callback per delivery.
