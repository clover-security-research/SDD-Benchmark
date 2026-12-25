# Data Model: Inbound Webhook Triggers

## Hook (element of `WebhookProperty.hooks`, max 20 per job)
| Field | Type | Rules |
|---|---|---|
| `id` | String | 32 hex chars from `SecureRandom`; unique across the instance (R14); immutable; part of URL |
| `name` | String | required, 1–100 chars, unique within the job |
| `preset` | enum `GITHUB`, `GITLAB`, `BITBUCKET_CLOUD`, `GENERIC` | required; fixes secret form (FR-007) |
| `secret` | `hudson.util.Secret` | generated 32 random bytes (Base64 URL); GitLab may supply their own (min 16 chars); never exported or logged |
| `events` | Set&lt;String&gt; | from preset list; Generic free text; empty means no event passes |
| `refPattern` | String (glob), optional | matched against preset-extracted ref |
| `mapping` | List&lt;Mapping(name, path)&gt; | name = valid parameter name; path in the restricted grammar (FR-015); preset defaults preloaded |
| `alsoStart` | List&lt;String&gt; full names | max 25; duplicates and self collapse; each requires `Item.BUILD` for the saving user (FR-020) |
| `callbackUrl` | String, optional | http/https; address rules at save (FR-032) |
| `enabled` | boolean | default true |
| `owner` | String user id | set to creator; changed only by Take ownership |
| `creator` | String user id | immutable |
| `history` | List&lt;HookHistoryEntry&gt; | append-only: `CREATED`, `EDITED(fields)`, `SECRET_REGENERATED`, `OWNERSHIP_TAKEN`; each has who, when |

State: `enabled`/`disabled`; owner transitions only through Take ownership.

## Delivery (file `<job>/webhooks/<hook-id>/deliveries/<millis>-<id>.xml`)
| Field | Notes |
|---|---|
| `id` | provider ID or generated UUID; redelivery `<orig>-r<n>` |
| `hookId`, `received` (epoch ms), `sourceIp` | |
| `event` | extracted event type |
| `headers` | map with authentication-bearing values replaced by a redacted marker (FR-024) |
| `query`, `body`, `bodyEncoding` | as received; absent for `rejected` |
| `outcome` | enum `PENDING` (internal), `TRIGGERED`, `FILTERED`, `DUPLICATE`, `DISABLED`, `REJECTED`, `ERROR` |
| `reason` | text for `FILTERED`/`ERROR`/`REJECTED` |
| `mappedParameters` | name → value or "not found" marker |
| `targets` | list of (job full name, status `STARTED`/`SKIPPED`/`ERROR`, reason, queue id, build number, result) |
| `callback` | (url, refused reason, attempts, status code, latency ms, first 4 KB of response, state `NONE/PENDING/SENT/FAILED`) |
| `redeliveryOf` | original ID or null |

Transitions: `PENDING → TRIGGERED | FILTERED | DISABLED | ERROR`. `DUPLICATE` and `REJECTED` are terminal at creation. Rejected entries are stored as metadata only in a separate capped ring (default 100). Accepted history is trimmed to the configured size (default 500).

## SeenIds (file `<hook-id>/seen-ids`)
Map id → accepted-at; entries older than 7 days are pruned; excludes `rejected` and redeliveries.

## Pending marker (`<hook-id>/pending/<id>`)
Present from acceptance until processing finishes; drives restart recovery.

## WebhookCause
`hookName`, `deliveryId`, `sourceIp`; short description "Started by webhook *name* (delivery *id*) from *ip*".

## WebhookConfiguration (global)
`workers` (default 4, 1–64), `historySize` (default 500, 10–10000), `callbackTimeoutSeconds` (default 10, 1–120), `allowedCallbackDestinations` (list of scheme://host:port; admin only), `allowNonRoutableCallbacks` entries inside the same list.
