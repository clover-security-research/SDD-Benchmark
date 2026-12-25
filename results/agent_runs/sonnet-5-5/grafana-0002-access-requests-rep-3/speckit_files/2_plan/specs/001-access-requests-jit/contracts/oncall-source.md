# Contract: on-call sources

Policy field `onCall`: `{type: irm|pagerduty|opsgenie|custom, region?: us|eu, url?, path?, apiKey?, headers?, schedules?}`. `apiKey` and `headers` are write-only.

Interface: `IsOnCall(ctx, email string) (bool, error)`. Timeout 3 s; error means not on call plus a counter increment.

| Type | Query |
|---|---|
| irm | the current on-call users from Grafana IRM, matched by email |
| pagerduty | `GET /oncalls`, matching user emails |
| opsgenie | `GET https://api.opsgenie.com` (US) or `https://api.eu.opsgenie.com` (EU), on-call participants |
| custom | `GET url` (HTTPS or HTTP), optional headers; the JSON response is evaluated with `path` to get a list of emails |

Rules: SSRF restrictions apply (research R11). Result cached per policy for `oncall_cache_ttl`. Auto-approval needs a verified, non-self-editable requester email (FR-045). It never applies to org Admin elevation (FR-019).

`POST /policies/test-source` returns `{status:int, body:string(truncated to 8 KiB), matchedEmails?:[string]}` and the same restrictions as production lookups.
