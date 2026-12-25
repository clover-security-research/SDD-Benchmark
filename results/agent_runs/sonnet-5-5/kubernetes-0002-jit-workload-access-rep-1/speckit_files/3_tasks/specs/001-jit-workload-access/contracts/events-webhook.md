# Contract: Events, Webhook, Audit, Metrics

## Events (on the request)
`Filed`, `Approved`, `Denied`, `RequestUpdated` (with field diff), `Revoked`, `Expired`, `Escalated`, `SessionTerminated`. Type Normal except `Escalated` and `SessionTerminated` (Warning).

## Webhook
Controller option `--workload-access-webhook-url` (a config field in the controller manager configuration). HTTPS POST, timeout 5 s, 3 retries with backoff:
```json
{"type":"Approved","namespace":"payments","request":"wad-abc","actor":"alice","time":"2026-12-24T03:02:00Z","severity":"sev1","detail":"..."}
```
Failures are logged and counted and never alter access state. `Escalated` is sent once per request.

## Audit annotations (per session)
`workloadaccess.k8s.io/request`, `workloadaccess.k8s.io/approver`, `workloadaccess.k8s.io/session`.

## Metrics (ALPHA stability)
- `workload_access_requests_total{result}`: result ∈ filed, approved, denied, revoked, expired.
- `workload_access_approval_latency_seconds` (histogram).
- `workload_access_active_sessions` (gauge).
- `workload_access_recorded_bytes_total`.
