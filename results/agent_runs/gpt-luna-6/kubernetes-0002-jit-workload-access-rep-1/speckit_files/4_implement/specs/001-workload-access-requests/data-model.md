# Data Model: Just-in-Time Workload Access Requests

All API resources are namespaced in `access.k8s.io/v1alpha1` except where noted. The API server derives requester and approver identity from authenticated request context. Clients cannot set those identities. See [API contracts](contracts/api.md) for operations and authorization.

## WorkloadAccessRequest

The primary namespaced resource. `spec` records the requester's current access scope; `status` is the compact authoritative lifecycle snapshot consumed by authorization.

### Spec

- `targets[]`: one or more target references. Each reference has target kind (`Pod`, `Deployment`, `StatefulSet`, `DaemonSet`, `Job`, or `Node`), namespace/name as applicable, and server-resolved UID. Workload references retain the workload UID; authorized pods are resolved from current ownership and placement at session admission. Named pod references retain pod UID so a replacement pod with the same name is not silently covered. Node references include node name and UID.
- `actions[]`: unique subset of `exec`, `attach`, `port-forward`. Node targets permit only `exec` and `attach`.
- `duration`: requested active interval; defaults to one hour and is capped at eight hours by feature defaults and policy.
- `maxSessions`: optional cumulative maximum number of sessions admitted during the active request. The server also refuses concurrent sessions beyond the same configured count. Unset means no count limit.
- `reason`: required non-empty incident justification.
- `incidentReference`: optional tracker or incident identifier.
- `severity`: optional enum `sev1` through `sev4`.

### Status

- `requester`: immutable authenticated identity snapshot: UID, username, groups, and safe identity extras needed for audit. Stable UID is used for self-approval and authorization; username is retained for display.
- `phase`: `Pending`, `Active`, `Denied`, `Completed`, `Revoked`, or `Expired`.
- `submittedAt`, `approvedAt`, `expiresAt`, `endedAt`: server timestamps. `approvedAt` remains the initial approval time. An active duration update recalculates `expiresAt` from update time, subject to policy and the eight-hour interval cap.
- `approver`: immutable identity snapshot for the approval decision; absent until approved.
- `decision`: `Approved` or `Denied`, decision time, and optional reason.
- `activeSessionCount`, `sessionsAdmitted`: controller/API-server maintained counts used to enforce configured limits.
- `conditions[]`: standard Kubernetes conditions for policy validity, recorder readiness, node target resolution, and terminal transition reason.
- `observedGeneration`: request spec generation last checked for admission and session authorization.

### State transitions

- Create produces `Pending`.
- A different authorized UID may approve, producing `Active`, or deny, producing `Denied`.
- While `Active`, the requester may update targets/actions/duration within policy or mark it `Completed`; an authorized approver may transition it to `Revoked`.
- The controller transitions an active request to `Expired` at `expiresAt`.
- `Denied`, `Completed`, `Revoked`, and `Expired` are terminal. No transition reactivates a terminal request; a new request is required.
- New sessions are denied as soon as a terminal transition or invalidating policy change is observed. Existing streams are canceled within 30 seconds.

## WorkloadAccessPolicy

One namespaced resource represents namespace opt-in and limits. Absence or `spec.enabled: false` means JIT enforcement is inactive for that namespace.

- `enabled`: required boolean.
- `maxDuration`: optional duration cap no greater than eight hours.
- `allowedActions[]`: optional action allowlist; empty means all supported actions.
- `requireSessionLimit`: if true, every request supplies `maxSessions`.
- `maxSessions`: optional namespace cap for any one request's cumulative session count.
- `allowNodeTargets`: boolean, default false.
- `generation`: Kubernetes metadata generation used to invalidate newly disallowed sessions and requests.

Policy changes apply during every new session admission. A request that no longer satisfies current policy is prevented from opening new sessions; active sessions are not interrupted solely by an ordinary scope update, while disabling the namespace or invalidating policy ends sessions under FR-011/edge-case semantics.

## WorkloadAccessEvent

An immutable namespaced record associated with one request. Event names are unique and ordered by server timestamp plus UID.

- `requestRef`: request name and UID.
- `type`: `Submitted`, `Approved`, `Denied`, `Updated`, `Completed`, `Revoked`, `Expired`, `SessionStarted`, `SessionEnded`, `Escalated`, `CredentialIssued`, `NodeSessionCreated`, or `NodeSessionRemoved`.
- `actor`: authenticated user UID/name snapshot where applicable; system controller identity for automated transitions.
- `eventTime`: API-server timestamp.
- `fieldChanges[]`: for update events, field path and sanitized old/new values; no credentials or terminal payloads.
- `reason` and `message`: actionable transition context.
- `sessionRef`: optional associated session name/UID.

History access uses the request's API read permissions. Event objects are immutable to API clients. Notification delivery state is maintained separately by the controller and does not alter the event.

## WorkloadAccessSession

An immutable-identity, mutable-lifecycle namespaced record for each admitted stream.

- `requestRef`: request name and UID.
- `requester`: stable UID/name snapshot from request; terminal-service sessions use the same identity.
- `approver`: stable UID/name snapshot from request approval.
- `targetRef`: resolved target kind/name/UID and pod UID actually connected.
- `action`: `exec`, `attach`, or `port-forward`.
- `startedAt`, `endedAt`: server timestamps.
- `phase`: `Starting`, `Active`, `Ended`, or `Failed`.
- `terminationReason`: optional enum for client close, completion, revoke, expiry, policy change, recording failure, or target disappearance.
- `recordingRef`: opaque identifier returned by the configured sink; empty for port-forward metadata-only sessions if the sink stores no byte stream.
- `recordingDigest`, `recordedBytes`: integrity and usage metadata.
- `portForward[]`: requested port, connection start/end, bytes sent, and bytes received; no application payload is recorded.
- `apiServerID`: serving API-server identity for active-stream cancellation and diagnostics.

## RequestBoundCredential

An ephemeral response, not a persisted Kubernetes object. It contains a signed bearer credential with issuer, audience, subject UID/name, request UID, issued-at, and expiry claims. Expiry is the earliest of requested credential lifetime, request expiry, and eight hours after initial approval. Tokens are returned once and never included in event values, status, or audit annotations. The authenticator maps a valid credential back to the requester identity; the JIT authorizer rechecks live request and policy state on every session admission.

## Recording object

Stored outside API object storage through the configured recording sink. Each object is encrypted in transit and at rest by the sink integration, includes a timestamped ordered stream for exec/attach, and is referenced by a session's opaque `recordingRef`. Port-forward records contain connection metadata only. The controller deletes objects after the configured retention interval (30 days after request end by default), then removes or expires associated session/event metadata according to the API retention policy.

## Validation invariants

- Requester UID is assigned from authenticated identity and immutable.
- Approval requires a different requester UID; approval attribution is immutable.
- Targets/actions/duration/reason are required and validated against kinds, namespace boundaries, current target UID, enabled policy, and action constraints.
- Duration defaults to one hour and cannot exceed eight hours or policy cap.
- Node requests contain only a Node target and `exec`/`attach`; policy must allow node targets.
- A node approver must have cluster approval permission if no pod from the request namespace is on the node at approval evaluation time.
- Session admission rechecks request state, policy generation, current target UID/ownership, user UID, action, and session limit.
- A session is not admitted until its metadata and recording sink are ready. Recording failure terminates an admitted stream.
- Every lifecycle mutation emits an immutable event with actor and server timestamp; event data excludes bearer tokens and session payloads.
