# Data Model: Inbound Webhook Triggers

Decisions are referenced as R*n* ([research.md](research.md)). All types live in `jenkins.triggers.webhook`.

## Hook (`Webhook`, in `config.xml` via `WebhookJobProperty`)

| Field | Type | Rules |
|---|---|---|
| `id` | 32 hex characters (128 random bits) | Unique per controller; immutable |
| `name` | string | Required, trimmed, 1–100 characters, unique in the job |
| `preset` | `GITHUB`, `GITLAB`, `BITBUCKET_CLOUD`, `GENERIC` | Immutable |
| `secret` | envelope (R3) or absent | Absent or invalid: every delivery is rejected. Generated: 32 random bytes as hex. Pasted: GitLab only, ≥ 16 characters. Exception (FR-050): converting "Trigger builds remotely" may keep the old token as the secret of a Generic hook, also ≥ 16 characters |
| `owner` | user ID | Creator at creation; changed only by **Take ownership** or an administrator |
| `events` | set of strings | Offered by the preset; free text for Generic. Empty matches nothing |
| `refPattern` | string or empty | ≤ 255 characters; `*`, `**` |
| `mappings` | list of (`parameter`, `path`) | Unique parameter names; path must parse. `callback_url` is a permitted reserved row, never a build parameter |
| `alsoStart` | list of (`entryId`, `fullName`, `detached`) | No duplicates; own job ignored (R13) |
| `callbackUrl` | URL or empty | `http`/`https`, no user info |
| `approvedCallbackDestinations` | set of `scheme://host[:port]` | Default: that of `callbackUrl`, or none. Compared after normalising case and default port |
| `enabled` | boolean | |
| `createdBy`, `createdAt`, `editedBy`, `editedAt` | user ID, time | Server-maintained; uploaded values ignored |

At most 20 hooks per job.

### Who may change what

*Entitled* = Item/Configure on the job **and** Item/Build on it and on every **also start** job of the resulting hook.

| Operation | Requires |
|---|---|
| Create, enable, take ownership, set/regenerate secret, generate signed URL, change events, pattern, mappings, callback settings, or add **also start** jobs | Entitled |
| Rename, disable, delete, only remove **also start** jobs | Item/Configure |
| Assign another user as owner | Overall/Administer |
| View hook, deliveries, changes | Item/Read |
| Redeliver | Item/Build on the hook's job, plus on each **also start** job for it to start |

An edit combining both kinds needs the stricter one.

### Lifecycle

- Create → enabled, with secret, shown once.
- Copied, or uploaded with an ID in use elsewhere → new ID, acting user as owner, no secret, disabled.
- Regenerate secret → old secret and all signed URLs are invalid at once.
- Delete, or delete the job → index entry, waiting deliveries and history are removed.

## Change entry (`changes.xml`)

`time`, `user`, `type` (`created`, `edited`, `secret regenerated`, `ownership taken`), `fields` (names only, never values). Latest 200. Enabling and disabling are `edited: enabled`.

## Delivery (`deliveries/<seq>.xml` + `<seq>.payload`)

| Field | Notes |
|---|---|
| `seq` | Server-generated; the only file-name component |
| `deliveryId` | ≤ 200 characters inbound; generated if absent; `<original>-r<n>` for redeliveries |
| `receivedAt`, `sourceIp`, `event` | |
| `state` | `RECEIVED`, `STARTING`, `DONE` |
| `outcome`, `reason` | `triggered`, `filtered`, `duplicate`, `disabled`, `failed`; `received` until final |
| `targets` | list of Target |
| `redeliveryOf`, `requestedBy`, `permittedEntries` | Redeliveries only |
| `callback` | Callback or absent |
| *payload (encrypted)* | Headers without credential values, query without `url_signature`, exact body, mapped values |

Header values removed before storage: `X-Hub-Signature-256`, `X-Hub-Signature`, `X-Gitlab-Token`, `X-Jenkins-Signature`, `Authorization`, `Proxy-Authorization`, `Cookie`. Names and the verification result are kept. On display, values mapped to a password parameter of any target (at receipt or now) and occurrences of the hook secret are masked in headers, query, body, parameters and reasons.

### State transitions

```text
authentic ─┬─ hook disabled ─────────────────────────► DONE disabled
           ├─ ID too long / not JSON ────────────────► DONE failed      (400)
           ├─ backlog full ──────────────────────────► nothing recorded (503)
           ├─ ID already accepted ───────────────────► DONE duplicate
           └─ RECEIVED ─┬─ event/ref does not match ─► DONE filtered
                        └─ STARTING ─┬─ ≥1 started ──► DONE triggered
                                     ├─ none started ► DONE failed
                                     └─ restart ─────► DONE failed (interrupted)
```

## Target

`entryId` (empty for the hook's own job), `jobFullName`, `queueId`, `buildNumber`, `result`, `status` (`QUEUED`, `RUNNING`, `COMPLETED`, `NOT_STARTED`), `reason`. Cancelled in queue: `COMPLETED` with `ABORTED`. Hidden from viewers who cannot see the job: name, link, number, result and reason; "1 job you cannot see" remains.

## Callback

`url`, `source` (`QUERY`, `MAPPING`, `HOOK`), `state` (`WAITING`, `PENDING`, `SENT`, `FAILED`, `NOT_SENT`), `attempts`, `statusCode`, `latencyMillis`, `responseExcerpt` (≤ 4 KB), `reason`. Created only if at least one build started. `WAITING → PENDING` when all targets have ended; then `SENT`, `FAILED` or `NOT_SENT`. An unapproved address gives `NOT_SENT` with no fallback.

## Rejected request (`rejected.xml`)

`time`, `sourceIp`, `claimedEvent` and `claimedId` (≤ 200 characters each), `reason`. Latest 50 per hook. No body or proof; not redeliverable.

## Accepted-ID ledger (`accepted-ids`)

SHA-256 digest of the ID and time. Kept while in the history and at least 24 h; compacted by atomic replacement.

## On builds

- `WebhookCause`: hook ID and name, delivery ID, source IP, requester. Equality on hook and delivery.
- `WebhookIdentityAction`: owner ID (R9).

## Global configuration (`WebhookGlobalConfiguration`, symbol `webhooks`)

| Field | Default | Range |
|---|---|---|
| `workers` | 4 | 1–64 |
| `historySize` | 500 | 1–10,000 |
| `callbackTimeoutSeconds` | 10 | 1–120 |
| `allowedPrivateHosts` | empty | Exact host names or IP literals; no wildcards |

System property `jenkins.webhooks.enabled` (default `true`), read at startup.
