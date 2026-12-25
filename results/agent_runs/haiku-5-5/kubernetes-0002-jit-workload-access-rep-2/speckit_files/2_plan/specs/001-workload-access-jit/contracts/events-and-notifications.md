# Contract: Events and notifications

**Feature**: `001-workload-access-jit` | **Plan**: [../plan.md](../plan.md) | **Spec**: FR-040 to FR-042, US9

## Events on the request

Every lifecycle change appends an event to the request's history (FR-040). Events are readable by anyone who can read the request (FR-041) and are watchable through the request's event stream.

| Reason | Trigger | Attributed to |
|--------|---------|---------------|
| `Filed` | Create | requester |
| `Approved` | Approve | approver |
| `Denied` | Deny | approver |
| `Updated` | Spec change on Active request (includes diff) | requester |
| `Revoked` | Revoke | approver |
| `Completed` | Complete | requester |
| `Expired` | Effective end passed | system |
| `Escalated` | Sev1 escalation (FR-043) | `system:workloadaccess-escalation` |
| `SessionStarted` | Session admitted and recorded | requester |
| `SessionEnded` | Session closed | requester |
| `SessionIncomplete` | Stream ended abnormally (spec edge case) | system |
| `NodeDebugCreated` / `NodeDebugRemoved` | Node debug pod lifecycle (FR-035) | system |

Each event carries: reason, request name and UID, namespace, actor, time, and a `sequence` number. `Updated` events also carry the field-level diff, with `field`, `old` and `new`.

## Notification URL (FR-042)

- Configured by the cluster operator on kube-apiserver with `--workloadaccess-notification-url`. A single endpoint.
- Unset: no delivery. Events are still recorded on the request (US9 AS6).
- Set: each event in the table above is delivered as HTTP `POST` with `Content-Type: application/json`.
- Delivery is best-effort and never blocks request handling (spec Assumptions). Deliveries run asynchronously from a bounded queue. A full queue drops the oldest event and increments a metric.
- Timeout 5 s per delivery. Up to 3 attempts with backoff. A failed event is logged at warning level with the reason and the request name (no session content).
- TLS validation is on. The URL is not logged with credentials. Operators put any auth in the URL or in their receiver.

## Payload

```json
{
  "apiVersion": "access.k8s.io/v1alpha1",
  "kind": "WorkloadAccessEvent",
  "reason": "Approved",
  "request": { "name": "<name>", "uid": "<uid>", "namespace": "<ns>" },
  "actor": "<account identity>",
  "time": "<RFC 3339>",
  "sequence": 3,
  "severity": "sev1",
  "incidentReference": "<optional>",
  "changes": [ { "field": "spec.duration", "old": "30m", "new": "90m" } ]
}
```

- `changes` appears only on `Updated`.
- `severity` and `incidentReference` are included when set on the request (FR-006).
- Session content (stream bytes) is never included. Only metadata: session sequence, verb, target and byte counts.
- No secrets or request reason text are sent unless the operator opts in. Default: reason omitted. Reason is available to the receiver through the API. This is a privacy default for user-supplied text.

## Escalation event

`Escalated` is written on the request with the reserved identity as actor. The payload is the same shape. The request's `approver` is `system:workloadaccess-escalation` (FR-043, data-model). Auditors can tell automatic from human approvals.

## Audit

Lifecycle operations also appear in the cluster audit log at metadata level (FR-046). Session start and end carry annotations `access.k8s.io/request`, `access.k8s.io/approver` and `access.k8s.io/session` (research R6).

## Metrics

Delivery failures and queue drops are counted in `workloadaccess_notification_failures_total` (label `reason`: `timeout`, `status`, `queue_full`) and `workloadaccess_notification_dropped_total`. Labels never include names or namespaces.
