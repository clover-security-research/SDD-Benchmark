# Data Model: Just-in-Time Workload Access

## WorkloadAccessRequest

Namespaced, durable source of truth for the request, approved grant, event history, and session-cap reservation. It is created by the requester and remains until configured retention cleanup after it ends.

### Spec fields

| Field | Meaning | Validation and mutability |
|---|---|---|
| `requester` | Authenticated user name and stable user UID at creation | Server populated; immutable. Authorization also checks the current authenticated identity. |
| `targets[]` | References to named Pods, Deployments, StatefulSets, DaemonSets, Jobs, or an allowed Node | At least one target; unique by group/kind/name; node target permits only `exec` and `attach`. Workload references resolve to existing and future Pods for that owner. |
| `actions[]` | Requested `exec`, `attach`, or `port-forward` actions | At least one; unique; restricted by policy and target kind. |
| `duration` | Requested grant length | Defaults to one hour; positive; no more than eight hours or policy maximum. Updates may shorten or extend only within policy and the absolute maximum. |
| `reason` | Human justification | Required, non-empty, bounded length. |
| `incidentReference` | Optional incident identifier or URL | Optional, bounded length. |
| `severity` | Optional incident severity including `sev1` | Valid enumerated values; `sev1` participates in the configured escalation rule. |
| `sessionLimit` | Optional maximum concurrent sessions for this request | Positive when present; policy may require it and impose a stricter maximum. |

### Status fields

| Field | Meaning |
|---|---|
| `phase` | `Pending`, `Approved`, `Denied`, `Active`, `Completed`, `Revoked`, or `Expired`; terminal phases do not transition back to active. |
| `decision` | Human or automated approver identity, decision, and decision time. Automated escalation uses an explicit system identity and decision source. |
| `approvedAt`, `expiresAt` | Approval and grant end instants in UTC. Expiry is calculated from the accepted duration and policy. |
| `activeSessions` | Durable count used with resource-version compare-and-swap to reserve/release session capacity across API-server replicas. Never client writable. |
| `history[]` | Append-only, timestamped event records for filing, decision, field-level update, completion, revocation, escalation, session start/end, and cleanup. Includes actor identity and changed field/value summary without session content. |
| `conditions[]` | Standard Kubernetes conditions for validation, escalation, and cleanup results. |

### State transitions

`Pending -> Approved -> Active -> Completed | Revoked | Expired`

`Pending -> Denied`

Only a different authorized approver may transition a pending request to approved or denied. The requester may update mutable scope while active and may complete their own request. An authorized approver may revoke an active request. A sev1 escalation controller may approve a request only after ten minutes without a human decision. Denied and ended requests do not become active again; a new request is required.

## WorkloadAccessPolicy

Namespaced singleton resource named `default`. Namespace opt-in remains a separate operator-controlled annotation on the Namespace object.

| Field | Meaning | Validation |
|---|---|---|
| `maxDuration` | Namespace request duration cap | Greater than zero and no more than eight hours. |
| `requireSessionLimit` | Require a per-request concurrent session limit | Boolean. |
| `maxSessions` | Optional policy cap for `sessionLimit` | Positive when present; if required, a request must provide a limit no greater than this value. |
| `allowedActions[]` | Allowed action set | Subset of `exec`, `attach`, `port-forward`; non-empty. |
| `allowNodeTargets` | Permit node targets | Boolean; defaults false. Node policy still excludes port-forward. |

Policy changes constrain new requests, request updates, and new sessions. Existing sessions continue through routine policy changes and end only on request end, matching the specified update behavior.

## WorkloadAccessSession

Namespaced session metadata created by the API server before a stream is admitted. Session objects are system writable and request-readable; clients cannot create, mutate, or delete them. The recording payload is external and is not embedded in this object.

| Field | Meaning | Validation / lifecycle |
|---|---|---|
| `requestUID` | Owning request UID | Required; immutable. |
| `requester` / `approver` | Identities responsible for the grant | Required; copied from the request's accepted decision. Escalation records the automated identity and human requester. |
| `target` | Resolved concrete Pod or node target | Required; immutable for this session. Pod targets reached via a workload reference identify the concrete Pod UID. |
| `action` | `exec`, `attach`, or `port-forward` | Must be allowed by the active request and target kind. |
| `startedAt`, `endedAt` | Session start/end timestamps | `startedAt` set before stream admission; `endedAt` set on disconnect or forced cancellation. |
| `ports[]`, `bytesIn`, `bytesOut` | Port-forward metadata | Captured per connection/channel; no forwarded payload content. |
| `recordingReference`, `recordingDigest` | Sink object reference and integrity digest | Set only after finalized recording is durable. Access follows request read authorization. |
| `retentionDeadline` | Earliest allowed deletion time | At least configured retention after request end; default 30 days after request end. |
| `phase` | `Starting`, `Active`, `Ended`, or `Failed` | System controlled; failed start releases reserved capacity and stores no empty successful recording. |

## Recording object in configured sink

Opaque encrypted payload keyed by session UID and recording digest. Interactive `exec`/`attach` streams preserve input, output, and timing. Port-forward stores connection times, ports, and byte counts. The sink returns a durable reference and supports deletion at the retention deadline. API objects store only the reference, digest, and metadata. Sink access is mediated by the Kubernetes recording-read endpoint and must not expose reusable sink credentials to readers.

## Terminal-service credential

Signed, short-lived bearer credential returned by the request's credential subresource. Claims bind the authenticated requester, request UID, request scope digest, audience, issuance time, and expiry. Expiry is the earliest of request expiry and approval time plus eight hours. The API server validates the credential and re-reads current request state/scope for each session; revocation and scope removal invalidate it immediately. The credential itself is never stored in request or session history.

## Relationships

- One namespace has zero or one `WorkloadAccessPolicy` named `default` and many requests.
- One request has one decision at most, multiple append-only history events, and zero or more sessions.
- One session has zero or one finalized recording payload and one recording metadata reference.
- A workload target may resolve to many Pods over request lifetime; a session always identifies one concrete Pod or node.
