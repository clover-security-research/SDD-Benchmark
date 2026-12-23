# Data Model: Alert Response Actions

All persisted entities are organization-scoped and stored through Grafana's SQL store. IDs are opaque stable identifiers; timestamps are UTC. The SQL schema should index organization plus lookup fields used by API access checks and retention. Secure values use Grafana's secrets service and are never returned as plaintext.

## Action

Reusable organization-owned definition.

| Field | Meaning / validation |
|---|---|
| `orgId`, `uid` | Tenant and stable identifier; unique together. |
| `name`, `description` | Required display name and optional explanatory text. Name length and uniqueness follow existing Grafana alerting resource conventions. |
| `type` | `webRequest` or a supported Grafana operation (`createSilence`, `addAnnotation`, `pauseRule`, `grafanaApiRequest`). No script or shell type. |
| `inputs[]` | Named typed inputs with required flag and optional default. Names are unique within the action; supplied/default values must match declared types. |
| `config` | Type-specific validated settings. Web request config contains method, templated URL, headers/body, accepted status ranges and timeout (10 seconds default, 60 seconds maximum). |
| `secureSettings` | Encrypted secure header values, omitted from reads; reads include only secure-field-presence metadata. |
| `approvalPolicy` | Optional required quorum, restricted to 1–3 distinct approvers. |
| `createdBy`, `createdAt`, `updatedBy`, `updatedAt` | Audit metadata. |
| `version` | Monotonically increasing version used to snapshot definition at run creation and detect stale edits. |

Deletion is rejected while any rule attachment references the action unless attachments are removed in the same operation. Existing run snapshots remain viewable after action deletion.

## Rule Action Attachment

Connects an organization action to one Grafana-managed alert rule.

| Field | Meaning / validation |
|---|---|
| `orgId`, `uid` | Tenant and stable attachment ID. |
| `ruleUid`, `actionUid` | Rule and action references. Rule must be Grafana-managed; both references must belong to the organization. |
| `mode` | `automatic` or `manual`. |
| `runOnResolve` | Boolean, false by default. If true, a separate resolve-phase trigger may create a run for the firing episode. |
| `inputValues` | Values bound by the rule author; must conform to the referenced action's current input definitions. |
| `createdBy`, `updatedAt` | Audit metadata. |

Changing an action definition must not silently reinterpret historical runs. Each run snapshots the action's relevant version and rendered safe request. A rule deletion removes or disables its active attachments without deleting history.

## Action Run

Durable invocation record. Attempt/retry details belong to this record or a child attempt collection; an automatic retry does not create a second logical run.

| Field | Meaning / validation |
|---|---|
| `orgId`, `uid` | Tenant and stable run ID. |
| `actionUid`, `actionVersion`, `ruleUid`, `attachmentUid` | Immutable references/snapshots. Rule access controls govern run reads. |
| `alertInstanceKey`, `alertLabels`, `alertAnnotations`, `alertValues` | Alert context sufficient to identify and explain the invocation. Sensitive values are subject to the same access policy as rule/run details. |
| `trigger` | `automaticFiring`, `automaticResolve`, `manual`, or `notification`. |
| `requesterId` | Initiating Grafana user for authenticated operations; a restricted `responseLink` actor for anonymous acknowledge/silence records. |
| `state` | `pendingApproval`, `queued`, `running`, `succeeded`, `failed`, `rejected`, or `expired`. Only allowed transitions are accepted. |
| `approvalRequired`, `approvalQuorum`, `approvalDeadline` | Immutable policy snapshot. Deadline is two hours after request creation. |
| `renderedRequest` | Method, rendered URL, non-secret headers/body; secure header values replaced by redaction markers. Never contains resolved credentials. |
| `responseStatus`, `responseHeaders`, `responseBodyPreview` | Outcome fields. Response body preview is capped at 4 KiB; headers/body follow configurable sensitive-header redaction. |
| `error`, `durationMs`, `attemptCount` | Sanitized final failure information, elapsed duration and total attempts (initial request plus up to two automatic retries for network/server errors). Do not log credentials or unredacted bodies. |
| `createdAt`, `startedAt`, `finishedAt`, `expiresAt` | Lifecycle timestamps; history retention defaults to 30 days and is operator configurable. |

### Run state transitions

```text
pendingApproval -> queued -> running -> succeeded
       |                         |----> failed
       |                         `----> queued (retry with backoff)
       |-> rejected
       `-> expired

queued -> running -> succeeded | failed
```

An approval quorum transition must atomically enqueue/claim the run once. Rejection or expiration cannot execute. A run without approval starts queued. The execution worker performs external side effects outside the SQL transaction and records each result afterward.

### Automatic-run uniqueness

The database must enforce uniqueness for the logical automatic event: `(orgId, ruleUid, alertInstanceKey, firingEpisodeKey, attachmentUid, triggerPhase)`. The episode key must distinguish a new firing after the alert has resolved while treating repeated evaluations of the same firing as one episode. Use the alerting instance identity and transition timestamps/sequence as available; document and test the chosen stable episode key during implementation.

## Approval

One decision by one eligible user for one pending run.

| Field | Meaning / validation |
|---|---|
| `orgId`, `runUid`, `approverId` | Composite uniqueness prevents a user from creating duplicate decisions for one run. |
| `decision` | `approved` or `rejected`. Rejection finalizes the pending run. |
| `comment`, `createdAt` | Optional comment and decision timestamp. |

The requester is ineligible. A user must hold the approval permission. Repeating one's approval returns the idempotent “Already approved by you” result without another row. Only distinct eligible approvals count toward the snapshotted quorum.

## Acknowledgement

Records the responder, organization, alert-instance identity, optional comment, and creation time. The write must be idempotent for a response-link operation so confirmation retries do not duplicate acknowledgement events. It does not change Grafana rule state.

## Response Link Use

Stores the hashed opaque token identifier, token scope (organization, alert instance, operation and normalized parameters), expiry, and confirmation outcome. Never persist a raw bearer token. A token is valid for at most 24 hours, is single-use for mutation, and is checked against current organization settings and alert/rule state on confirmation. The landing GET is read-only; confirmation is POST-only.

## Organization Settings

One row per organization containing the feature enablement setting, response-link enablement, run-history retention duration (default 30 days), and per-organization execution limit. Validation rejects non-positive limits and invalid retention values. The global `alertingResponseActions` feature toggle remains the first gate; organization settings cannot enable a globally disabled feature.
