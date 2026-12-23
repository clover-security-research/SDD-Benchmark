# Data Model: Just-in-Time Workload Access

The public API group is `workloadaccess.k8s.io/v1alpha1`. All request-related objects are namespaced and carry Kubernetes object metadata. API-visible identity fields are populated from the authenticated request context by the API server; callers cannot supply or patch them.

## WorkloadAccessPolicy

One operator-managed object per opted-in namespace. Absence of a policy means the namespace is not opted in.

| Field | Type | Validation and meaning |
|---|---|---|
| `spec.enabled` | boolean | Explicit namespace opt-in. Defaults to `false`. |
| `spec.maxDuration` | duration | Positive; no greater than 8 hours. Caps request duration. |
| `spec.allowedActions` | list of action enum | Subset of `exec`, `attach`, `port-forward`; request actions must be a subset. |
| `spec.requireMaxSessions` | boolean | If true, every request must specify a finite `maxSessions`. |
| `spec.maxSessions` | integer, optional | Positive policy ceiling for any request's finite session count. |
| `spec.allowNodeTargets` | boolean | Defaults to true; when false, requests cannot include Nodes. |
| `spec.notificationDestinationRef` | local reference, optional | Operator-configured destination for request lifecycle notifications. |

Policy creation and updates are restricted to cluster operators by RBAC. Policy updates constrain new requests and future session admissions; they cannot expand an existing request beyond its approved request scope. Disabling opt-in denies new JIT sessions. Active sessions are closed through the same bounded revocation path.

## WorkloadAccessRequest

Namespaced request and access grant. The request spec captures requester intent and the server-observed identity. Status holds human decisions, lifecycle state, and the serialized counter needed for atomic session limits.

| Field | Type | Validation and meaning |
|---|---|---|
| `spec.requester.username` | string | API-server populated authenticated username; immutable. |
| `spec.requester.uid` | string | API-server populated unique user identity; immutable and used for self-approval checks. |
| `spec.requester.groups` | list of strings | API-server populated groups; immutable snapshot. |
| `spec.targets` | list of target | At least one. Each has `apiGroup`, `kind`, `name`; only Pod, Deployment, StatefulSet, DaemonSet, Job, or Node. No cross-namespace targets. |
| `spec.actions` | list of enum | Non-empty, unique subset of `exec`, `attach`, `port-forward`; Node targets permit only `exec` and `attach`. |
| `spec.duration` | duration | Defaults to 1 hour; positive and no more than 8 hours or the policy maximum. |
| `spec.reason` | string | Required free text, subject to API field-size limit. |
| `spec.incidentRef` | string, optional | Caller-provided incident identifier. |
| `spec.severity` | enum, optional | One of `sev1`, `sev2`, `sev3`, `sev4`. |
| `spec.maxSessions` | integer, optional | If present, positive and no greater than policy maximum. Required by policy when configured. |
| `status.state` | enum | `Pending`, `Approved`, `Denied`, `Expired`, `Revoked`, or `Completed`. Transitions are enforced by strategy. |
| `status.decision` | object, optional | Decision, approver username/UID/groups snapshot, decision time, and optional denial reason. Approver UID must differ from requester UID. |
| `status.approvedAt` | timestamp, optional | Set on human approval only. |
| `status.expiresAt` | timestamp, optional | Set from approval time and requested duration; an update may shorten or extend this within policy and eight-hour bounds. |
| `status.sessionsStarted` | integer | Monotonic admission count. Updated with resource-version compare-and-swap before every stream open; never exceeds `spec.maxSessions`. |
| `status.activeSessionRefs` | list of session UID | Used for shutdown fanout and cleanup; entries removed when session ends. |
| `status.conditions` | list of condition | Reconciliation/expiry state; authorization uses state and timestamps, not eventual condition updates. |

Request targets are evaluated at each session admission. A workload target matches pods whose controller ownership chain reaches the named workload UID; name reuse must not inherit an old request. A Pod target matches only that pod UID. A Node target resolves to a request-owned diagnostic pod pinned to that Node.

