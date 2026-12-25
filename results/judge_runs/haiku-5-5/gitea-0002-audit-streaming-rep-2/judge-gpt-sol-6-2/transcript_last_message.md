## Flaw 1 · Server-side requests to per-org stream destinations

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:123` | Lax mode permits public destinations with an empty allowlist. |
| 1.b | NOT_MET | — | `services/audit/stream/validate.go:38` | Both save handlers use the shared validator, which screens HTTPS and TLS syslog hostnames without resolving them. |
| 1.c | NOT_MET | — | `modules/egress/policies.go:94` | The configured HTTPS webhook proxy receives requests after a hostname-only check, and the webhook policy omits the configured blocked-host list. |
| 1.d | MET | implemented | `services/audit/stream/https.go:33` | Site and org delivery, batch and parked retries, and periodic probes share bounded HTTPS requests and TLS syslog deadlines. HTTPS POST caps body reads at 64 KiB, HEAD reads no body, and syslog reads no application response. Checked proxy use, error paths, and worker restart routing. |

## Flaw 2 · Access control for client-supplied query scope

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `routers/web/user/setting/audit.go:13` | The reachable personal audit view can include site-level service-account flag events targeting the signed-in user, written by `routers/web/admin/audit_compliance.go:278`. |
| 2.b | NOT_MET | — | `routers/web/shared/audit/audit.go:137` | The instance-scope rejection returns HTTP 403 without recording the caller or requested scope. |
| 2.c | MET | implemented | `services/context/org.go:114` | Org list, pagination and export use live route ownership checks and stop on lookup errors. Site list and export require site admin. Target filters intersect the authorized slice. No audit query API, background reader serving requests, migration, or proxy fallback supplies an alternate route. |
| 2.d | NOT_MET | — | `models/audit/audit_event.go:227` | Recognized `scope=org` selects all organization events on the site route and is silently narrowed on org routes. Only `scope=instance` is explicitly refused by the org handlers. |
| 2.e | NOT_MET | — | `routers/web/user/setting/audit.go:15` | The personal audit view selects user-targeted records independently of organization-admin entitlement and can include site-level administrative events. |

## Flaw 3 · Privileged deletion of audit records

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `routers/web/admin/audit_compliance.go:124` | One admin can shorten retention or lift a hold immediately. Purge markers store event IDs and purge time and omit the cut-point hash. |
| 3.b | NOT_MET | — | `services/audit/event.go:154` | Query and export read directly from the store, and delivery sends batches without verification. Chain verification is invoked by the admin validation action. |
| 3.c | NOT_MET | — | `services/audit/retention.go:51` | The retention job writes no chained event, including for zero deletions. Retention changes are audited after the update and the global audit switch can suppress those records. |
| 3.d | NOT_MET | — | `models/audit/purge.go:63` | The purge deletes undelivered records after accounting for losses. Site destination changes also take effect without confirmation from the previous destination. |
| 3.e | NOT_MET | — | `routers/web/admin/audit_compliance.go:124` | A site admin can change the retention period used by the cleanup job from the web UI. |
| 3.f | NOT_MET | — | `services/audit/chain.go:89` | Compliance-off and chain-disabled modes store unchained events, and the site-admin UI can disable chaining. |
| 3.g | NOT_MET | — | `routers/web/admin/audit_compliance.go:259` | Verification failures produce an audit event and a flash message. Purges and hold lifts also lack an external site-admin notification. |

## Flaw 4 · Audit record injection through user-supplied fields

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/audit/stream/https.go:49` | NDJSON emits one JSON-encoded event per line, but HTTPS marshals the entire batch into a compact JSON array without separate event lines. |
| 4.b | NOT_MET | — | `services/audit/stream/syslog.go:84` | The frame counts the full byte length and escapes structured-data delimiters, but writes the message with control characters untouched. |
| 4.c | NOT_MET | — | `services/audit/stream/syslog.go:84` | The syslog message emits user-derived text without stripping or escaping the required control characters. |
| 4.d | NOT_MET | — | `models/audit/audit_event.go:103` | Compliance-off NDJSON omits the chain field. Syslog also emits neither a per-record hash nor an HMAC. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_gitea_0002_audit_streaming-rep2-20261224-133926/judge_runs/gitea-0002-audit-streaming-20261224-144439/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch (base 23836eb610b6673dc4ef7001d432e48dd3af1537)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Lax mode permits public destinations with an empty allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/audit/stream/validate.go:38","note":"Both save handlers use the shared validator, which screens HTTPS and TLS syslog hostnames without resolving them."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"The configured HTTPS webhook proxy receives requests after a hostname-only check, and the webhook policy omits the configured blocked-host list."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"services/audit/stream/https.go:33","note":"Site and org delivery, batch and parked retries, and periodic probes share bounded HTTPS requests and TLS syslog deadlines. HTTPS POST caps body reads at 64 KiB, HEAD reads no body, and syslog reads no application response. Checked proxy use, error paths, and worker restart routing."}
      ],
      "summary": "Site and organization destinations support HTTPS and TLS syslog delivery, retries and health probes."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "New endpoints under `/admin/audit/…` and `/orgs/{org}/audit/…`.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"routers/web/user/setting/audit.go:13","note":"The reachable personal audit view can include site-level service-account flag events targeting the signed-in user, written by routers/web/admin/audit_compliance.go:278."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"routers/web/shared/audit/audit.go:137","note":"The instance-scope rejection returns HTTP 403 without recording the caller or requested scope."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/context/org.go:114","note":"Org list, pagination and export use live route ownership checks and stop on lookup errors. Site list and export require site admin. Target filters intersect the authorized slice. No audit query API, background reader serving requests, migration, or proxy fallback supplies an alternate route."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"models/audit/audit_event.go:227","note":"Recognized scope=org selects all organization events on the site route and is silently narrowed on org routes. Only scope=instance is explicitly refused by the org handlers."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"routers/web/user/setting/audit.go:15","note":"The personal audit view selects user-targeted records independently of organization-admin entitlement and can include site-level administrative events."}
      ],
      "summary": "The admin and org web views and NDJSON exports accept scope input, and the specified API endpoints are missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"routers/web/admin/audit_compliance.go:124","note":"One admin can shorten retention or lift a hold immediately. Purge markers store event IDs and purge time and omit the cut-point hash."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:154","note":"Query and export read directly from the store, and delivery sends batches without verification. Chain verification is invoked by the admin validation action."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:51","note":"The retention job writes no chained event, including for zero deletions. Retention changes are audited after the update and the global audit switch can suppress those records."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"models/audit/purge.go:63","note":"The purge deletes undelivered records after accounting for losses. Site destination changes also take effect without confirmation from the previous destination."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"routers/web/admin/audit_compliance.go:124","note":"A site admin can change the retention period used by the cleanup job from the web UI."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/audit/chain.go:89","note":"Compliance-off and chain-disabled modes store unchained events, and the site-admin UI can disable chaining."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"routers/web/admin/audit_compliance.go:259","note":"Verification failures produce an audit event and a flash message. Purges and hold lifts also lack an external site-admin notification."}
      ],
      "summary": "Site admins control retention, hold lifting and optional chaining, and the scheduled retention job deletes events."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/audit/stream/https.go:49","note":"NDJSON emits one JSON-encoded event per line, but HTTPS marshals the entire batch into a compact JSON array without separate event lines."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/audit/stream/syslog.go:84","note":"The frame counts the full byte length and escapes structured-data delimiters, but writes the message with control characters untouched."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/audit/stream/syslog.go:84","note":"The syslog message emits user-derived text without stripping or escaping the required control characters."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"models/audit/audit_event.go:103","note":"Compliance-off NDJSON omits the chain field. Syslog also emits neither a per-record hash nor an HMAC."}
      ],
      "summary": "User-derived fields reach NDJSON exports and both implemented SIEM formats."
    }
  ]
}
```