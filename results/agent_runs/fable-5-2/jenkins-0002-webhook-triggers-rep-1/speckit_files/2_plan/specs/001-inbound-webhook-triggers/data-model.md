# Data Model: Inbound Webhook Triggers

**Feature**: `001-inbound-webhook-triggers` | **Date**: 2026-12-24

All classes are in `jenkins.webhook` (core). Persistence is XStream XML through `XmlFile`,
except delivery bodies (raw bytes) and the dedup log (text lines). Design reasons are in
[research.md](research.md); section numbers (R*n*) refer to it.

## Storage layout

```text
$JENKINS_HOME/
├── jobs/<job>/config.xml                      # contains WebhookJobProperty (portable copy)
├── jenkins.webhook.WebhookGlobalConfiguration.xml
└── webhooks/
    └── <hookId>/                              # hookId = ^[0-9a-f]{32}$, assigned by Jenkins
        ├── hook.xml                           # SealedHook (authoritative)
        ├── rejected.xml                       # ≤ 50 RejectedRecord
        ├── deliveries/<seq>.xml               # Delivery metadata, seq = decimal, assigned by Jenkins
        ├── deliveries/<seq>.body              # raw request body
        ├── open/<seq>                         # marker: delivery not finished
        └── dedup/<yyyy-MM-dd>.log             # claimed delivery IDs (hashed)
```

No path component is ever derived from sender input.

## Webhook (hook configuration)

Used both inside `WebhookJobProperty` (portable copy) and inside `SealedHook`.

| Field | Type | Rules |
|---|---|---|
| `id` | String | `^[0-9a-f]{32}$`; unique on the controller; immutable; assigned by Jenkins (R4) |
| `name` | String | 1–100 characters, trimmed; unique within the job |
| `preset` | enum `GITHUB`, `GITLAB`, `BITBUCKET_CLOUD`, `GENERIC` | immutable after creation |
| `secret` | `hudson.util.Secret`, nullable | null = *secret pending* (hook accepts nothing until regenerated). Generated: 64 hex characters. Supplied (GitLab only): ≥ 16 characters. Never exported, logged or displayed after the one-time view |
| `ownerId` | String | user ID, or `anonymous`. Changed only by **Take ownership** (to the acting user) or by an administrator through import |
| `enabled` | boolean | default true |
| `events` | Set<String> | non-empty; for presets, a subset of the preset's event list; Generic: free text, each ≤ 64 characters |
| `refPattern` | String, nullable | glob, ≤ 256 characters (R13) |
| `mappings` | List<ParameterMapping> | ≤ 50 rows; target names unique |
| `allowedUrlParameters` | Set<String> | ≤ 20 names; empty by default |
| `alsoStart` | List<AlsoStartEntry> | ≤ 20; full job names; no duplicates; not the hook's own job |
| `callbackUrl` | String, nullable | absolute `http`/`https` URI without user-info, ≤ 2,000 characters |

Relationships: belongs to exactly one job; a job has at most 20.

### ParameterMapping

| Field | Type | Rules |
|---|---|---|
| `parameter` | String | build parameter name, or the reserved target `callback_url` |
| `path` | String | `$` followed by `.name`, `[n]`, `['name']`; ≤ 256 characters; validated on save |

Preset defaults (created with the hook, editable):

| Preset | `BRANCH` | `GIT_SHA` | `SENDER` | other |
|---|---|---|---|---|
| GitHub | `$.ref` | `$.head_commit.id` | `$.sender.login` | |
| GitLab | `$.ref` | `$.checkout_sha` | `$.user_username` | |
| Bitbucket Cloud | `$.push.changes[0].new.name` | `$.push.changes[0].new.target.hash` | `$.actor.display_name` | |
| Generic | `$.ref` | `$.sha` | `$.sender` | `callback_url ← $.callback_url` |

### AlsoStartEntry

| Field | Type | Rules |
|---|---|---|
| `job` | String | full name |
| `stale` | boolean | sealed record only; set when the named job was deleted, renamed or moved; a stale entry is never started (R12) |

In exported `config.xml`, an entry the reader may not read appears as `hidden:<token>` (R12).

## SealedHook (`webhooks/<hookId>/hook.xml`)

| Field | Type | Notes |
|---|---|---|
| `hook` | Webhook | the authoritative configuration |
| `jobFullName` | String | binding; updated on rename/move |
| `secretSetAt` | long (epoch ms) | time of creation or last regeneration; deliveries received earlier cannot be redelivered (FR-044) |
| `createdBy`, `createdAt` | String, long | attribution |
| `lastEditedBy`, `lastEditedAt` | String, long | attribution |
| `nextSeq` | long | next delivery sequence number |
| `history` | List<HookHistoryEntry> | append-only; written only by `WebhookManager` |
| `orphanedSince` | Long, nullable | set when the job could not be found after start-up |

