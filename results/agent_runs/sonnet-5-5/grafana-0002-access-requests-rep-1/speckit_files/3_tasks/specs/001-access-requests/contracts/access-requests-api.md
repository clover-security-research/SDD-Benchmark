# Contract: Access Requests HTTP API

Base path `/api/access-requests`. All routes return 404 when the `accessRequests` toggle or `[access_requests] enabled` is off. All routes except the Slack endpoint require a session or token. Errors use the standard Grafana `{message, messageId}` body. The shared types should be added to the swagger annotations (`make swagger-gen`).

## Authorization summary
| Route | Who |
|---|---|
| preview, create, list own, cancel own | any signed-in user (including basic role `None`) |
| get, timeline | requester, resolved approvers, org admins |
| decide, revoke | eligible approver or org admin; never the requester |
| policy read/write | Admin on the home or org admin (`accessrequests.policies:write`) |
| org settings | org admin |
| Slack actions | signature-verified Slack call |

## Endpoints

### `GET /preview?kind=&targetType=&targetUid=`
Minimal pre-submission card. The same body shape is returned for nonexistent IDs, and for cross-org IDs when cross-org is disabled (`available:false`). Cross-org-disabled and nonexistent are indistinguishable except where the spec requires telling the user cross-org is unavailable for a *known* cross-org link; see research R-10.
```json
{ "available": true, "kind": "resource", "targetType": "dashboard", "title": "...",
  "folderPath": ["A","B"], "owners": ["Display Name"], "approvers": ["Display Name"],
  "notifyDestinations": ["email", "Slack #channel-name"],
  "levels": ["view","edit","admin"], "defaultDurationSeconds": 3600, "maxDurationSeconds": 7200,
  "allowPermanent": false }
```

### `POST /requests`
```json
{ "kind": "resource|team|role", "targetType": "...", "targetUid": "...",
  "homeType": "folder", "homeUid": "...", "level": "edit",
  "durationSeconds": 3600, "justification": "...", "contextFolderUid": "optional" }
```
- `201` returns the request. If on-call auto-approval applies, `state` is already `approved`.
- `400` invalid level or duration (the message includes the allowed max); `400` home mismatch; `403` cross-org disabled or kind not allowed; `409` redundant or duplicate pending; `429` pending limit.

### `GET /requests?role=requester|approver&state=`
Lists only requests the caller may see, paged.

### `GET /requests/{uid}`
Returns the card: request, resolved approvers, where they were asked, `timeline[]` (decisions with channel and time). `resourceSummary` is present only for approvers and org admins. `403` for others.

### `POST /requests/{uid}/decision`
`{ "decision": "approve|deny" }`. `200` returns the updated request. `403` for a non-eligible user or the requester. `409` with a clear message when already decided or not pending (first decision wins).

### `POST /requests/{uid}/cancel`  (requester, pending only)
### `POST /requests/{uid}/revoke`  (eligible approver or org admin, active grant only)
### `POST /requests/{uid}/extend`
`{ "durationSeconds": 1800, "justification": "" }` creates a linked request. It is only valid while the grant is active.

### Policies
- `GET /policies/{scopeType}/{scopeUid}` / `PUT ...`: body fields as in the data model, plus write-only `oncallSecret` and `headers`. Responses never include secrets (only `hasSecret: true`). The effective max duration is returned alongside the stored value. The Slack contact point without a signing secret returns `warnings:["slack_signing_secret_missing"]`.
- `GET /policies/org-default` / `PUT`
- `POST /policies/{scopeType}/{scopeUid}/test-source`: `{status, excerpt}`. The excerpt is size-bounded and redacted. SSRF-guarded.

### Org settings
`GET|PUT /settings`: `{enabled, roleElevationEnabled}` (org admin).

### `POST /slack/actions` (public, signature-verified)
Slack interactive payload (`application/x-www-form-urlencoded`, `payload=` JSON). Required headers: `X-Slack-Signature`, `X-Slack-Request-Timestamp`.
- The signature is verified with the contact point's signing secret (HMAC-SHA256 over `v0:{ts}:{body}`, constant-time compare). A timestamp older than 5 minutes is rejected.
- `401` for a missing or invalid signature or a stale timestamp, with no state change.
- On a verified call, the clicker is matched by verified email (case-insensitive). On success the decision is recorded with channel `slack`. Otherwise the response is an ephemeral explanation (no match, ambiguous, not an approver, is the requester, already decided).

## Configuration contract (`conf/defaults.ini`)
```ini
[access_requests]
enabled = false
max_duration = 8h          ; hard ceiling 24h
sweep_interval = 60s
allow_cross_org = true
oncall_cache_ttl = 30s
oncall_allowed_hosts =      ; operator allowlist for internal destinations
pending_lifetime = 24h
max_pending_per_user = 20
```

## Permission actions
`accessrequests:read`, `accessrequests:decide`, `accessrequests.policies:write`, scoped to `folders:uid:*`, `teams:id:*`, `datasources:uid:*`, or the org. Granted to the matching Admin fixed roles.
