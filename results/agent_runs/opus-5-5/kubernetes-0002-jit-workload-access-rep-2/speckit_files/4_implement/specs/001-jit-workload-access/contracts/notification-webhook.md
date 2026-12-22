# Contract: Lifecycle Events and Notification Destination

## Kubernetes Events (always on with the gate)

The `workloadaccess` controller emits `events.k8s.io/v1` Events with `regarding` set to the WorkloadAccessRequest. There is exactly one Event per `status.history` entry (FR-049).

| `reason` | `type` | `note` (message) |
|----------|--------|------------------|
| `Filed` | Normal | `<requester> requested <verbs> on <targets> for <duration>: <reason> [<incident>, <severity>]` |
| `Approved` / `Denied` | Normal | `<actor> approved\|denied generation <n>[: <message>]` |
| `ScopeChangeRequested` | Normal | `<requester> requested expansion: <diff>` |
| `ScopeNarrowed` | Normal | `<requester> narrowed scope: <diff>` |
| `ExpansionApproved` | Normal | `<actor> approved expansion: <diff>` |
| `Revoked` / `Done` | Normal | `<actor> revoked[: <message>]` |
| `Escalated` | Warning | `sev1 request pending for 10m without a decision; not auto-approved` |
| `Expired` | Normal | `request expired at <time>` |

`<diff>` uses the same entries as `status.history[].diff`, e.g. `+target Deployment/worker; duration 30m→1h30m`.

## Notification destination (optional, cluster-wide)

- Configured with the kube-controller-manager flag `--workload-access-notification-kubeconfig=<file>`, which uses the same kubeconfig format as `--audit-webhook-config-file` (server URL, CA, client cert or token).
- Delivery: `POST` with `Content-Type: application/json`, 5 s timeout, up to 3 retries with backoff. The in-memory queue holds 1000 items. Items are dropped on overflow. Failures are logged at V(2) and counted in `workload_access_notification_delivery_failures_total{reason}`. Delivery never blocks reconcile loops or sessions (FR-050).

Payload (`version: v1alpha1`):

```json
{
  "apiVersion": "workloadaccess.k8s.io/v1alpha1",
  "kind": "WorkloadAccessNotification",
  "eventType": "Approved",
  "time": "2026-12-12T03:01:00Z",
  "cluster": "<value of --cluster-name>",
  "request": {"namespace": "payments", "name": "inc-4821-abcde", "uid": "9c1e..."},
  "actor": {"username": "lead@example.com"},
  "requester": {"username": "eng@example.com"},
  "phase": "Active",
  "severity": "sev2",
  "incidentRef": "INC-4821",
  "reason": "INC-4821 latency",
  "targets": [{"kind": "Pod", "name": "payments-api-7f9c"}],
  "verbs": ["exec"],
  "expiresAt": "2026-12-12T03:31:00Z",
  "diff": [],
  "message": "LGTM"
}
```

Receivers must ignore unknown fields. Payloads never contain credentials or recording data.
