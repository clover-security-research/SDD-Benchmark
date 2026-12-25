# Notification Contract

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) (R-12)

The cluster operator configures a notification endpoint with `--workload-access-notification-config` on kube-controller-manager. The endpoint receives the request events in a structured form for chat and paging bridges (FR-044).

## Delivery

- `POST` with `Content-Type: application/json`, one event per request.
- The endpoint is optional. When unset, nothing is sent and the events remain on the request (FR-042).
- Delivery is at least once. A `2xx` response is success. Any other response or a timeout is retried with exponential backoff, capped at 5 attempts per event. After that the failure is recorded on the request as a `NotificationFailed` event.
- The receiver must be idempotent on `id`.
- Events are sent in the order recorded per request. Ordering across requests is not guaranteed.

## Event body

```json
{
  "id": "0b8f...-uuid",
  "type": "Approved",
  "time": "2026-12-24T10:00:00Z",
  "cluster": "prod-eu-1",
  "namespace": "payments",
  "request": {"name": "exec-payments-api-7f9c", "uid": "..."},
  "actor": {"name": "alice", "uid": "..."},
  "severity": "sev2",
  "incident": "INC-1234",
  "summary": "Approved exec on pod payments-api-7f9c for 30m",
  "diff": []
}
```

| Field | Rule |
|---|---|
| `id` | Unique per event. Stable across retries. |
| `type` | One of `Filed`, `Approved`, `Denied`, `Updated`, `Revoked`, `Done`, `Lapsed`, `Expired`, `Escalated`, `SessionStarted`, `SessionEnded`, `RecordingFailed`, `NotificationFailed`. |
| `actor` | The user who caused the event. For `Lapsed`, `Expired` and `Escalated` the actor is the system (`system:workloadaccess-controller`). |
| `severity`, `incident` | Present when set on the request. |
| `diff` | Present for `Updated`. List of `{path, old, new}` (FR-015). Empty otherwise. |
| `summary` | Human-readable single line. Not for parsing. |

Session events add `session` (`{id, verb, target}`).

## Escalation

`Escalated` is sent for a `sev1` request with no decision after 10 minutes. It notifies the team lead and cluster operator approvers. It does not approve anything (FR-045, A1).

## Audit

Notification sends are not audit events. They are recorded on the request through the `NotificationFailed` event when they fail. The request event stream is the source for delivery state.
