# Data Model: Inbound Webhook Triggers

## Files on disk

```text
<job root>/config.xml                  Hook definitions (WebhookProperty)
<job root>/webhooks/<hook-id>/
├── secret.xml                         Secret, encrypted
├── changes.xml                        Change entries
├── rejected.xml                       Last 100 rejected attempts
├── claims/<00..ff>.log                Delivery claims, append-only
└── deliveries/
    ├── <seq>.xml                      Delivery metadata
    └── <seq>.content                  Encrypted request content and mapped values
$JENKINS_HOME/jenkins.webhooks.WebhookConfiguration.xml
```

Moving or renaming a job moves this directory with it. Deleting the job or hook deletes it. Copying a job does not copy it.

## Hook (`Webhook`)

| Field | Type | Rules |
|---|---|---|
| `id` | 32 lowercase hex characters | 128 random bits, unique on the controller, never changed |
| `name` | text | Required, trimmed, 1 to 100 characters, no control characters, unique in the job |
| `preset` | `GITHUB`, `GITLAB`, `BITBUCKET_CLOUD`, `GENERIC` | Fixed after creation, because it decides how the secret is used |
| `events` | set of text | At least 1, at most 50, each at most 100 characters |
| `refPattern` | glob or none | At most 500 characters. `*` and `?` do not cross `/`, `**` does |
| `mappings` | ordered list of parameter name and path | At most 100. Path syntax is checked. `callback_url` sets the callback, not a parameter. `jenkins_signature` is not allowed |
| `alsoStart` | ordered set of full job names | At most 50. The hook's own job and repeats are dropped. Must refer to `ParameterizedJob`s |
| `callbackUrl` | URL or none | `http` or `https`, on the allow-list when saved |
| `enabled` | boolean | Cannot be enabled without a secret |
| `owner` | user ID | Set by Jenkins. See FR-006 |
| `createdBy`, `createdAt`, `lastEditedBy`, `lastEditedAt` | user ID, time | Set by Jenkins. Submitted values are ignored |

A job has at most 20 hooks. The **hook's jobs** are its own job plus `alsoStart`.

### Hook secret (`secret.xml`)

One `Secret`. Generated secrets are 32 random bytes in hex. GitLab hooks may use a supplied value of at least 16 characters. Regenerating replaces it atomically, which also invalidates all signed URLs.

### Preset defaults

| Preset | Ref path | `BRANCH` | `GIT_SHA` | `SENDER` |
|---|---|---|---|---|
| GitHub | `$.ref`, or `$.pull_request.base.ref` for `pull_request` | `$.ref`, `$.pull_request.head.ref` | `$.head_commit.id`, `$.pull_request.head.sha` | `$.sender.login` |
| GitLab | `$.ref`, or `$.object_attributes.target_branch` for `Merge Request Hook` | `$.ref`, `$.object_attributes.source_branch` | `$.checkout_sha`, `$.object_attributes.last_commit.id` | `$.user_username`, `$.user.username` |
| Bitbucket Cloud | `$.push.changes[0].new.name` | same, then `$.pullrequest.source.branch.name` | `$.push.changes[0].new.target.hash`, `$.pullrequest.source.commit.hash` | `$.actor.nickname` |
| Generic | `$.ref` | `$.ref` | `$.sha` | `$.sender` |

Where several paths are listed, the first one present is used. Generic also maps `callback_url` to `$.callback_url`. Pull request refs are bare branch names (`main`), while push refs are full (`refs/heads/main`). The filter help must say so.

## Delivery

Metadata (`<seq>.xml`):

| Field | Notes |
|---|---|
| `seq` | Increasing number per hook. Used in file names and page URLs |
| `deliveryId` | From the sender, or generated. Not unique: duplicates and resends share it |
| `receivedAt`, `sourceIp`, `event` | |
| `outcome` | See below |
| `reason` | Reason code plus arguments, so text can be localized and hidden or masked per viewer |
| `builds` | List of started or not started jobs |
| `duplicateOf` | `seq` and time of the first delivery, if still known |
| `redeliveryOf`, `requestedBy` | For redeliveries |
| `contentState` | `PRESENT` or `REMOVED`, plus size |
| `callback` | Callback outcome |

