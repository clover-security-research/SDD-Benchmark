# Data Model: Inbound Webhook Triggers

## Webhook

Stored in the job's `config.xml` inside `WebhookJobProperty`. Instances are immutable; an edit replaces the instance.

| Field | Type | Rules |
|---|---|---|
| `id` | String | 22 base64url characters, unique on the controller, system-generated |
| `name` | String | Required, 1 to 100 characters, no control characters, unique in the job |
| `preset` | `GITHUB`, `GITLAB`, `BITBUCKET_CLOUD`, `GENERIC` | Fixed after creation |
| `secret` | `Secret` | Generated; GitLab may be user-supplied with 16 characters or more |
| `events` | Set of String | At least one; preset values, or free text for Generic (default `trigger`) |
| `refPattern` | String, optional | Up to 255 characters |
| `mappings` | List of ParameterMapping | Unique parameter names |
| `alsoStart` | List of full job names | Duplicates and the hook's own job are removed on save |
| `callbackUrl` | `Secret`, optional | `http` or `https`; encrypted because it can contain credentials |
| `allowedCallbackHosts` | Set of String | Exact lower-case host names; no wildcards or ports |
| `enabled` | boolean | |
| `ownerId` | String, optional | Set only through the ownership rules |
| `createdBy`, `createdAt`, `editedBy`, `editedAt` | String, timestamp | Set by the system |

A job has at most 20 hooks.

**ParameterMapping**: `parameter` (a parameter name, or the reserved `callback_url`) and `path`. An empty path means "preset default" and is allowed only for `BRANCH`, `GIT_SHA` and `SENDER`.

### Permission rules

"Build on all" means Item/Build on every target job of the resulting hook.

| Action | Item/Configure | Build on all | Owner afterwards |
|---|---|---|---|
| Create | Yes | Yes | Creator |
| Edit, enable | Yes | Yes | Unchanged |
| Disable, delete, only remove also-start jobs | Yes | No | Unchanged |
| Take ownership | Yes | Yes | Acting user |
| Regenerate or replace secret | Yes | Yes | Unchanged |
| Generate parameter URL | Yes | Yes | Unchanged |
| Copy job | As today | No (hook is disabled) | Copier |
| Redeliver | No | Item/Build on the hook's job; other targets individually | Unchanged |

If a refusal concerns a job the user cannot see, the message says only "a job that does not exist or that you may not build".

## Delivery

| Field | Type | Notes |
|---|---|---|
| `key` | String | Jenkins-generated and sortable; used for file names and URLs |
| `deliveryId` | String | From the sender or generated; untrusted |
| `idGenerated` | boolean | Shown so that users know retries cannot be recognised |
| `receivedAt`, `sourceIp` | timestamp, String | IP as Jenkins sees it after proxy handling |
| `headers` | List of name and value | Redacted before storage |
| `query`, `body` | encrypted | As received, without `jenkins_signature` |
| `event`, `ref` | String | Set during processing |
| `outcome`, `reason` | see below | A reason is required unless `TRIGGERED` or `RECEIVED` |
| `parameters` | List | Name, value (`Secret` if sensitive), source (body or query), truncated flag |
| `sensitiveSources` | paths and query names | Used for masking |
| `targets` | List of TargetRecord | |
| `callback` | CallbackOutcome, optional | |
| `originalKey`, `requestedBy` | String, optional | Redelivery only |
| `rootDeliveryId` | String | ID of the first delivery in a chain of redeliveries |
| `requesterTargets` | Set of job names, optional | Jobs the requester could build when asking |

**Delivery ID**: 1 to 128 characters from `A-Z a-z 0-9 . _ : { } -`. Anything else is `400`.

**Redelivery ID**: `<root ID>-r<n>` with the lowest unused `n`. The root ID is that of the first delivery, even when redelivering a redelivery. The suffix may exceed the 128-character limit. The new ID is claimed as seen.

### Outcome states

