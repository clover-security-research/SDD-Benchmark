# External Gate Contract

## Notification (Gitea → gate URL)
`POST <gate URL>`, JSON, subject to the webhook egress policy; fails closed if blocked.
```json
{"run_id":1,"deployment_id":1,"repository":"o/r","environment":"production",
 "commit_sha":"…","actor":"dana","decision_url":"https://gitea/api/v1/gates/decision",
 "token":"<single-use credential>","expires":"<RFC3339>"}
```
Non-2xx or network error → gate `failed`, deployment stays held, visible to reviewers/admins; repo admin may retry (new credential, old invalidated).

## Decision (gate → Gitea)
`POST /api/v1/gates/decision` with `Authorization: Bearer <token>` and body `{"state":"approved"|"rejected","comment":""}`.
- Token authenticates only this endpoint; it is bound to one deployment+gate, single-use, expires at the gate deadline, and is invalid once the run is cancelled/rejected/released.
- 200 accepted; 401 missing/wrong/expired/other-run token; 409 already decided or deployment not held at the gate.
- Every outcome including refusals writes an `environment:gate:*` audit event (token never logged).
- No response by deadline → deployment rejected as timed out.
