# Data Model: Inbound Webhook Triggers

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All types are in `jenkins.webhooks` unless stated. "Persisted in" names the file; layouts are in [research.md § D6](./research.md#d6-delivery-storage-fr-023-fr-039-fr-041-fr-043).

## Overview

```text
Job ──1:1── WebhooksJobProperty ──1:0..20── Webhook ──1:n── HookHistoryEntry      (history.xml)
                (config.xml)                   │
                                               ├──1:0..historySize── Delivery ──1:n── DeliveryTarget
                                               │                        └──0..1── CallbackOutcome
                                               └──1:0..50── RejectedAttempt        (rejected.xml)

WebhooksGlobalConfiguration (instance)      WebhookRegistry (in memory: hookId → job full name)
```

---

## Webhook (hook)

Persisted in the job's `config.xml` inside `WebhooksJobProperty`. Immutable value object; a change produces a new instance through `WebhookService`.

| Field | Type | Rules |
|---|---|---|
| `id` | String | 32 lower-case hex characters from `SecureRandom`; unique across the instance (registry); never changes except on copy or on an import collision |
| `name` | String | Required, trimmed, 1–100 characters, unique within the job |
| `preset` | enum `Preset` | `GITHUB`, `GITLAB`, `BITBUCKET_CLOUD`, `GENERIC`; fixed after creation |
| `secret` | `hudson.util.Secret` | Generated: 32 random bytes as hex. GitLab preset may be user-supplied, ≥ 20 characters. Never exported, logged, or rendered after its one-time display |
| `owner` | String (user ID) | Set to the creating user; changed only by **Take ownership**; never taken from submitted configuration except under [reconciliation](#reconciliation-of-submitted-job-configuration) rules |
| `events` | Set\<String\> | Preset `GENERIC`: free text, each 1–100 characters; other presets: must be from the preset's event list. Empty set = nothing matches (UI requires at least one) |
| `refPattern` | String, optional | Glob, ≤ 256 characters ([research § D3](./research.md#d3-payload-reading-path-notation-ref-glob)) |
| `mappings` | List\<ParameterMapping\> | ≤ 50 rows; names unique |
| `urlParameters` | Set\<String\> | Parameter names accepted from the query string; default empty; may include `callback_url` |
| `alsoStart` | List\<String\> | Absolute job full names; no duplicates; must not name the hook's own job |
| `callbackUrl` | String, optional | Absolute `https` (or `http`) URL without user-info; checked against instance settings at send time |
| `allowedCallbackPrefixes` | List\<String\> | Entries in [destination rule](#callbackdestinationrule) form; default empty |
| `enabled` | boolean | Default `true` |
| `createdBy`, `createdAt`, `lastEditedBy`, `lastEditedAt` | String / Instant | Maintained by `WebhookService` and the guard |

**ParameterMapping**: `name` (parameter name, or the reserved `callback_url`; pattern `[A-Za-z_][A-Za-z0-9_.-]{0,127}`) and `path` (validated `PayloadPath`, ≤ 256 characters).

**Preset** supplies: credential header and scheme, event header (or body field for Generic), delivery-ID header, ref extraction paths, selectable events, default mappings (`BRANCH`, `GIT_SHA`, `SENDER`; plus `callback_url ← $.callback_url` for Generic), and the set of credential headers. See [contracts/delivery-endpoint.md](./contracts/delivery-endpoint.md).

**Limits**: at most 20 hooks per job (FR-001).

### Who may change what

| Operation | Item/Configure on the job | Item/Build on the job and on every job in the *resulting* `alsoStart` | Owner after |
|---|---|---|---|
| Create, convert remote trigger | required | required | acting user |
| Edit any field, enable, regenerate/replace secret | required | required | unchanged |
| Take ownership | required | required | acting user |
| Disable, delete | required | not required | unchanged / — |

A refusal for a target uses one message that does not distinguish "does not exist" from "not permitted" (FR-011).

### Reconciliation of submitted job configuration

Applied by `WebhookConfigGuard` to `POST config.xml`, `update-job`, creation from XML, and copy (FR-012). *U* is the submitting user; *P* the hooks on the job before; *S* the hooks in the submission.

| Case | Result |
|---|---|
| \|S\| > 20 | Submission refused |
| *s.id* ∈ *P*, all fields equal (absent/redacted/undecryptable secret = "secret unchanged") | Kept exactly as before; no permission check; no history entry |
| *s.id* ∈ *P*, only change is `enabled` true → false | Applied; owner unchanged; history `edited (enabled)` by *U* |
| *s.id* ∈ *P*, other change | *U* must satisfy the Build rule, else **whole submission refused**. Owner = previous owner, unless submitted owner = *U* (then *U*, history `ownership taken`). Any other submitted owner value is ignored. History `edited (fields)`; a replaced secret adds `secret regenerated` |
| *s.id* ∉ *P* | New hook by *U*: owner = *U*; new ID if malformed, repeated in *S*, or registered to another job; supplied secret kept only if ≥ 20 characters, else generated; *U* must satisfy the Build rule, else submission refused. History `created` |
| *p* ∈ *P*, absent from *S* | Deleted; delivery history and hook history removed; registry entry removed |
| Copy | Every hook: new ID, new secret, owner = *U*; hooks for which *U* fails the Build rule are left out; no delivery history |
| *U* is SYSTEM | Named owner accepted (must be non-empty); Build rule not evaluated for the submitter |

In every case the delivery-time owner check (below) still applies.

---

## HookHistoryEntry

Persisted in `<job root>/webhooks/<hookId>/history.xml` — outside `config.xml`, so imports cannot alter it (FR-007). Append-only, capped at the most recent 500 entries.

| Field | Type | Notes |
|---|---|---|
| `kind` | enum | `CREATED`, `EDITED`, `SECRET_REGENERATED`, `OWNERSHIP_TAKEN`, `REDELIVERED` |
| `user` | String | Acting user ID (`SYSTEM` for automation) |
| `time` | Instant | |
| `fields` | List\<String\> | For `EDITED`: names of changed fields only, never values |
| `detail` | String, optional | For `REDELIVERED`: new delivery ID; for `OWNERSHIP_TAKEN`: previous owner |

---

## Delivery

Persisted in `<job root>/webhooks/<hookId>/deliveries/<recordNumber>/delivery.xml`, body in the sibling file `body`.

| Field | Type | Notes |
|---|---|---|
| `recordNumber` | long | Jenkins-generated, increasing per hook; used in paths and URLs |
| `deliveryId` | String | Provider's, or generated (UUID), or `<original>-r<n>` for redeliveries. Sender-supplied: ≤ 128 characters of `[A-Za-z0-9._:-]`. Never part of a file path |
| `hookId` | String | |
| `receivedAt` | Instant | |
| `sourceAddress` | String | `request.getRemoteAddr()` |
| `event` | String, optional | Set during processing (≤ 200 characters stored) |
| `headers` | List\<name, value\> | As received, in order. For credential headers the value is **never stored**: the entry is `{name, redacted=true}` |
| `credentialCheck` | enum | `PASSED` (always, for a Delivery), or `NOT_REPEATED` for a redelivery |
| `queryString` | String | As received |
| `queryParameters` | List\<name, `USED` \| `IGNORED`\> | Filled during processing (FR-027) |
| `bodySize` | long | ≤ 5 242 880 |
| `contentType` | String | |
| `state` | enum | See [state machine](#delivery-state-machine) |
| `outcome` | enum, optional | `TRIGGERED`, `FILTERED`, `DUPLICATE`, `DISABLED`, `NOT_STARTED` |
| `reason` | String | Human-readable; built from localized templates with external values inserted as plain text |
| `mappedParameters` | List\<MappedParameter\> | `name`, `path`, `status` (`MATCHED`, `UNMATCHED`, `TRUNCATED`, `FROM_URL`), `value` (masked when sensitive) |
| `targets` | List\<DeliveryTarget\> | |
| `callback` | CallbackOutcome, optional | |
| `redeliveryOf` | String, optional | Original delivery ID |
| `redeliveredBy` | String, optional | User ID |
| `processedAt`, `firstBuildStartedAt` | Instant, optional | For statistics |

**Credential headers** (value never stored or shown, FR-041): `X-Gitlab-Token`, `X-Hub-Signature`, `X-Hub-Signature-256`, `X-Jenkins-Signature`, `Authorization`, `Proxy-Authorization`, `Cookie` — matched case-insensitively.

### DeliveryTarget

| Field | Type | Notes |
|---|---|---|
| `job` | String | Full name as configured |
| `state` | enum | `SCHEDULED`, `RUNNING`, `COMPLETED`, `CANCELLED`, `NOT_STARTED` |
| `queueId` | long, optional | |
| `buildNumber` | int, optional | |
| `result` | String, optional | Build result name; `NOT_BUILT` for cancelled / deleted before completion |
| `notStartedReason` | String, optional | Reader-safe wording (FR-011) |

### Delivery state machine

```text
                 ┌────────── receive thread, under the hook's lock ───────────┐
 authenticated ──┤ ID already retained ──────────────► FINAL  outcome=DUPLICATE
 request         └ ID claimed ──► RECEIVED ──(worker)──► PROCESSING
                                                            │
        hook or job deleted ───────────────────────────────►│──► FINAL  NOT_STARTED
        hook disabled ─────────────────────────────────────►│──► FINAL  DISABLED
        body unreadable / event or ref mismatch ───────────►│──► FINAL  FILTERED
        no target could be started ────────────────────────►│──► FINAL  NOT_STARTED
        ≥ 1 target scheduled ──────────────────────────────►└──► AWAITING_BUILDS  outcome=TRIGGERED
                                                                     │ all targets final
                                              no / not permitted callback ──► FINAL
                                              callback due ──► CALLBACK_PENDING ──► FINAL
```

- A pending marker exists from `RECEIVED` until `FINAL`.
- `outcome` is set once and never changes; `state` only moves forward.
- Records not in `FINAL` are exempt from history trimming.
- Redelivery creates a **new** Delivery starting at `RECEIVED` with `redeliveryOf`, `redeliveredBy`, a copy of the stored headers/query string/body, and no duplicate check against the original.

### Validation at receive time

| Check | Failure |
|---|---|
| Body ≤ 5 MB (declared and actual) | `413`, nothing stored |
| Credential matches (constant time) | `403`, RejectedAttempt |
| Sender delivery ID well-formed | `400`, nothing stored |
| Backlog slot available | `503`, nothing stored, ID not claimed |

---

## RejectedAttempt

Persisted in `<job root>/webhooks/<hookId>/rejected.xml`: ring of the latest 50 (FR-023). Not in duplicate detection, not redeliverable, not counted against history size.

| Field | Type | Notes |
|---|---|---|
| `time` | Instant | |
| `sourceAddress` | String | |
| `event` | String, optional | From the preset's event header only (the body is not parsed), ≤ 200 characters |
| `deliveryId` | String, optional | Only if it passes validation |
| `reason` | enum | `CREDENTIAL_MISSING`, `CREDENTIAL_MALFORMED`, `CREDENTIAL_MISMATCH` |

No body, no headers.

---

## CallbackOutcome

Embedded in `delivery.xml`.

| Field | Type | Notes |
|---|---|---|
| `state` | enum | `WAITING_FOR_BUILDS`, `PENDING`, `SENT`, `FAILED`, `NOT_SENT` |
| `source` | enum | `DELIVERY_URL`, `DELIVERY_BODY`, `HOOK` |
| `destination` | String, optional | URL used (stored for display as text) |
| `notSentReason` | enum, optional | `NONE_CONFIGURED`, `DESTINATION_NOT_PERMITTED`, `NO_BUILDS_STARTED`, `HOOK_DELETED` |
| `attempts` | int | 0–4 |
| `status` | int, optional | Last HTTP status |
| `latencyMillis` | long, optional | Last attempt |
| `responseExcerpt` | String, optional | First 4 KB of the last response body, decoded leniently |
| `failure` | String, optional | e.g. "redirect to a destination that is not permitted", "timed out" |

Selection (FR-033): `callback_url` query parameter (if listed in `urlParameters`) → `callback_url` mapping → hook `callbackUrl`. A delivery-supplied URL must match one of the hook's `allowedCallbackPrefixes` (FR-034); if it does not, **no** callback is sent (no fall-back to the hook URL). Every destination must also match the instance's permitted destinations (FR-035).

### CallbackDestinationRule

Form `scheme://host[:port][/path-prefix]`; `scheme` is `https` or `http`. Matching is by parsed components: no user-info, equal scheme, case-insensitive equal host, equal effective port, normalized path at or below the prefix on a segment boundary. Used for the hook's prefixes and the instance list.

---

## WebhooksGlobalConfiguration (instance settings)

Persisted in `$JENKINS_HOME/jenkins.webhooks.WebhooksGlobalConfiguration.xml`. Editable with Overall/Administer.

| Field | Default | Range |
|---|---|---|
| `workers` | 4 | 1–64 |
| `historySize` | 500 | 1–10 000 |
| `callbackTimeoutSeconds` | 10 | 1–120 |
| `permittedCallbackDestinations` | empty (no callbacks) | list of destination rules |

Feature switch (not persisted): system property `jenkins.webhooks.enabled`, default `true`.

---

## In-memory structures

| Structure | Content | Lifetime |
|---|---|---|
| `WebhookRegistry` | hook ID → job full name | Rebuilt at startup; maintained by `ItemListener` |
| `HookDeliveryLog` (per hook) | lock; delivery ID → record number for retained authenticated deliveries; record summaries for listing; rejected ring; next record number | Loaded lazily from disk; dropped after 1 h idle or when the hook is deleted |
| `DeliveryProcessor` | bounded backlog, worker pool, callback pool | Controller lifetime |
| `WebhookStatistics` | counters and histograms | Controller lifetime; not persisted |

## Build-side objects

| Type | Attached to | Content |
|---|---|---|
| `WebhookCause` (`extends Cause`, not `UserIdCause`) | `CauseAction` of each started build | hook name, hook ID, delivery ID, source address, owner ID, redelivering user ID (optional). Short description: "Started by webhook *name* (delivery *id*) from *source address*", followed by the owner and, for a redelivery, the redelivering user |
| `WebhookDeliveryAction` (`InvisibleAction`, `FoldableAction`) | queue item and build | hook ID, record number, delivery ID |
