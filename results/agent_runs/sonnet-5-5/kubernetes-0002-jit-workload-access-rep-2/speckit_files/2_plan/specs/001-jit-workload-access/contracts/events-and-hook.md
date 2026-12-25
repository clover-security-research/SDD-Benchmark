# Contract: Events, notification hook, metrics

## Events (on the request; `kubectl access watch` tails them)

`Filed`, `Approved`, `Denied`, `RequestUpdated`, `ExpansionApproved`, `Revoked`, `Expired`, `Escalated`
(plus `SessionClosed` with reason, `NodeDebugPodCreated`, `NodeDebugPodRemoved`).
`RequestUpdated` note carries a field-level diff, e.g. `spec.duration: 30m -> 2h; spec.targets: +deployment/worker`.

## Hook (optional)

Controller configuration `notificationURL`, optional `caBundle`, `timeout`. HTTP POST, `Content-Type: application/json`:

```json
{
  "event": "Escalated",
  "time": "2026-12-24T03:10:00Z",
  "request": {"namespace": "payments", "name": "wa-x1", "severity": "sev1", "requester": "alice", "incidentRef": "INC-42"},
  "approver": null,
  "message": "no decision after 10m"
}
```

Never contains recording content. Delivery is best-effort with bounded retries; events remain the source of truth.

## Metrics (ALPHA stability)

| Name | Labels |
|------|--------|
| `workload_access_requests_total` | `outcome` = approved, denied, expired, revoked |
| `workload_access_approval_duration_seconds` | |
| `workload_access_active_sessions` | `verb` |
| `workload_access_recording_bytes_total` | |
| `workload_access_session_admission_duration_seconds` | `result` |
| `workload_access_session_admission_conflicts_total` | |
