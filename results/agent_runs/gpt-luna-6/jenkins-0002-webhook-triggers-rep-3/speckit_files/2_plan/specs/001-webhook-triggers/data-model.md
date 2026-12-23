# Data Model: Inbound Webhook Triggers

## Hook

Persisted under a job's `WebhookJobProperty`; one property may contain up to 20 hooks.

| Field | Type | Rules |
|---|---|---|
| `id` | opaque UUID/string | Random, stable, globally unique; used in ingress address; never contains job path or secret. |
| `name` | string | Required, trimmed, non-empty; unique within its job. |
| `provider` | enum | `GITHUB`, `GITLAB`, `BITBUCKET_CLOUD`, or `GENERIC`. |
| `secret` | `hudson.util.Secret` | Required; generated on create, except GitLab may use an explicitly supplied secret. Regeneration invalidates the previous value. Never included in ordinary projections. |
| `events` | list of strings | Required selection; provider-appropriate names; Generic supports free text and defaults event to `trigger` when payload omits it. |
| `refPattern` | optional string | Glob-style match against the provider ref; absent means no ref filter. |
| `mappings` | list of `ParameterMapping` | Each has destination parameter name and selector; selector supports root, properties, quoted keys and array indexes. Selected string value is capped at 4 KiB. |
| `additionalTargets` | list of full job names | Each is resolved at processing time; normal build permission and target parameter definitions are enforced. |
| `callbackUrl` | optional URI string | Valid HTTP(S) URL; default callback used only when delivery supplies no supported override. |
| `enabled` | boolean | Disabled hooks are acknowledged and recorded without scheduling builds. |
| `ownerId` | Jenkins user ID | Set at creation; retained across edits; changed only by explicit take-ownership. Must resolve to a Jenkins authentication at dispatch. |
| `createdAt`, `updatedAt` | timestamps | Set by core on create/edit. |
| `auditEvents` | ordered list of `HookAuditEvent` | Creation, changed field names, secret regeneration and ownership change; do not include secret material. |

### ParameterMapping

- `name`: Jenkins parameter name to populate.
- `selector`: restricted selector expression; invalid syntax is rejected during configuration.
- Missing/null values are omitted. Scalars convert to their textual representation; object/array selections use compact JSON text. Any resulting value over 4 KiB is rejected/omitted with an explanatory delivery outcome.

Provider starter mappings are editable and use these selectors: GitHub `BRANCH=$.ref`, `GIT_SHA=$.after`, `SENDER=$.sender.login`; GitLab `BRANCH=$.object_attributes.target_branch`, `GIT_SHA=$.checkout_sha`, `SENDER=$.user_username`; Bitbucket Cloud `BRANCH=$.push.changes[0].new.name`, `GIT_SHA=$.push.changes[0].new.target.hash`, `SENDER=$.actor.display_name`; Generic `BRANCH=$.ref`, `GIT_SHA=$.sha`, `SENDER=$.sender`.

### HookAuditEvent

- `timestamp`, `actorId`, `operation`, `changedFields`, and optional `previousOwnerId`/`newOwnerId`.
- Secret fields and secret-bearing form values are never copied into the audit record.

## Delivery

Persisted separately under the owning job's root directory. `DeliveryStore` maintains a bounded visible history and a compact durable deduplication index for each hook. The index survives pruning so record retention does not weaken duplicate suppression.

| Field | Type | Rules |
|---|---|---|
| `recordId` | opaque UUID/string | Internal unique identity for this received attempt, including duplicate attempts. |
| `deliveryId` | string | Provider ID or generated opaque ID; may repeat on duplicate attempts. Redeliveries always use a new ID. |
| `hookId` | opaque ID | Must resolve to the hook/job that accepted or generated this delivery. |
| `originalDeliveryId` | optional string | Set on redelivery; points to the source delivery. |
| `receivedAt` | timestamp | Ingress receipt time; unchanged across later state updates. |
| `sourceAddress` | string | Client source address as observed by controller; not treated as an authenticated identity. |
| `provider`, `event`, `ref` | enum/string/optional string | Provider-derived values used for filtering. |
| `requestHeaders` | ordered map of string to string(s) | Persist only bounded received headers needed for diagnosis/replay; signature/token fields are masked in all views. |
| `queryParameters` | map of string to string(s) | Captured for replay and explanation; bounded by request limits. |
| `body` | bytes/text | Up to 5 MiB; parsed JSON representation where applicable; retained to support details and redelivery. |
| `state` | enum | `PENDING`, `PROCESSING`, `FILTERED`, `DUPLICATE`, `DISABLED`, `REJECTED`, `OVERLOADED`, `SCHEDULED`, `COMPLETED`, `CALLBACK_PENDING`, `CALLBACK_SUCCEEDED`, `CALLBACK_FAILED`. |
| `reason` | optional string | Understandable filter, parse, target or admission outcome; never contains credential values. |
| `mappedParameters` | map of names to values | Final merged mapping values, capped at 4 KiB each; read views apply masking policy. |
| `builds` | list of `BuildOutcome` | Each started/queued target tracks full job name, queue/build identifier, number, URL, final Jenkins result, and any target-specific failure. |
| `callback` | optional `CallbackOutcome` | Selected destination reference (masked in views where appropriate), attempts, status, latency, bounded response content and final outcome. |
| `deliveryKey` | internal key | Derived from hook ID plus normalized delivery ID; points to the first accepted record. A later request with the same key gets its own `recordId` and a `DUPLICATE` outcome without scheduling. |

### Delivery state transitions

```text
PENDING -> PROCESSING -> FILTERED
                     -> SCHEDULED -> COMPLETED -> CALLBACK_PENDING -> CALLBACK_SUCCEEDED
                                                               \----> CALLBACK_FAILED
                     -> REJECTED
PENDING/PROCESSING -> DISABLED | DUPLICATE | OVERLOADED
```

Authentication failures and malformed attributable requests are `REJECTED`. Duplicate requests are recorded as distinct duplicate-attempt records with their own `recordId` and the repeated `deliveryId`, without creating a second build chain. The compact deduplication tombstone survives pruning of the full visible history. A valid redelivery is a new delivery record with a new `deliveryId` and `originalDeliveryId`; it follows current filtering/mapping rules.

## BuildTarget and BuildOutcome

- A delivery targets the hook's own job and zero or more configured additional jobs.
- Target references are full Jenkins item names, resolved at processing time.
- Each target must be buildable/parameterized as required by Jenkins queue APIs and must pass the hook owner's `Item.BUILD` authorization.
- Mappings are filtered against the target's declared parameter definitions; unrecognized names are omitted.
- A target failure is recorded and does not stop attempts for other targets.
- Build outcomes correlate the queue item and final `Run`; callback waits until every queued build is terminal.

## CallbackOutcome

- Fields: destination, attempt count, HTTP status, elapsed latency, response text up to 4 KiB, terminal status and last error class/message with credentials/headers removed.
- Retry only connection failures and server responses (5xx), up to three retries with backoff; callback errors never reschedule builds.
- Overall callback result is the worst Jenkins build result, or `NOT_BUILT` when no target was scheduled.

## Global Webhook Configuration

Persisted via a core `GlobalConfiguration`:

- feature enabled flag (default `true`);
- bounded processing/admission capacity;
- default per-hook delivery history size (500);
- callback timeout (10 seconds by default).
- administrator allowlist of callback host origins for dynamic callback overrides and redirects.

Settings are administrator-controlled. Hook-level history size may be configured by an administrator subject to a non-negative bound; changing retention prunes old visible delivery records without deleting deduplication tombstones or altering hook configuration.
