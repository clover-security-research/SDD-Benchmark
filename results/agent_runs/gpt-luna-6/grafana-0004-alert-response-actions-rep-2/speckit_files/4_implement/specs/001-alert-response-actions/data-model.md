# Data Model: Alert Response Actions

The model separates reusable organization configuration from rule-specific attachment and execution history. Persist organization identifiers on every SQL record and apply both organization scoping and rule authorization on reads. Sensitive values are encrypted at rest and redacted from all viewer-facing representations.

## Action

An organization-owned reusable response definition.

| Field | Type | Constraints |
| --- | --- | --- |
| `orgId` | integer | Required; tenant boundary for every lookup and mutation. |
| `uid` | string | Required, unique within organization, immutable after creation. |
| `name` | string | Required; non-empty and unique within organization. |
| `description` | string | Optional, bounded text. |
| `type` | enum | `http` or `grafana`. |
| `inputSchema` | structured value | Defines named, typed inputs and required/default values; input names must be unique. |
| `settings` | structured value | Type-specific configuration; templates must parse and validate before save. |
| `secureSettings` | encrypted structured value | Protected HTTP header values; encrypted using Grafana's secret service and never returned in plaintext. |
| `approvalQuorum` | integer or null | `null` means no approval; otherwise 1, 2, or 3. |
| `identityRef` | string or null | Required for Grafana operations; refers to the organization-managed execution identity. |
| `currentRevision` | integer | Monotonically increasing; increment on settings, inputs, or approval policy changes. |
| `createdBy`, `updatedBy` | user reference | Audit attribution. |
| `createdAt`, `updatedAt` | timestamp | Server assigned. |
| `deletedAt` | timestamp or null | Soft deletion preserves history and makes new attachments/runs invalid. |

### Type-specific settings

- **HTTP**: method, templated URL, headers with per-header protected marker, templated body, accepted status ranges/codes, timeout. Validate method and header syntax; require `https` by default with an explicit supported policy for other schemes; apply outbound network/SSRF protections. Timeout defaults to 10 seconds and is capped at 60 seconds. Only explicitly accepted response statuses count as success.
- **Grafana operation**: one of silence, annotation, rule pause, or authenticated Grafana API request. API requests use a relative path, allowed method, templated body, and the managed identity; reject absolute URLs and cross-instance targets.

## Rule attachment

An association embedded in the Grafana-managed alert rule spec and generated resource types.

| Field | Type | Constraints |
| --- | --- | --- |
| `actionUid` | string | Required; resolves to an action in the same organization. Missing/deleted actions prevent new runs and produce a clear rule validation/run error. |
| `mode` | enum | `automatic` or `manual`. |
| `runOnResolve` | boolean | Defaults to `false`; only applies to automatic attachments. |
| `inputs` | map | Values must satisfy the action's input schema; no undeclared inputs. |
| `attachmentId` | string | Stable identity within the rule, used for run attribution and deduplication; generated if omitted on create. |

Attachments are supported only for Grafana-managed alert rules. They are preserved through rule create/update, API export, file provisioning, and Terraform-facing API representations. They do not contain protected values; those belong to the organization action.

## Action run

A durable invocation and its lifecycle summary.

| Field | Type | Constraints |
| --- | --- | --- |
| `id` | integer/opaque ID | Server assigned and unique. |
| `orgId` | integer | Required tenant key. |
| `actionUid` | string | Required, including after action deletion. |
| `actionRevision` | integer | Revision used to resolve and render the invocation. |
| `ruleUid` | string or null | Required for automatic/manual/response-link runs; nullable for a sample-only test. |
| `alertInstanceKey` | string or null | Fingerprint/instance identity for alert-triggered runs; nullable for sample tests. |
| `episodeId` | string or null | Stable firing/resolution transition identity; used with attachment identity to deduplicate automatic runs. |
| `attachmentId` | string or null | Rule attachment identity, when applicable. |
| `triggerType` | enum | `automatic_firing`, `automatic_resolve`, `manual`, `response_link`, or `test`. |
| `requester` | user reference or null | User who initiated a manual/test run; automatic runs use a system trigger identity. |
| `state` | enum | `pending_approval`, `queued`, `running`, `succeeded`, `failed`, `rejected`, or `expired`. |
| `requestSnapshot` | structured value | Rendered method, URL/path, non-secret headers, and body. Protected fields are represented only as redacted markers. |
| `protectedRequestSnapshot` | encrypted value | Protected header values needed to retain the faithful sent request. Not returned to clients or logs. |
| `responseStatus` | integer or null | Last attempt response status, when received. |
| `responseHeaders` | structured value or null | Response headers returned for review, with standard credential/cookie redaction. |
| `responseBodyPrefix` | bytes or null | At most first 4 KiB. |
| `durationMs` | integer or null | Total elapsed duration, including retries. |
| `error` | string or null | Sanitized error text; must not include secret values. |
| `createdAt`, `startedAt`, `finishedAt` | timestamps | Server-assigned lifecycle timestamps. |
| `approvalExpiresAt` | timestamp or null | Two hours after entering `pending_approval`. |
| `dedupeKey` | string or null | Unique for automatic transition + rule + alert instance + attachment + org. |