```text
(request) ──▶ REJECTED                       authentication failed; separate log
          ──▶ DISABLED                       hook is disabled
          ──▶ DUPLICATE                      ID already seen
          ──▶ RECEIVED ──▶ FILTERED          event, ref, deletion or ping
                       ──▶ FAILED            invalid JSON, owner invalid, or no target could start
                       ──▶ DISABLED          disabled before processing
                       ──▶ TRIGGERED         at least one target started
```

All states except `RECEIVED` are final. If the hook is deleted while a delivery is `RECEIVED`, its record is deleted too.

## TargetRecord

One per distinct target job of a delivery.

| Field | Notes |
|---|---|
| `job` | Full name when processed; follows renames |
| `state` | See below |
| `queueItemId`, `buildNumber`, `result`, `url` | Filled as the build progresses |
| `reason` | For skipped, unknown and not-built targets |

```text
PENDING ──▶ SKIPPED
        ──▶ STARTING ──▶ QUEUED ──▶ RUNNING ──▶ COMPLETED
                     │          └─▶ NOT_BUILT   (cancelled or lost)
                     ├─▶ SKIPPED                (queue refused it)
                     └─▶ UNKNOWN                (after restart; never started again)
```

`STARTING` is on disk before the queue is called. `UNKNOWN` and `SKIPPED` targets are not in the callback's `builds`. If no target is known to have started, the outcome is `FAILED` with that reason and no callback is sent.

## CallbackOutcome

| Field | Notes |
|---|---|
| `state` | `WAITING`, `SENDING`, `SUCCEEDED`, `FAILED`, `REFUSED` |
| `destination` | `Secret`; shown without credentials and query to users without Item/Configure |
| `suppliedByDelivery` | Selects the host rule in FR-034 |
| `attempts`, `nextAttemptAt` | 1 initial attempt and up to 3 retries |
| `status`, `latencyMs`, `responseStart` | Last attempt; at most 4 KB, stored encrypted |
| `reason` | For `FAILED` and `REFUSED` |

## Seen delivery ID

16-byte digest of the delivery ID and the time first seen, per hook. Kept at least 7 days. Written only for authenticated, stored deliveries.

## Rejected call

Time, source IP, claimed event and delivery ID (cut to 128 characters, unsafe characters replaced), redacted headers, masked query and reason. No body. Latest 100 per hook. Cannot be redelivered.

## Hook change entry

Time, user, action (`created`, `edited`, `secret regenerated`, `ownership taken`) and, for edits, field names. Stored outside `config.xml`, so a submission cannot forge it. Enabling and disabling are edits of `enabled`.

## Webhook settings

| Setting | Default | Allowed |
|---|---|---|
| Processing workers | 4 | 1 to 32 |
| History size per hook | 500 | 10 to 5000 |
| Callback timeout (seconds) | 10 | 1 to 60 |
| Approved private callback hosts | none | Exact host names or IP addresses |

Values out of range are refused in the UI and by the setters, so configuration as code is covered.

## Files

```text
<job root>/
├── config.xml                      # hooks
└── webhooks/<hook-id>/
    ├── changes.log                 # append-only
    ├── rejected.xml                # latest 100
    ├── seen/<yyyy-MM-dd>           # 24-byte records
    ├── pending/<key>               # empty; marks an unfinished delivery
    └── deliveries/<key>/
        ├── delivery.xml            # everything except the body
        └── body                    # encrypted
```

A delivery exists once `delivery.xml` has been moved into place; `body` is written first. Directories without `delivery.xml` are removed at startup.

`pending/<key>` is created before a delivery and removed once it is finished, so that recovery after a restart does not have to read the whole history.

## Relationships

- A Job has 0 to 20 Webhooks. A Webhook has many Deliveries, seen IDs, rejected calls and change entries.
- A Delivery has one TargetRecord per target job and at most one CallbackOutcome.
- A build can belong to several Deliveries if the queue merged them.
