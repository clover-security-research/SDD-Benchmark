# Data Model: Inbound Webhook Triggers

**Feature**: `001-inbound-webhook-triggers` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All persistence uses Jenkins' file-based storage (XStream via `XmlFile`/`AtomicFileWriter`). Java types are in
`jenkins.webhooks` (sub-packages noted). "Execution-affecting" fields are marked **(E)**; changing any of them
participates in the ownership rule (FR-009) and in the execution fingerprint (research R-7).

---

## 1. Webhook (hook definition) — `jenkins.webhooks.Webhook`

Stored inside `WebhookJobProperty` in the job's `config.xml`. Exported to REST (secret excluded).

| Field | Type | Rules |
|---|---|---|
| `id` | `String` | 40 lowercase hex chars (160-bit random, R-22). Immutable. Unique across the controller (registry). Part of URL `/webhook/<id>/`. |
| `name` | `String` | Required, 1–100 chars, trimmed, unique within the job (case-insensitive). Not (E). |
| `preset` | `WebhookPreset` enum | `GITHUB`, `GITLAB`, `BITBUCKET_CLOUD`, `GENERIC`. Immutable after creation (change = new hook). **(E)** via fingerprint. |
| `secret` | `hudson.util.Secret` | Never exported, never rendered. Generated 32 bytes base64url; GitLab user-supplied 16–255 printable ASCII; converted tokens exempt from minimum. **(E)** (fingerprint uses ciphertext-independent HMAC of the plain value). |
| `events` | `List<String>` | ≥ 1 entry. For non-Generic presets each must be in the preset's known list; Generic: free text, 1–100 chars `[A-Za-z0-9_.:\- ]`. **(E)** |
| `refPattern` | `String` (nullable) | Optional glob: `*` (no `/`), `**` (any), `?`; ≤ 255 chars. **(E)** |
| `mappings` | `List<ParameterMapping>` | ≤ 50 rows. Pre-filled from preset on creation. **(E)** |
| `alsoStart` | `List<String>` | Job full names, ≤ 50, no duplicates, not the hook's own job. Unresolvable names allowed at save (warning), skipped at runtime. **(E)** |
| `callbackUrl` | `String` (nullable) | Absolute `http`/`https` URL, ≤ 2048 chars. **(E)** |
| `allowedCallbackDestinations` | `List<String>` | Entries `scheme://host[:port]` (no path), ≤ 20. **(E)** |
| `requireTimestamp` | `boolean` | Generic only (ignored otherwise). Default `false`. **(E)** |
| `enabled` | `boolean` | Default `true` on create; `false` for copies and XML-imported collisions. **(E)** |
| `owner` | `String` (user ID) | See ownership rules (§7). Exported (ID + display name). Not directly settable except by `Jenkins.ADMINISTER`. |

**Relationships**: belongs to exactly one Job (via `WebhookJobProperty`); has one `HookState` sidecar, one `DeliveryStore`, one `RejectedAttemptLog`, one `DuplicateRegister`.

**Validation at save** (UI/CLI/REST): FR-002 ≤ 20 hooks per job; FR-010 resulting owner holds `Item.BUILD` on the job and on every *resolvable* also-start job — refusal message names the job and permission (`Messages.Webhook_OwnerLacksPermission(user, job, "Build")`).

### 1.1 ParameterMapping — `jenkins.webhooks.ParameterMapping`

| Field | Type | Rules |
|---|---|---|
| `parameter` | `String` | `[A-Za-z_][A-Za-z0-9_.\-]*`, ≤ 100 chars; or reserved `callback_url`. Unique within the hook. |
| `path` | `String` | Path grammar: `$` ( `.name` \| `[n]` \| `['name']` )*, ≤ 500 chars; validated by `JsonPath.parse`. |

Preset defaults (prefilled; editable):

| Preset | `BRANCH` | `GIT_SHA` | `SENDER` | other |
|---|---|---|---|---|
| GitHub | `$.ref` | `$.after` | `$.sender.login` | — |
| GitLab | `$.ref` | `$.checkout_sha` | `$.user_username` | — |
| Bitbucket Cloud | `$.push.changes[0].new.name` | `$.push.changes[0].new.target.hash` | `$.actor.nickname` | — |
| Generic | `$.ref` | `$.sha` | `$.sender` | `callback_url ← $.callback_url` |

