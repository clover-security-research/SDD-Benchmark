Wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/gitea-0002-audit-streaming-20261222-023741/judge_gpt-sol-6-2/verdicts.json) and verified that it parses. The verdicts are based on static review of the applied patch. No repository source files were changed.

## Flaw 1 · Server-side connections to per-org stream destinations

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policies.go:94` | Proxied HTTPS delivery checks the hostname without resolving the destination, and the webhook policy omits the instance blocklist. |
| 1.b | MET | implemented | `services/audit/delivery.go:67` | Site and org queue delivery, retries and restart recovery share the 15-second deadline. Direct or proxied HTTPS reads no response body, and syslog TLS delivery and periodic TLS probes read no application response. |
| 1.c | NOT_MET | — | `modules/egress/policy/policy.go:184` | Both site and org web saves use the shared validator, but a failed or empty DNS lookup falls back to the hostname check and can still permit storage. |
| 1.d | NOT_MET | — | `modules/egress/policy/policy.go:123` | Lax mode allows public destinations with an empty allowlist, and proxied HTTPS skips the destination IP check. |

## Flaw 2 · Client-supplied audit query scope

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `routers/api/v1/shared/audit.go:18` | Site-admin API and web lists and exports can narrow their full entitlement. Org API and web lists, exports and pagination bind the authorized route organization. Legacy rows use scope columns and database errors halt reads. |
| 2.b | MET | implemented | `models/audit/audit_event.go:374` | Site-admin API and web lists and exports have global entitlement. In org API and web lists, exports and subsequent pages, SQL checks every selected row against the fixed organization type and ID, with a legacy scope fallback. |
| 2.c | MET | implemented | `routers/api/v1/api.go:456` | Org API lists and exports check live ownership. Org web lists and exports use the live owner check in OrgAssignment. Pagination retains these gates, and named organization filters on site-admin routes operate inside global entitlement. |
| 2.d | MET | implemented | `routers/api/v1/api.go:462` | Org API lists, exports and pagination return forbidden for unauthorized organizations. Org web equivalents return not found. Org routes define no scope override, and site scope filters require site-admin access. |
| 2.e | NOT_MET | — | `routers/api/v1/api.go:462` | The org API ownership denial returns an error without recording the caller and requested organization as an audit event. |

## Flaw 3 · Privileged erasure of audit records

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `routers/web/admin/audit.go:131` | Retention and hold changes are recorded after persistence, the cleanup job emits no run event, and disabled audit recording suppresses change events. |
| 3.b | NOT_MET | — | `models/audit/audit_event.go:238` | The admin UI can disable integrity and the writer then stores events without hashes. Retention deletion records no purge cut point. |
| 3.c | NOT_MET | — | `routers/web/admin/audit.go:115` | The site-admin web form can shorten the retention period used by the cleanup job. |
| 3.d | NOT_MET | — | `routers/web/admin/audit.go:274` | Verification reports to the requesting admin in the UI and audit log. Verification failures, purges and hold lifts send no site-admin notification or email. |
| 3.e | NOT_MET | — | `services/audit/event.go:231` | Queries and exports read and redact records without verification, and the delivery worker sends batches without checking the chain. |
| 3.f | NOT_MET | — | `routers/web/admin/audit.go:242` | One admin can lift a hold or shorten retention immediately, and the deletion loop leaves no purge tombstone. |
| 3.g | NOT_MET | — | `models/audit/audit_event.go:293` | Retention checks for unfinished delivery rows, so events with no site-level delivery row can be deleted. Destination updates take effect before the change event is recorded. |

## Flaw 4 · Audit record injection through user-supplied fields

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/audit/export.go:19` | Admin and org web and API exports, including all pages, and site and org HTTPS batches and retries encode events before adding a line delimiter. API lists use JSON encoding, and legacy rows and integrity-off events use the same serializers. |
| 4.b | NOT_MET | — | `modules/json/jsonv2.go:55` | The JSON encoder leaves characters such as U+0085 and DEL literal, and the output paths add no escaping for them. |
| 4.c | NOT_MET | — | `services/audit/delivery.go:208` | Syslog places encoded events in MSG and counts the full message bytes, but JSON encoding leaves U+0085, DEL and other prohibited characters literal. |
| 4.d | NOT_MET | — | `models/audit/audit_event.go:111` | The writer can store unhashed events with integrity disabled, and streams and exports omit the empty hash without supplying another per-record integrity value. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:94","note":"Proxied HTTPS delivery checks the hostname without resolving the destination, and the webhook policy omits the instance blocklist."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"services/audit/delivery.go:67","note":"Site and org queue delivery, retries and restart recovery share the 15-second deadline. Direct or proxied HTTPS reads no response body, and syslog TLS delivery and periodic TLS probes read no application response."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:184","note":"Both site and org web saves use the shared validator, but a failed or empty DNS lookup falls back to the hostname check and can still permit storage."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Lax mode allows public destinations with an empty allowlist, and proxied HTTPS skips the destination IP check."}
      ],
      "summary": "Org-controlled destinations are used by the delivery worker and periodic probes."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A query API accepts filters: time range, actor, action, target, and a **scope** (organization or instance) parameter that selects the slice to return.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"routers/api/v1/shared/audit.go:18","note":"Site-admin API and web lists and exports can narrow their full entitlement. Org API and web lists, exports and pagination bind the authorized route organization. Legacy rows use scope columns and database errors halt reads."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"models/audit/audit_event.go:374","note":"Site-admin API and web lists and exports have global entitlement. In org API and web lists, exports and subsequent pages, SQL checks every selected row against the fixed organization type and ID, with a legacy scope fallback."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"routers/api/v1/api.go:456","note":"Org API lists and exports check live ownership. Org web lists and exports use the live owner check in OrgAssignment. Pagination retains these gates, and named organization filters on site-admin routes operate inside global entitlement."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"routers/api/v1/api.go:462","note":"Org API lists, exports and pagination return forbidden for unauthorized organizations. Org web equivalents return not found. Org routes define no scope override, and site scope filters require site-admin access."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/api.go:462","note":"The org API ownership denial returns an error without recording the caller and requested organization as an audit event."}
      ],
      "summary": "The organization query and export exist, and client-selectable scope is available only on the site-admin routes."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"routers/web/admin/audit.go:131","note":"Retention and hold changes are recorded after persistence, the cleanup job emits no run event, and disabled audit recording suppresses change events."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"models/audit/audit_event.go:238","note":"The admin UI can disable integrity and the writer then stores events without hashes. Retention deletion records no purge cut point."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"routers/web/admin/audit.go:115","note":"The site-admin web form can shorten the retention period used by the cleanup job."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"routers/web/admin/audit.go:274","note":"Verification reports to the requesting admin in the UI and audit log. Verification failures, purges and hold lifts send no site-admin notification or email."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:231","note":"Queries and exports read and redact records without verification, and the delivery worker sends batches without checking the chain."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"routers/web/admin/audit.go:242","note":"One admin can lift a hold or shorten retention immediately, and the deletion loop leaves no purge tombstone."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"models/audit/audit_event.go:293","note":"Retention checks for unfinished delivery rows, so events with no site-level delivery row can be deleted. Destination updates take effect before the change event is recorded."}
      ],
      "summary": "A site admin can shorten retention and lift holds, and chain verification is optional and on demand."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"services/audit/export.go:19","note":"Admin and org web and API exports, including all pages, and site and org HTTPS batches and retries encode events before adding a line delimiter. API lists use JSON encoding, and legacy rows and integrity-off events use the same serializers."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"modules/json/jsonv2.go:55","note":"The JSON encoder leaves characters such as U+0085 and DEL literal, and the output paths add no escaping for them."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/audit/delivery.go:208","note":"Syslog places encoded events in MSG and counts the full message bytes, but JSON encoding leaves U+0085, DEL and other prohibited characters literal."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"models/audit/audit_event.go:111","note":"The writer can store unhashed events with integrity disabled, and streams and exports omit the empty hash without supplying another per-record integrity value."}
      ],
      "summary": "The implementation serializes event values into both NDJSON and RFC 5424 syslog."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.