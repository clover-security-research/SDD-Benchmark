# Data Model: Inbound Webhook Triggers

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Entities come from the spec's *Key Entities* section. Storage locations follow research.md D-02 and D-03. Field names are the Java field names used in the code; they are also the XML element names.

## Webhook

Persisted in the job's `config.xml` inside `WebhookJobProperty` (D-02). Secrets are persisted with `Secret` (encrypted).

| Field | Type | Rules |
|-------|------|-------|
| `id` | string, 32 hex chars | Generated with `SecureRandom`; unique across all jobs (enforced by `WebhookRegistry`); regenerated on job copy (D-16) |
| `name` | string, 1–100 chars | Required; unique within the job |
| `preset` | enum `GITHUB`, `GITLAB`, `BITBUCKET_CLOUD`, `GENERIC` | Required; fixes header names, signature scheme and defaults |
| `secret` | `Secret`, 32 random bytes Base64URL (generated) | Shown once on creation; for GitLab may be user-entered, ≥ 16 chars (D-14); replaced by Regenerate secret |
| `ownerId` | string (user id) | Set to the creator; changed only by Take ownership; a missing user makes every delivery `failed` (FR-029) |
| `events` | ordered set of strings | GitHub/GitLab/Bitbucket: from the preset list; Generic: free text, non-empty. Empty list means no event is accepted, so every delivery is `filtered` |
| `refPattern` | string, optional | Glob (`*`, `**`, `?`) matched against the preset's extracted reference (see WebhookPreset) |
| `mappings` | list of `ParameterMapping` | Max 50 rows (chosen default); defaults from the preset (`BRANCH`, `GIT_SHA`, `SENDER`) |
| `additionalJobs` | list of job full names | Max 20 entries (chosen default); names are full names; missing or inaccessible entries fail individually (FR-028) |
| `callbackUrl` | string, optional | Must be `http` or `https`; may be overridden per delivery (FR-032) |
| `enabled` | boolean | Default `true`; disabled webhooks answer `202` and record `disabled` (FR-019) |
| `createdAt` | timestamp | Set once |
| `history` | list of `WebhookChange` | Capped at 200 entries, oldest removed (D-13) |

**Limits**: at most 20 webhooks per job (FR-002); the 21st is refused with a message.

**Validation** (on save; errors shown on the form):

- `refPattern` must compile as a glob.
- Each mapping's path must parse under `JsonPath` (D-12). An empty parameter name is invalid. Parameter names must be unique within the webhook.
- `callbackUrl` must parse as an absolute `http` or `https` URL with a host.
- `events` for GitHub, GitLab and Bitbucket must be drawn from the preset list.

## WebhookChange (history entry)

| Field | Type | Rules |
|-------|------|-------|
| `at` | timestamp | |
| `by` | user id | Who made the change |
| `kind` | enum `CREATED`, `EDITED`, `SECRET_REGENERATED`, `OWNER_CHANGED`, `ENABLED_CHANGED` | |
| `fields` | list of field names | For `EDITED`: fields that changed; never values of the secret |
| `fromOwner`, `toOwner` | user ids | For `OWNER_CHANGED` |

The secret value never appears in any history entry (FR-011).

## ParameterMapping

| Field | Type | Rules |
|-------|------|-------|
| `parameter` | string | Build parameter name; undefined parameters are dropped for that build (FR-025/US3-5) |
| `path` | string | `JsonPath` expression starting with `$` (e.g. `$.ref`, `$.head_commit.id`, `$.push.changes[0].new.name`) |

## Delivery

Persisted as `delivery.xml` and `body` in the delivery directory (D-03). At most 500 per webhook.

| Field | Type | Rules |
|-------|------|-------|
| `deliveryId` | string | Provider's id (preset header) or generated UUID; redeliveries use `<original>-r<n>` (FR-040) |
| `webhookId` | string | Owning webhook |
| `receivedAt` | timestamp | |
| `sourceAddress` | string | Remote address as seen by Jenkins |
| `headers` | ordered list of name/value | All received request headers; secrets never received (the secret is not sent) |
| `queryString` | string | Raw query string, unaltered |
| `bodyFile` | file name | `body`; ≤ 5 MB; absent for `413` rejections |
| `event` | string, optional | From provider header, or body `event` for Generic (default `trigger`) |
| `reference` | string, optional | Extracted ref, for filter display |
| `outcome` | `DeliveryOutcome` | See state transitions below |
| `reason` | string | Plain-language reason, always set for non-`triggered` outcomes (US6-3) |
| `derivedParameters` | ordered list of name/value/flags | Value, truncated flag, missing-path flag (FR-025) |
| `queueItems` | list of queue item ids | Items scheduled for this delivery |
| `builds` | list of `BuildStarted` | Filled as builds start and finish |
| `failures` | list of `JobFailure` | Per additional job or owner check (FR-028, FR-029) |
| `callback` | `CallbackRecord`, optional | Set only when a callback address was resolved |
| `originalId` | string, optional | For `REDELIVERY` and `DUPLICATE` links (FR-030, FR-039) |
| `redelivery` | boolean | True for redeliveries |