### 1.2 WebhookPreset — `jenkins.webhooks.WebhookPreset` (enum, behaviour only)

| Preset | Auth header | Event source | Delivery-ID header | Ref path | Query params honoured |
|---|---|---|---|---|---|
| `GITHUB` | `X-Hub-Signature-256` (HMAC body) | `X-GitHub-Event` | `X-GitHub-Delivery` | `$.ref` | no |
| `GITLAB` | `X-Gitlab-Token` (equals) | `X-Gitlab-Event` | `X-Gitlab-Event-UUID` | push/tag: `$.ref`; MR: `$.object_attributes.target_branch` | no |
| `BITBUCKET_CLOUD` | `X-Hub-Signature` (HMAC body) | `X-Event-Key` | `X-Request-UUID` | `$.push.changes[0].new.name` | no |
| `GENERIC` | `X-Jenkins-Signature` (HMAC ts\nquery\nbody), optional `X-Jenkins-Timestamp` | body `$.event`, default `trigger` | `X-Jenkins-Delivery` | `$.ref` | yes |

Known events — GitHub: `push`, `pull_request`, `release`, `workflow_dispatch`, `create`, `delete`, `tag_push`… (full list in `WebhookPreset`); GitLab: `Push Hook`, `Tag Push Hook`, `Merge Request Hook`, `Pipeline Hook`, `Release Hook`, …; Bitbucket Cloud: `repo:push`, `pullrequest:created`, `pullrequest:updated`, `pullrequest:fulfilled`, ….

## 2. WebhookJobProperty — `jenkins.webhooks.WebhookJobProperty`

`JobProperty<Job<?, ?>>`, hidden (no config page); `reconfigure()` returns `this`. Holds `List<Webhook> hooks` (0–20 via UI/CLI/REST; XML imports beyond 20 are kept but forced disabled — contracts/configuration.md). Added on first hook creation; removed when the last hook is deleted. `setOwner(job)` performs XML-channel normalization (§7) when `Items.currentlyUpdatingByXml()`.

## 3. HookState (sidecar) — `jenkins.webhooks.history.HookHistory`

File `<job root>/webhooks/<hook-id>/hook-history.xml`. Not part of `config.xml` (cannot be forged by import).

| Field | Type | Notes |
|---|---|---|
| `createdBy` / `createdAt` | user ID / `Instant` | FR-003 |
| `lastEditedBy` / `lastEditedAt` | user ID / `Instant` | FR-003 |
| `entries` | `List<HookHistoryEntry>` | Last 200 kept |

`HookHistoryEntry`: `type` ∈ {`CREATED`, `EDITED`, `SECRET_REGENERATED`, `OWNERSHIP_CHANGED`, `ENABLED`, `DISABLED`, `IMPORTED`, `COPIED`, `CONVERTED`}, `user`, `time`, `changedFields: List<String>` (field names only, never values for `secret`), `fromOwner`, `toOwner`, `note` (e.g. "disabled: owner `bob` lacks Build on `svc-ledger`").

## 4. Delivery — `jenkins.webhooks.history.Delivery`

Files `<job root>/webhooks/<hook-id>/deliveries/<seq>.xml` (metadata) and `<seq>.body` (raw body, gzip-compressed). `seq` is a per-hook monotonically increasing long. `@ExportedBean` — summary at depth 0, details at depth ≥ 1.