Build entry: `jobFullName`, `state` (`QUEUED`, `RUNNING`, `COMPLETED`, `NOT_STARTED`), `queueItemId`, `number`, `result`, `reason`. Job names follow renames.

Encrypted content (`<seq>.content`): redacted headers, query pairs without the signature, raw body bytes, mapped values with a truncation flag, names and untruncated values of sensitive parameters, and the callback URL supplied by the delivery.

### Outcomes

```text
                 ┌─> disabled
received ────────┼─> duplicate
                 ├─> filtered
                 ├─> failed      (no build started, unreadable body, or uncertain after restart)
                 └─> triggered   (at least one build started)
```

- All outcomes except `received` are final. A failed or cancelled build does not change `triggered`.
- An unreadable body or invalid delivery ID is recorded directly as `failed`.
- `rejected` belongs to rejected attempts, which are a separate record type.
- Redelivery is allowed from any final outcome while `contentState` is `PRESENT` and the body is readable.

## Rejected attempt

`receivedAt`, `sourceIp`, `claimedEvent`, `claimedId` (each at most 200 characters) and `reason`. There is no other content. Reasons: `PROOF_MISSING`, `PROOF_MALFORMED`, `PROOF_REPEATED`, `PROOF_MISMATCH`, `NO_SECRET`, `URL_SIGNATURE_MISSING`, `URL_SIGNATURE_MISMATCH`, `QUERY_MALFORMED`, `BODY_TOO_LARGE`.

## Delivery claim

`time`, `SHA-256(deliveryId)`, `state`, `seq`, as one line per change. The last line for a hash wins.

```text
(none) ──> STARTING ──> STARTED     kept 72 hours
                   └──> RELEASED    treated as no claim
STARTING found after restart ──> STARTED
```

A line cut short by a crash is ignored when it is the last line in the file.

## Callback outcome

| Field | Notes |
|---|---|
| `state` | `NOT_DUE`, `PENDING`, `SENT`, `FAILED`, `BLOCKED` |
| `attempts`, `nextAttemptAt` | Stored so that retries survive a restart |
| `statusCode`, `latencyMillis`, `responseStart` | First 4 KB of the last response |
| `destination` | Shown without user-info and query to users without Item/Configure |

`PENDING` begins when at least one build started and a URL is known. 2xx gives `SENT`. Other final answers, too many redirects or used-up retries give `FAILED`. A destination that is not allowed, at any hop, gives `BLOCKED` without a request to it. The URL is resolved when the delivery is processed: signed query, then mapping, then the hook's own.

## Hook change entry

`time`, `user`, `action` (`CREATED`, `EDITED`, `ENABLED`, `DISABLED`, `SECRET_REGENERATED`, `OWNERSHIP_TAKEN`, `OWNER_SET_BY_ADMIN`) and `fields` (names only). Entries last as long as the hook.

## Queue and build data

- `WebhookQueueAction`: `owner`, `boundItemId`, `boundInQueueSince`, and a set of (`hookId`, `seq`). See [R4](./research.md#r4-running-builds-as-the-owner).
- `WebhookCause`: hook name, delivery ID, source IP and optional requester. Text only.

## Instance webhook settings (`WebhookConfiguration`)

| Setting | Default | Range |
|---|---|---|
| `workers` | 4 | 1 to 64 |
| `historySize` | 500 | 10 to 10,000 |
| `callbackTimeoutSeconds` | 10 | 1 to 120 |
| `allowedCallbackDestinations` | empty | `host` or `host:port`, one per line |

System properties: `jenkins.webhooks.enabled` (default `true`) and `jenkins.webhooks.queueCapacity` (default 10,000).