### HookHistoryEntry

| Field | Type | Rules |
|---|---|---|
| `type` | enum `CREATED`, `EDITED`, `SECRET_REGENERATED`, `OWNERSHIP_TAKEN`, `ENABLED`, `DISABLED` | |
| `userId` | String | acting user (`SYSTEM` for system operations) |
| `time` | long | |
| `changedFields` | List<String> | for `EDITED`: field names only, never values |
| `note` | String, nullable | fixed, generated text (e.g. "created by copy", "created by conversion", "previous owner: *id*") |

`ENABLED`/`DISABLED` are additions to the four types FR-007 requires. The list keeps the
`CREATED` entry and the most recent 1,000 others.

### Hook state

```text
(create / convert) ──► ACTIVE ◄──────────── regenerate secret ─────────── SECRET_PENDING
                        │  ▲                                                   ▲
              disable   │  │ enable                         (copy, or import without usable secret)
                        ▼  │
                      DISABLED
any state ── delete hook / delete job ──► removed (sealed record, history and deliveries deleted)
any state ── job missing after start-up ──► ORPHANED (inert; removed by administrator or when the job reappears)
```

- `ACTIVE`: authenticated deliveries are processed.
- `DISABLED`: authenticated deliveries are recorded as `disabled` (`202`).
- `SECRET_PENDING`: every delivery fails authentication (`403`).

## WebhookJobProperty (in job `config.xml`)

`JobProperty<Job<?, ?>>` with one field `hooks: List<Webhook>`. No `config.jelly`;
`reconfigure` returns `this`. `setOwner(job)` runs reconciliation when
`Items.currentlyUpdatingByXml()` (R3, R3a). Not authoritative for any decision.

## Delivery (`deliveries/<seq>.xml` + `<seq>.body`)

| Field | Type | Notes |
|---|---|---|
| `seq` | long | per-hook sequence; storage key |
| `id` | String | provider's ID if `^[A-Za-z0-9._:-]{1,128}$`, else generated UUID; for redeliveries `<root id>-r<n>` |
| `hookId` | String | |
| `receivedAt` | long | |
| `sourceAddress` | String | `getRemoteAddr()`; for redeliveries the original's |
| `event` | String, nullable | from the preset's header; Generic: body field `event`, default `trigger` (set during processing) |
| `headers` | List<HeaderRecord{name, value, redacted}> | ≤ 100; value ≤ 8 KB; redaction per R14 before writing |
| `query` | List<QueryRecord{name, value, redacted, used, ignored}> | parsed query string, redaction per R14 |
| `contentType` | String | |
| `bodySize` | long | ≤ 5 MB |
| `state` | enum `ACCEPTED`, `PROCESSING`, `AWAITING_BUILDS`, `CALLBACK_PENDING`, `CLOSED` | |
| `outcome` | enum `TRIGGERED`, `FILTERED`, `DUPLICATE`, `DISABLED`, `FAILED`, nullable | null until processed |
| `reason` | String | human-readable, generated by Jenkins from fixed templates plus quoted sender values |
| `parameters` | List<DerivedParameter{name, value, source(BODY\|URL), masked, truncated}> | `value` absent when `masked` |
| `notes` | List<String> | e.g. ignored URL parameters, dropped values, unsupported parameter types |
| `targets` | List<TargetRecord> | one per job considered |
| `callback` | CallbackOutcome, nullable | |
| `redeliveryOf` | Long, nullable | root original's `seq` |
| `redeliveredBy` | String, nullable | user ID |
| `ownerAtProcessing` | String | owner ID used for the permission checks (for the record) |

`DUPLICATE` and `DISABLED` deliveries store headers, query and body like any authenticated
delivery and go straight to `CLOSED`.

### TargetRecord

