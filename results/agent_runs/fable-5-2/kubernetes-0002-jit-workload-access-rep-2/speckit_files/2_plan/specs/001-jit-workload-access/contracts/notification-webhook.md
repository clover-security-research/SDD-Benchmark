# Contract: events, notification hook, metrics

## Events on a request

`events.k8s.io/v1`, `regarding` the `WorkloadAccessRequest`, reporting controller
`workload-access-controller`.

| Reason | Type | When | Note contains |
|---|---|---|---|
| `Filed` | Normal | request created | requester, targets, verbs, duration, severity |
| `Changed` | Normal | spec changed | field-level diff; "effective immediately" or "awaiting approval" |
| `Approved` | Normal | first approval | approver, expiry |
| `ChangeApproved` | Normal | widening approved | approver, diff |
| `ChangeDenied` | Warning | widening denied | approver |
| `Denied` | Warning | pending request denied | approver |
| `Revoked` | Warning | revocation | who |
| `Completed` | Normal | requester marked done | |
| `Expired` | Normal | active period ended | |
| `Lapsed` | Normal | 24 h without a decision | |
| `Escalated` | Warning | `sev1` pending for 10 minutes | "no decision after 10m; a human approver is still required" |

Notes are truncated at 1 KiB. Policy create/update/delete emits `PolicyChanged` regarding the
policy (or the namespace, on delete).

Events are emitted by the controller from observed changes: they are prompt, not transactional.
The audit log is the authoritative record.

## Notification hook

Configured on kube-controller-manager:
`--workload-access-notification-config=<kubeconfig-format file>`. Absent ⇒ no hook.

`POST` to the configured server, `Content-Type: application/json`:

```json
{
  "apiVersion": "access.k8s.io/v1alpha1",
  "kind": "WorkloadAccessNotification",
  "reason": "Escalated",
  "time": "2027-01-10T03:14:05Z",
  "request": {
    "namespace": "payments", "name": "inc-4711", "uid": "…", "generation": 1,
    "phase": "Pending",
    "requester": "dana",
    "approver": "",
    "targets": [{"kind": "Deployment", "name": "api"}],
    "verbs": ["exec"],
    "durationSeconds": 3600,
    "sessionLimit": null,
    "severity": "sev1",
    "incidentReference": "PAY-4711",
    "reason": "checkout latency, need heap dump"
  },
  "note": "no decision after 10m; a human approver is still required"
}
```

| Property | Guarantee |
|---|---|
| Content | Only the fields above. Never session data, recording content, token hashes or tokens |
| Delivery | At most 3 attempts, 5 s timeout each, from a bounded in-memory queue; overflow and final failures are dropped and counted |
| Isolation | Sent by the controller after the fact. No API request, approval or session waits on it or fails because of it |
| Response | Any `2xx` is success; the body is ignored |

## Metrics (stability: ALPHA)

| Component | Metric | Labels |
|---|---|---|
| kube-controller-manager | `workload_access_requests_total` | `outcome` (approved, denied, lapsed, revoked, done, expired) |
| kube-controller-manager | `workload_access_time_to_decision_seconds` (histogram) | `decision`, `severity` |
| kube-controller-manager | `workload_access_notifications_total` | `result` (sent, failed, dropped) |
| kube-apiserver | `apiserver_workload_access_session_admissions_total` | `verb`, `result` (admitted, refused reason) |
| kube-apiserver | `apiserver_workload_access_active_sessions` (gauge) | `verb` |
| kube-apiserver | `apiserver_workload_access_recording_bytes_total` | `verb` |
| kube-apiserver | `apiserver_workload_access_recording_failures_total` | `reason` |

No label carries a namespace, user or request name.