Keep individual HTTP attempts as child records keyed by run and attempt number. Each attempt records start/end time, status/error, response headers, and at most 4 KiB of response body. Retry at most twice after the first attempt, and only for automatic HTTP network/server failures. A run visible after action deletion retains its action name/revision snapshot.

## Approval

A distinct approver decision attached to one pending run.

| Field | Type | Constraints |
| --- | --- | --- |
| `runId` | run reference | Required. |
| `orgId` | integer | Required tenant key. |
| `approver` | user reference | Required; approval permission checked at submission time. |
| `decision` | enum | `approve` or `reject`. |
| `source` | enum | `grafana` or verified `chat` context. |
| `comment` | string | Optional, bounded. |
| `decidedAt` | timestamp | Server assigned; must be before expiry. |

Unique constraint: one decision per `(runId, approver)`. A requester cannot approve their own run. Duplicate approval returns an already-approved result. A rejection or expiry prevents execution; a run enters `queued` only when the configured number of distinct approvals has been met.

## Alert acknowledgement

An acknowledgement against a specific alert instance.

| Field | Type | Constraints |
| --- | --- | --- |
| `orgId`, `ruleUid` | tenant/rule identifiers | Required; rule must exist at confirmation time. |
| `alertInstanceKey` | string | Required. |
| `actorUser` | user reference or null | Present for authenticated Grafana responders. |
| `actorDisplayName` | string or null | Optional name explicitly supplied in accountless confirmation. |
| `actorSource` | enum | `grafana`, `response_link`, or verified provider source. |
| `comment` | string | Optional bounded comment. |
| `acknowledgedAt` | timestamp | Server assigned. |

## Response link operation

An operation-scoped signed reference used by notification links and idempotent confirmation. Token claims include a version/key ID, organization, rule UID, alert instance key, operation, allowed duration/scope/matchers/comment constraints, nonce, and signature. Do not include action credentials or approval authority in the token.

| Field | Type | Constraints |
| --- | --- | --- |
| `nonce` | opaque string | Unique; indexes an operation result for idempotent confirmation. |
| `orgId`, `ruleUid`, `alertInstanceKey` | identifiers | Required and checked against current organization/rule state. |
| `operation` | enum | `acknowledge` or `silence`. |
| `parameters` | structured value | Duration limited to supported choices; scope is instance by default, rule, or validated label matchers. |
| `confirmedAt` | timestamp or null | Set on successful explicit POST. |
| `resultRef` | string or null | Created acknowledgement/silence reference for duplicate confirmation. |

GET is read-only and renders the confirmation. POST revalidates the signature, feature/organization settings, rule and operation parameters, applies the mutation, and records the result atomically where supported. Links remain valid while the referenced rule exists and organization response links are enabled; signing keys must therefore be versioned and retained or tokens must be explicitly revoked.

## State transitions

```text
queued ──claim──> running ──success──> succeeded
  │                   └──failure──> failed
  └──approval required──> pending_approval ──quorum──> queued
                                   ├──reject──> rejected
                                   └──2h expiry──> expired
```

Terminal states are `succeeded`, `failed`, `rejected`, and `expired`. A run may not move to `running` after rejection/expiry. Worker claims use a lease and compare-and-set/transactional update so only one replica owns an attempt at a time. Duplicate transition events resolve to the existing run via the dedupe key.

## Retention and indexes

- Default history retention is 30 days, configurable by the instance operator. Cleanup removes terminal runs and child records after the configured window; never remove a pending approval before it expires or an active worker claim while it is valid.
- Index action lookup by `(orgId, uid)` and unique `(orgId, name)`; run history by `(orgId, ruleUid, createdAt)` and `(orgId, actionUid, createdAt)`; approvals by `(runId, approver)`; worker jobs by `(state, nextAttemptAt)`; and automatic deduplication by unique `dedupeKey`.
- Apply the organization's 60-runs-per-minute default limit across replicas using shared state, not a process-local counter.