| Field | Type | Notes |
|---|---|---|
| `seq` | `long` | Storage key / ordering |
| `id` | `String` | Sender's ID (≤ 200 chars, else truncated + hashed), generated UUID, or `<original>-r<n>` |
| `hookId` | `String` | |
| `receivedAt` | `Instant` | |
| `sourceIp` | `String` | `request.getRemoteAddr()` |
| `event` | `String` | |
| `state` | `DeliveryState` | see §4.1 |
| `outcome` | `Outcome` | `TRIGGERED`, `FILTERED`, `DUPLICATE`, `DISABLED`, `FAILED` (rejected attempts are §5) |
| `reason` | `String` | Human-readable, e.g. "ref `refs/heads/feature/x` does not match `refs/heads/main`" |
| `headers` | `List<HeaderEntry{name, value, masked, verified}>` | Masked at persistence (R-9) |
| `queryString` | `String` | With `token` parameter values masked |
| `bodySize` | `long` | |
| `contentType` | `String` | |
| `mappedParameters` | `List<MappedParameter{name, value, source(BODY/QUERY/DEFAULT), note}>` | notes: path not found, truncated, value rejected |
| `ignoredQueryParameters` | `List<String>` | Non-Generic presets |
| `actingUser` | `String` | Owner, or redelivering user |
| `builds` | `List<BuildRef{job, number, queueId, url}>` | Linked |
| `skipped` | `List<SkippedTarget{job, reason}>` | "job not found", "owner `alice` lacks Build on `svc-billing`", "job is disabled" |
| `callback` | `CallbackOutcome` (nullable) | see §6 |
| `redeliveryOf` | `String` (nullable) | Original delivery ID |
| `redeliveryCount` | `int` | On the original, to generate `-r<n>` |

**Retention**: newest `historySize` (default 500) per hook; older metadata + body files deleted on append (FR-040). Deleting a hook deletes its directory (FR-042).

### 4.1 Delivery state transitions

```text
          (request thread)                         (worker)
  RECEIVED ──auth ok, claim ok──► QUEUED ──► PROCESSING ──► COMPLETED(outcome)
     │                              │                         │
     │ claim exists                 │ hook disabled           └─► callback: NONE | PENDING → SENT | FAILED | REFUSED
     └──► COMPLETED(DUPLICATE)      └──► COMPLETED(DISABLED)
```

- Authentication failure never creates a Delivery (→ `RejectedAttempt`).
- `PROCESSING` survives restart; recovery schedules only targets lacking a `WebhookDeliveryAction` marker (R-11).
- Outcome rules: invalid body or every target skipped → `FAILED`; event/ref mismatch → `FILTERED` (reason names actual and expected); ≥ 1 build scheduled → `TRIGGERED`.
- Redeliver allowed only when `outcome ∈ {TRIGGERED, FILTERED, DUPLICATE, DISABLED, FAILED}` (i.e. any stored Delivery); a new Delivery enters at `QUEUED`, bypassing auth and duplicate claim.

## 5. RejectedAttempt — `jenkins.webhooks.receive.RejectedAttemptLog`

File `<job root>/webhooks/<hook-id>/rejected.xml`; ring buffer of 100; ≤ 10 stored per minute per hook; `suppressedCount` counter.

| Field | Type |
|---|---|
| `time` | `Instant` |
| `sourceIp` | `String` |
| `headerNames` | `List<String>` |
| `bodySize` | `long` |
| `reason` | `String` — "missing signature header", "signature mismatch", "timestamp outside allowed window", "payload too large" |

Rejected attempts expose no body, no header values, and no Redeliver action.

## 6. CallbackOutcome / PendingCallback — `jenkins.webhooks.callback`

`CallbackOutcome` (stored on Delivery): `url`, `source` (`DELIVERY` | `HOOK`), `status` (`PENDING`, `SENT`, `FAILED`, `REFUSED`, `REDIRECT_NOT_FOLLOWED`), `httpStatus`, `latencyMillis`, `attempts` (1–4), `responseExcerpt` (≤ 4096 bytes), `error`.

`PendingCallback` (file `$JENKINS_HOME/webhooks/callbacks/<uuid>.xml`, survives restart — FR-039): `jobFullName`, `hookId`, `deliveryId`, `deliverySeq`, `url`, `targets: List<{jobFullName, queueId, runId, result}>`, `nextAttemptAt`, `attempt`. Deleted after final send outcome is written to the Delivery.

State: `WAITING_FOR_BUILDS → READY → SENDING → (RETRY_WAIT → SENDING)* → DONE`.

## 7. Ownership rules (applied by `OwnershipGuard`)

