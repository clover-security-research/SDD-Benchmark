# Contract: HTTP API

All routes are under `/api/alerting/response-actions`, require the `alertingResponseActions` toggle and `[unified_alerting.response_actions] enabled`, and otherwise return 404. Errors use the standard Grafana JSON `{message, traceID}`. Secure header values are always returned as `{"name":"Authorization","secure":true}`.

| Method & path | Permission | Purpose |
|---|---|---|
| GET `/actions` | `alert.actions:read` | list |
| POST `/actions` | `alert.actions:write` | create (plus the permission for the grafana operation) |
| GET/PUT/DELETE `/actions/{uid}` | read / write / write | DELETE returns 409 with `{rules:[uids]}` while attached |
| POST `/actions/{uid}/test` | write | body `{instance?: {ruleUid, labels}, inputs}`; response is the Run (trigger `test`) |
| GET `/runs` | `alert.actions:read` + folder read | filters: ruleUid, actionUid, state, from/to, limit/cursor |
| GET `/runs/{uid}` | read + folder read | request/response snapshots (redacted); `?format=curl` returns curl with placeholders |
| POST `/rules/{ruleUid}/actions/{actionUid}/run` | `alert.actions:run` on the folder | body `{instanceLabels, inputs}` → 202 Run (`queued` or `pending_approval`); 429 when throttled |
| POST `/runs/{uid}/approve` | `alert.actions:approve` | 200 `{state, approvals, quorum, alreadyApproved}`; 403 if requester; 409 if not pending |
| POST `/runs/{uid}/reject` | `alert.actions:approve` | 200 |
| GET `/acks` | `alert.actions:read` + folder read | filter: ruleUid. Acknowledgements of alert instances, shown on the instance timeline |
| GET/PUT `/settings` | org Admin | `{responseButtonsEnabled}` |

Rule attachment, in the ruler/provisioning APIs and the rule resource:
```json
"responseActions": [{"actionUid":"…","mode":"automatic|manual","onResolve":false,"inputs":{"service":"ingest"}}]
```
Validation errors: 400 with the field path.

Link endpoints are in [response-links-and-payloads.md](./response-links-and-payloads.md).
