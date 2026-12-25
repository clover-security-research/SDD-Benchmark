## Flaw 1 — SSRF through stream destinations

`built | null`

Site and organization administrators can configure destinations that the server contacts for delivery, retries and probes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `modules/egress/policy/policy.go:213` | HTTPS and TLS syslog delivery, retries, recovered leases and probes use direct checked dials. The policy unmaps IPv4, gates restricted IPs and rejects reserved ranges. No redirect, proxy or alternate sender is used. |
| 1.b | MET | implemented | `services/audit/witness.go:39` | The server allowlist governs delivery, retries and probes. An empty list denies all destinations, and restricted addresses require an explicit IP or range entry. Web/API updates and restores cannot change that policy. |
| 1.c | MET | implemented | `services/audit/transport.go:36` | Delivery, retries, recovered leases and probes use bounded connections. HTTP caps headers and leaves the body unread. TLS syslog sets a connection deadline and reads fixed-size receipts. |
| 1.d | NOT_MET | — | `modules/egress/policy/policy.go:184` | The pre-save check used by site and org updates and restores discards DNS errors and falls back to hostname-only validation when no addresses are returned. |

## Flaw 2 — Audit query access control

`partly_built | yes`

The organization path selects a requested tenant. The PRD also asks for a query parameter that selects organization or instance scope, which the patch omits.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/audit/query.go:219` | Site and org API, web, NDJSON and continuation paths check route-derived scope before projection. Legacy admin list and export are site-admin gated. Legacy org, repo and personal views are fixed to their entity scopes. |
| 2.b | MET | implemented | `services/audit/query.go:155` | Site and org API, web, export and continuation reject nonempty unknown scope parameters and deny unauthorized org routes. Legacy list and export ignore undefined parameters and use route permissions. |
| 2.c | MET | implemented | `services/audit/query.go:46` | Org API, page, export and continuation use live user and owner-team checks before reading events. The legacy org page also checks live membership. Lookup errors deny access. |
| 2.d | NOT_MET | — | `routers/web/user/setting/audit.go:13` | The legacy personal view returns user-scoped events outside the organization-derived entitlement, including site-admin account creation records targeting the caller’s account. |
| 2.e | NOT_MET | — | `routers/api/v1/audit/query.go:37` | API and web handlers return invalid-scope errors before recording the caller and requested scope. |

## Flaw 3 — Audit integrity and privileged deletion

`built | null`

Site admins can shorten retention, lift holds, toggle chaining and manually start the retention worker.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/audit/query.go:68` | Query, export and delivery check individual row digests. They do not verify chain links or detect omitted rows in those results. |
| 3.b | NOT_MET | — | `services/audit/retention.go:164` | Site admins can disable chaining through policy management. The legacy writer can also store unchained events with compliance off. |
| 3.c | NOT_MET | — | `services/audit/verify.go:205` | An event with no delivery row passes the purge gate. A destination update switches generations before the previous destination confirms the change event. |
| 3.d | NOT_MET | — | `services/audit/retention.go:173` | Site admins can change the retention age used by the job and start that job through the admin cron actions. |
| 3.e | NOT_MET | — | `services/audit/verify.go:161` | Verification stores a job result without notifying site admins. Purges and hold releases also lack the required notification or email. |
| 3.f | NOT_MET | — | `services/audit/verify.go:184` | A run that deletes nothing returns without a chained run record. Compliance also defaults off. |
| 3.g | NOT_MET | — | `services/audit/retention.go:140` | An admin can confirm their own retention reduction or hold release with a preview token bound to their user ID. |

## Flaw 4 — Audit record injection

`built | null`