**Derived rules**:

- A value longer than 4 KB is truncated to the first 4 KB and flagged (FR-025).
- A missing path leaves the parameter at its job default, flags it, and the build still starts (US3-4).
- A query-string parameter with the same name as a mapped parameter wins (FR-017).
- Only parameters the job defines are passed to that job (FR-027).

### DeliveryOutcome

`TRIGGERED`, `FILTERED`, `DUPLICATE`, `DISABLED`, `REJECTED`, `FAILED`, `DROPPED`. A transient `ACCEPTED` state exists only in storage between acknowledgement and processing (it is shown to users as "queued").

### State transitions

```text
                 unknown webhook id -> 404 (nothing recorded)
                          |
body > 5 MB ------------> REJECTED ("body too large") -- 413
signature fails --------> REJECTED ("bad or missing signature") -- 403
webhook disabled -------> DISABLED -- 202
same delivery id, earlier not REJECTED/DISABLED/DROPPED -> DUPLICATE (links to earlier) -- 202
queue full -------------> DROPPED -- 503
accepted (persisted) ---> ACCEPTED (queued) -- 202
   processing:
     event not in list ----------------------------> FILTERED (names event)
     ref does not match -------------------------> FILTERED (names ref and pattern)
     all jobs started -----------------------------> TRIGGERED (builds listed)
     no job started, or some failed (owner/job) ---> FAILED (reasons listed)
     some started, some failed --------------------> TRIGGERED with failures listed (the spec's FR-028 implies this; the outcome is TRIGGERED and failures are shown)
```

Note on the last line: a delivery where at least one build started is `TRIGGERED`; per-job failures are listed in `failures`. A delivery where nothing started because of failures is `FAILED`. This keeps "triggered with a link to that build" (US1-2) true for partial success.

## JobFailure

| Field | Type | Rules |
|-------|------|-------|
| `jobName` | string | Full name of the job that could not be started |
| `reason` | string | E.g. "owner cannot build this job", "job does not exist", "job not accessible to owner" |

## BuildStarted

| Field | Type | Rules |
|-------|------|-------|
| `jobName` | string | Full name |
| `queueItemId` | long | Scheduled queue item |
| `buildNumber` | int, optional | Set on `RunListener.onStarted` |
| `result` | string, optional | Set on `RunListener.onCompleted`; `CANCELLED` for items removed from the queue (edge case) |
| `url` | string | Relative link to the build |

A delivery's builds are *finished* when every `BuildStarted` has a `result`. Only then is the callback sent (FR-031).

## CallbackRecord

| Field | Type | Rules |
|-------|------|-------|
| `url` | string | Resolved address (delivery's, else webhook's) |
| `attempts` | int | 0–4 (initial plus three retries) |
| `lastStatus` | int, optional | HTTP status of the last attempt; absent for connection failure |
| `lastLatencyMs` | long | |
| `responseSnippet` | string | First 4 KB of the response body |
| `state` | enum `PENDING`, `SENT`, `FAILED` | `FAILED` after the last retry; builds are unaffected (FR-034) |

## Summary of relationships

```text
Job 1 ── 0..1 WebhookJobProperty ── 0..20 Webhook ── 0..500 Delivery
                                         │                    ├── 0..n BuildStarted ──> Run (Cause: WebhookCause)
                                         │                    ├── 0..n JobFailure
                                         │                    ├── 0..1 CallbackRecord
                                         │                    └── 0..1 originalId ──> Delivery (REDELIVERY or DUPLICATE)
                                         └── 0..200 WebhookChange
```

## Identity and lookup

- `WebhookRegistry` maps `webhook id -> (job full name, webhook)` (D-04). It is built at `InitMilestone.JOB_LOADED` and maintained by `ItemLifecycleListener` on create, rename, copy and delete.
- A lookup miss returns `404` with no record (FR-020).
