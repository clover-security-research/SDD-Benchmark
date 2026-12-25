# Data Model: Inbound Webhook Triggers

## Hook (in `WebhookJobProperty.hooks`, max 20 per job)
| Field | Type | Rules |
|---|---|---|
| id | string | 128-bit random hex, immutable, globally unique, forms URL |
| name | string | required, unique within job |
| preset | enum GITHUB, GITLAB, BITBUCKET_CLOUD, GENERIC | immutable after creation |
| secret | `Secret` | generated at create; GitLab may be user supplied; regenerate replaces; never rendered |
| owner | string (user id) | initially creator; changed only by Take ownership |
| events | set<string> | preset multi-select; Generic free text; at least one |
| refPattern | string (glob) | optional |
| mappings | list<name, jsonPath> | path must parse; `callback_url` reserved |
| alsoStart | list<job full name> | full names; non-owner edits restricted (FR-026) |
| allowedQueryParams | list<string> | default: parameters defined by the target job |
| callbackUrl | string | optional, http/https |
| enabled | boolean | default true |
| changeLog | list<ChangeLogEntry> | append only |

**ChangeLogEntry**: time, user, kind (`created`, `edited`, `secret regenerated`, `ownership taken`), changedFields (names only).

## Delivery (file per delivery under `<job>/webhooks/<hook-id>/deliveries/`)
| Field | Notes |
|---|---|
| id | provider ID or generated; `<orig>-r<n>` for redeliveries |
| hookId, receivedAt, sourceIp, event | |
| headers | credential headers masked at write |
| query, body | body capped (5 MB; small cap for `rejected`) |
| outcome | `received` (transient), `triggered`, `filtered`, `duplicate`, `disabled`, `rejected` |
| reason | text, per-job skip reasons included |
| mappedParameters | after truncation to 4 KB |
| builds | list of job, number, result, url |
| callback | url, status, latencyMs, responseExcerpt (4 KB), attempts, error |
| redeliveryOf, redeliveredBy | optional |

**State transitions**: `received` → `triggered` | `filtered` | (processing error recorded as reason, outcome `filtered`-class). Receive-time terminal outcomes: `rejected`, `disabled`, `duplicate`. Callback: pending → sent | failed. Restart: `received` re-enqueued; deliveries with builds already recorded are never restarted.

## Webhook settings (`GlobalConfiguration`)
workers (default 4), historySize (500), callbackTimeoutSeconds (10), callbackDestinationRules (default: deny loopback, link-local, metadata).

## Cause
`WebhookCause`: hook name, delivery ID, source IP, optional redelivering user.