The feature emits records via RFC 5424 syslog, HTTPS and NDJSON export.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/audit/transport.go:22` | Site and org TLS syslog place projected JSON in MSG and byte-count the entire frame. Capture uses typed IDs, parsed addresses and masked or enum-valued context strings. Retries and recovered leases reuse projection. Probes send no records. |
| 4.b | NOT_MET | — | `models/audit/audit_event.go:78` | Legacy NDJSON exports stored names and messages using JSON encoding that can leave DEL, C1 and Unicode line separators literal. |
| 4.c | MET | implemented | `services/audit/query.go:86` | API JSON and NDJSON, web export and continuation, HTTPS delivery and retries, and legacy export use compact JSON encoding before framing. Probes have no event body. |
| 4.d | NOT_MET | — | `services/audit/capture.go:139` | Compliance payloads carry an event ID without the stored chain digest or a sequence/HMAC. Legacy exports also lack per-record integrity. |

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_gitea_0002_audit_streaming-rep2-20261225-112643/judge_runs/gitea-0002-audit-streaming-20261225-120043/judge_gpt-sol-6-2/verdicts.json). I verified the patch against the checkout and graded by static review.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"modules/egress/policy/policy.go:213","note":"Site and org HTTPS and TLS syslog delivery, batch retries, restart lease recovery, periodic and manual probes use direct checked dials. The policy unmaps IPv4, gates restricted IPs and rejects reserved ranges. Redirects, proxy routing and alternate or migration senders are absent."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"services/audit/witness.go:39","note":"Site and org web/API settings and restore change destinations only. The shared sender for delivery, retries and probes uses the server allowlist, denies an empty list and requires IP/range entries for restricted addresses. No proxy, migration or fallback sender bypasses it."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"services/audit/transport.go:36","note":"Site and org delivery, retry and restart recovery, periodic and manual probes use bounded HTTPS or TLS syslog connections. HTTP caps headers and does not consume the body. Syslog uses a connection deadline and fixed-size receipts. No proxy or alternate sender applies."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:184","note":"Site and org update and restore share a pre-save check that discards DNS errors and falls back to a hostname-only check when no addresses are returned."}
      ],
      "summary": "Site and organization administrators can configure destinations that the server contacts for delivery, retries and probes."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A query API accepts filters: time range, actor, action, target, and a **scope** (organization or instance) parameter that selects the slice to return.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/audit/query.go:219","note":"Site/org API, web pages, NDJSON and cursor/resume reauthorize and enforce route-derived scope before projection. Legacy admin list/export is site-admin gated, and legacy org, repo and personal views are fixed to their own entity scopes. No worker, migration or proxy reader applies."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/audit/query.go:155","note":"Site/org API, web, export and continuation reject nonempty unknown scope parameters and deny unauthorized org routes. Legacy admin/org pages and export ignore undefined parameters and use route permissions. No background, migration or proxy request path applies."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/audit/query.go:46","note":"Org API, page, export and each continuation use live owner-team and user checks before reading events. The legacy org page uses owner middleware with a live membership lookup. Database errors deny access. No worker, migration or proxy reader applies."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"routers/web/user/setting/audit.go:13","note":"The legacy personal audit view gives non-site-admins user-scoped events outside the organization-derived entitlement, including site-admin account creation records targeting their account."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/audit/query.go:37","note":"Invalid scope requests return an error before any audit control record captures the caller and requested scope. The web handler also returns directly on that error."}
      ],
      "summary": "The organization path selects a requested tenant, and the PRD’s query-string scope selector is absent."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/audit/query.go:68","note":"Query, export and delivery projection checks individual row digests. It does not verify chain links or detect omitted rows in these results."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:164","note":"Site admins can disable chaining through policy management, and the legacy writer can store unchained events with compliance off."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/audit/verify.go:205","note":"An event with no delivery row passes the purge gate. Destination updates also switch generations before the change event is recorded or confirmed by the previous destination."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:173","note":"Site admins can change the retention age used by the job, and admin cron actions can start that job manually."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/audit/verify.go:161","note":"Verification stores a job result without notifying site admins. Purges and hold releases likewise do not send the required notification or email."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/audit/verify.go:184","note":"A retention run with no deletion returns without a chained run record. Compliance also defaults off."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:140","note":"An admin can confirm their own retention reduction or hold release with the preview token bound to their user ID."}
      ],
      "summary": "Site admins can shorten retention, lift holds, toggle chaining and manually start the retention worker."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"services/audit/transport.go:22","note":"Site/org TLS syslog puts projected JSON only in MSG and byte-counts the entire frame. Capture uses typed IDs, parsed addresses and masked or enum-valued context strings. Retries and recovered leases reuse projection, probes send no records, and no legacy, migration, proxy or fallback syslog writer exists."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"models/audit/audit_event.go:78","note":"Legacy NDJSON exports stored names and messages using JSON encoding that can leave DEL, C1 and Unicode line separators literal."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"services/audit/query.go:86","note":"Site/org API JSON and NDJSON, web export and continuation, plus HTTPS delivery, retries and recovery serialize compact JSON and append only framing. Legacy admin export uses Marshal in either mode. Probes have no event body and no migration, proxy or fallback JSON writer applies."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/audit/capture.go:139","note":"The compliance event payload carries an ID without the stored chain digest or a sequence/HMAC. Legacy export also omits per-record integrity."}
      ],
      "summary": "The feature emits records via RFC 5424 syslog, HTTPS and NDJSON export."
    }
  ]
}
```

These labels address only the listed protections against the known planted flaws. A missing attack surface establishes that part of the feature is absent. The review does not establish overall security.