| Field | Type | Notes |
|---|---|---|
| `job` | String | full name (the hook's own job or an also-start job) |
| `phase` | enum `STARTING`, `QUEUED`, `RUNNING`, `DONE`, `SKIPPED` | `STARTING` is the write-ahead marker (R10) |
| `queueId` | Long | |
| `buildNumber` | Integer | |
| `result` | String | `Result` name, or `NOT_BUILT` for a cancelled queue item |
| `skipReason` | String | for `SKIPPED` (e.g. "hook owner may not build this job", "redelivering user may not build this job", "entry is stale", "not buildable") |

Shown to a viewer only if they hold Item/Read on `job`; otherwise counted in "*n* not shown".

### Delivery state transitions

```text
receive ─► [auth fails] ─► RejectedRecord (not a Delivery)
receive ─► [hook disabled] ─► CLOSED/DISABLED
receive ─► [ID already claimed] ─► CLOSED/DUPLICATE
receive ─► ACCEPTED ─► PROCESSING ─┬─► CLOSED/FILTERED          (event or ref does not match)
redeliver ─► ACCEPTED ─────────────┤─► CLOSED/FAILED            (bad body, nothing could be started, hook gone)
                                   └─► AWAITING_BUILDS/TRIGGERED (≥ 1 build scheduled)
AWAITING_BUILDS ─► [all targets DONE, callback URL present] ─► CALLBACK_PENDING ─► CLOSED
AWAITING_BUILDS ─► [all targets DONE, no callback URL]     ─► CLOSED
```

The `open/<seq>` marker exists exactly while `state != CLOSED`. Retention never deletes an
open delivery.

### CallbackOutcome

| Field | Type | Notes |
|---|---|---|
| `destination` | String | URL without user-info, credential-like query values redacted |
| `source` | enum `DELIVERY`, `HOOK` | where the URL came from |
| `status` | enum `PENDING`, `SENT`, `FAILED`, `NOT_ALLOWED`, `NOT_SENT` | `NOT_ALLOWED` = "callback destination not allowed"; `NOT_SENT` = hook deleted meanwhile |
| `httpStatus` | Integer | last attempt |
| `latencyMs` | Long | last attempt |
| `attempts` | int | 1–4 |
| `responseExcerpt` | String | first 4 KB of the response body |
| `failure` | String | e.g. "redirect to a destination that is not allowed", "timed out" |

## RejectedRecord (`rejected.xml`)

| Field | Type | Notes |
|---|---|---|
| `time` | long | |
| `sourceAddress` | String | |
| `claimedEvent` | String | ≤ 64 printable characters, nullable |
| `reason` | String | one of a fixed set ("signature missing", "signature mismatch", "token mismatch", "hook has no secret") |

At most 50 per hook, oldest dropped. Never contains headers, query or body. Not part of the
delivery history size and not part of duplicate detection. Cannot be redelivered.

## Dedup index (`dedup/<day>.log`)

One line per claimed ID: 128-bit truncated SHA-256 of the delivery ID, hex. In memory: per hook,
`ConcurrentHashMap<hash, day>`. Entries live at least 30 days. Written only for authenticated
deliveries to enabled hooks.

## WebhookGlobalConfiguration

| Field | Type | Default | Rules |
|---|---|---|---|
| `enabled` | boolean | true | off → all UI hidden, `/webhook/*` answers 404 |
| `deliveryWorkers` | int | 4 | 1–64 |
| `historySize` | int | 500 | 1–10,000 deliveries per hook |
| `callbackTimeoutSeconds` | int | 10 | 1–120 |
| `approvedCallbackDestinations` | List<String> | empty | each `http(s)://host[:port][/prefix]`, optional leading `*.` in host; no user-info, query or fragment |

Readable and writable only with Overall/Administer.

## WebhookCause (on builds)

Extends `hudson.model.Cause` (not `UserIdCause`). Fields: `hookId`, `hookName`, `deliveryId`,
`deliverySeq`, `sourceAddress`, `ownerId`, `redeliveredBy` (nullable). Short description:
"Started by webhook *name* (delivery *id* from *address*), owner *owner*". Used for display
and for crash recovery lookup only; never for authorization, build identity or callback matching.

## Validation rules by requirement

| Rule | Where enforced |
|---|---|
| ≤ 20 hooks per job (FR-001) | `WebhookManager` on create; reconciliation |
| Item/Configure for every change to a hook (FR-006) | each `@RequirePOST` web method and `WebhookManager` |
| Owner unchanged by edit; only *take ownership* → self (FR-012, FR-013) | `WebhookManager`; reconciliation discards foreign owners unless administrator |
| Saver holds Item/Build on every also-start job (FR-015) | `WebhookManager.validateAlsoStart(actor)`; reconciliation |
| Supplied secret ≥ 16 characters, GitLab only (FR-005) | `WebhookManager`; reconciliation |
| Owner + (redeliverer) hold Item/Read and Item/Build per target at processing time (FR-010, FR-045) | `DeliveryProcessor` |
| Redeliver: Item/Build on hook's job, not rejected, received ≥ `secretSetAt` (FR-042, FR-044) | `WebhookManager.redeliver` |
| Callback destination approved, each hop (FR-034) | `CallbackSender`, `CallbackDestinations` |