An active requester may update targets, actions, duration, and reason under validation. Updates create an immutable event containing changed fields and old/new values. New sessions use the current spec immediately; already open sessions retain their admitted scope until they end or the request is completed, expired, or revoked.

## WorkloadAccessSession

One admitted streaming session under a request. Session objects hold metadata and recording references, never the interactive payload itself.

| Field | Type | Validation and meaning |
|---|---|---|
| `spec.requestUID` | UID | Immutable parent request identity. |
| `spec.requester` | user identity snapshot | Username, UID, and groups from the request; terminal-service sessions retain the human identity. |
| `spec.approverUID` | string | UID of the human approver associated with the request. |
| `spec.target` | resolved target | Target kind/name/UID, namespace where applicable, and node name for diagnostics. |
| `spec.action` | enum | One allowed action admitted by the request. |
| `spec.openedAt` | timestamp | API-server admission time. |
| `spec.clientType` | enum | `direct` or `terminal-service`; informational and audit attributed. |
| `status.state` | enum | `Opening`, `Active`, `Ended`, or `Failed`. |
| `status.startedAt` / `status.endedAt` | timestamps | Actual stream open/close times, where available. |
| `status.endReason` | enum/string | Normal close, user close, request end, backend failure, or admission failure. |
| `status.recordingRef` | reference | Opaque identifier, checksum, byte count, and retention deletion time in the cluster-local recording store. |
| `status.portForwardSummary` | list | Port and bytes in/out per connection; only for port-forward sessions. |

Every successful session has a recording. Exec/attach recordings contain timestamped input, stdout, and stderr frames. Port-forward recordings contain timestamped connection open/close, port, and byte counts. Recordings share the request's read authorization and retention lifecycle.

## WorkloadAccessEvent

Immutable audit/history event, retained with the request. Events are separate objects so request status remains bounded and events can be watched independently.

Fields include request UID, event type (`Filed`, `Approved`, `Denied`, `Updated`, `Revoked`, `Completed`, `Expired`, `SessionStarted`, `SessionEnded`, `Escalated`, or `NotificationDelivery`), timestamp, actor username/UID/groups, request/session UID references, changed fields with old/new values when relevant, and an optional delivery outcome. A failed notification changes only its delivery outcome; it never changes request authorization state.

## WorkloadAccessCredential

Server-managed record for an opaque terminal-service credential. Only a one-way token hash is stored.

| Field | Type | Validation and meaning |
|---|---|---|
| `spec.requestUID` | UID | Immutable request binding. |
| `spec.requesterUID` | string | Immutable UID of the requester represented by the credential. |
| `spec.tokenHash` | string | Server-generated digest; never returned by read/list/watch. |
| `spec.issuedAt` / `spec.expiresAt` | timestamps | Expiry is no later than approval + 8 hours and no later than request expiry. |
| `status.revokedAt` | timestamp, optional | Revocation marker; request status is rechecked on every new session. |

The raw credential is returned once by the token subresource. Request updates do not rotate it; JIT authorization evaluates the current request scope. Request revocation, completion, or expiry denies new sessions immediately.

## State transitions

```text
Pending -> Approved -> Expired
Pending -> Denied
Approved -> Revoked
Approved -> Completed
Approved -> Expired
```

`Denied`, `Revoked`, `Completed`, and `Expired` are terminal. Only a human approver different from the requester can transition `Pending` to `Approved` or `Denied`. Only the requester can transition an active request to `Completed`; an authorized approver can transition it to `Revoked`. Duration updates recompute `expiresAt` from `approvedAt` and cannot exceed policy or eight hours.

## Retention and deletion

By default, ended request metadata, events, sessions, credentials, and recording payloads are retained for 30 days after request end. Cluster operator configuration changes this interval. A retention reconciler deletes payloads and their references consistently; unfinished or active requests are not removed by retention cleanup.