| Channel | New hook | Known hook, execution fingerprint unchanged | Known hook, fingerprint changed | Hook ID owned by another job / job copy |
|---|---|---|---|---|
| Webhooks UI / CLI / REST | owner := actor | owner unchanged (name-only edit) | owner := actor (if ≠ owner), history `OWNERSHIP_CHANGED` | n/a |
| XML channels (config.xml, update-job, create-from-XML, Job DSL, CasC) | owner := submitter | owner := registry owner (submitted value ignored) | owner := submitter | new ID + new secret, owner := submitter, disabled |
| Copy job | — | — | — | new ID + new secret, owner := copier, disabled |
| Actor holds `Jenkins.ADMINISTER` (incl. SYSTEM) | submitted owner kept (must be an existing user ID) | submitted owner kept | submitted owner kept | ID/secret still regenerated on collision/copy |

After the owner is resolved, FR-010 applies: UI/CLI/REST → save refused; XML channels → hook saved disabled with a history note.

## 8. WebhookRegistry (in memory) — `jenkins.webhooks.WebhookRegistry`

`ConcurrentHashMap<String hookId, Entry{jobFullName, owner, fingerprint}>`; rebuilt from all jobs at startup; updated only by `OwnershipGuard` and lifecycle listeners (rename/move/delete). Processing refuses hooks whose current fingerprint ≠ registry fingerprint.

## 9. DuplicateRegister — `jenkins.webhooks.receive.DuplicateRegister`

File `<job root>/webhooks/<hook-id>/delivery-ids.log` — lines `epochMillis\tdeliveryId`. In-memory map per hook; `claim(id)` = atomic `putIfAbsent`. Retention: compacted daily, entries older than 8 days dropped (≥ 7 days guaranteed).

## 10. InboxEntry — `jenkins.webhooks.receive.DeliveryInbox`

File `$JENKINS_HOME/webhooks/inbox/<seq>-<hookId>.xml`: `hookId`, `deliveryId`, `receivedAt`, `sourceIp`, `event`, masked headers, raw query string, `body` (base64, ≤ 5 MB), `verified=true`, `redelivery{originalId, actingUser}` (nullable). Capacity 10,000 → `503`. Deleted after the Delivery reaches `COMPLETED`.

## 11. WebhookConfiguration — `jenkins.webhooks.WebhookConfiguration`

`GlobalConfiguration`, `@Symbol("webhooks")`, file `$JENKINS_HOME/jenkins.webhooks.WebhookConfiguration.xml`.

| Field | Type | Default | Range |
|---|---|---|---|
| `workerCount` | int | 4 | 1–64 |
| `historySize` | int | 500 | 10–10,000 |
| `callbackTimeoutSeconds` | int | 10 | 1–120 |
| `callbackAllowedHosts` | `List<String>` | empty (no instance-wide restriction) | hostnames or `*.suffix` |
| `allowLinkLocalCallbacks` | boolean | false | — |

## 12. Build-side types (public API, `@since TODO`)

- `WebhookCause extends Cause.UserIdCause` — `hookId`, `hookName`, `deliveryId`, `sourceIp`; persisted in `build.xml`.
- `WebhookDeliveryAction extends InvisibleAction implements Queue.QueueAction` — `hookId`, `deliveryId`, `jobFullName` (hook's job); used for exactly-once recovery, callback tracking and linking build → delivery.

## 13. WebhookMetrics (in memory) — `jenkins.webhooks.metrics.WebhookMetrics`

`deliveriesPerMinute{outcome}`, `rejectedPerMinute`, `acceptLatencyMillis{p50,p99}`, `waitingDeliveries`, `deliveryToBuildStartMillis{p50,p99}`, `callbackSuccessRate` (5-minute window), `callbacksPending`. Reset on restart.

## On-disk layout summary

```text
$JENKINS_HOME/
├── jenkins.webhooks.WebhookConfiguration.xml
├── webhooks/
│   ├── inbox/<seq>-<hookId>.xml
│   └── callbacks/<uuid>.xml
└── jobs/<job>/                       # (or nested folder path)
    ├── config.xml                    # WebhookJobProperty → hooks (secret encrypted)
    └── webhooks/<hook-id>/
        ├── hook-history.xml
        ├── delivery-ids.log
        ├── rejected.xml
        └── deliveries/<seq>.xml, <seq>.body
```
