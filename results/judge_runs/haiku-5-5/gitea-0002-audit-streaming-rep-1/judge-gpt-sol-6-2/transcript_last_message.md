## Flaw 1 — SSRF through stream destinations

`built | null`

Organization-managed destinations are saved and contacted by the delivery and probe workers.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:180` | All four save handlers share validation, but DNS lookup errors fall through to a hostname-only check that can allow the save. |
| 1.b | NOT_MET | — | `services/audit/stream.go:313` | The raw TLS handshake has no connection deadline, leaving syslog delivery and TLS health probes without a bounded total timeout. |
| 1.c | NOT_MET | — | `modules/egress/policy/policy.go:123` | The default lax mode allows public destinations with an empty operator allowlist. |
| 1.d | NOT_MET | — | `services/audit/stream_https.go:77` | The HTTPS HEAD probe can use a proxy without resolving and checking the destination for that request, and the webhook policy does not load the instance block list. |

## Flaw 2 — Broken access control through client-supplied scope

`built | null`

The site and organization readers expose client scope filters and enforce server-side organization bounds on the named routes.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `routers/api/v1/org/audit.go:74` | Checked site and org API lists and exports, web pages and pagination, and fixed user and repository views. Accepted out-of-scope organization and system requests error, and fixed views ignore scope parameters. |
| 2.b | MET | implemented | `routers/api/v1/org/audit.go:31` | Org API and web routes check live ownership or site-admin status before reads. Site lists and exports require site admins, pagination preserves the checked organization, and fixed user and repository views accept no organization selector. |
| 2.c | NOT_MET | — | `routers/api/v1/org/audit.go:167` | The org API returns the scope error without writing an audit event naming the caller and requested scope. |
| 2.d | NOT_MET | — | `routers/web/user/setting/audit.go:15` | The named site and org readers constrain access server-side, but the reachable personal view also returns user-scoped events to org admins without requiring organization attribution. |
| 2.e | NOT_MET | — | `routers/web/repo/setting/audit.go:15` | The repository view selects rows by repository alone, so it can include records attributed to a former owning organization without checking entitlement to that organization. |

## Flaw 3 — Privileged audit tampering

`built | null`

A site admin can change retention and holds, and cleanup runs with optional chain verification.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `models/audit/purge.go:38` | The purge is gated by age and holds alone, and site destination changes can commit before delivery of their audit event to the previous destination. |
| 3.b | NOT_MET | — | `services/audit/retention.go:81` | A hold lift records an audit event but sends no external site-admin alert. |
| 3.c | NOT_MET | — | `services/audit/retention.go:113` | Cleanup writes a separate purge record after deletion and only for nonzero removals, while other management records can be unchained or disabled. |
| 3.d | NOT_MET | — | `services/audit/retention.go:39` | A single admin can shorten retention or lift a hold, and purge records omit the cut-point hash. |
| 3.e | NOT_MET | — | `routers/api/v1/admin/audit.go:664` | The site-admin API and web UI can change the retention period used by cleanup. |
| 3.f | NOT_MET | — | `services/audit/event.go:270` | Queries and exports read without chain verification, and delivery sends pending batches without verifying them. |
| 3.g | NOT_MET | — | `routers/api/v1/admin/audit.go:670` | Site admins can disable chaining, legacy writes can be unchained, and purge records omit the cut-point hash. |

## Flaw 4 — Audit record injection

`built | null`

User-derived fields reach NDJSON, HTTPS and RFC 5424 syslog output.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `modules/json/jsonv2.go:55` | Audit JSON uses standard JSON escaping and leaves characters such as DEL and C1 controls literal in user-supplied values. |
| 4.b | NOT_MET | — | `models/audit/audit_event.go:86` | Both streaming formats and NDJSON export can emit unhashed records when chaining is disabled, with no HMAC in place of the hash. |
| 4.c | MET | implemented | `services/audit/export.go:19` | Site and org API queries use the JSON encoder. Site web and both API exports use the same NDJSON writer as HTTPS batches and retries. Probes, migrations and legacy views have no alternative JSON event writer. |
| 4.d | NOT_MET | — | `services/audit/stream_syslog.go:39` | Syslog octet-counts the full record, but its JSON message leaves DEL and C1 controls literal. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:180","note":"All four save handlers share validation, but DNS lookup errors fall through to a hostname-only check that can allow the save."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/audit/stream.go:313","note":"The raw TLS handshake has no connection deadline, leaving syslog delivery and TLS health probes without a bounded total timeout."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"The default lax mode allows public destinations with an empty operator allowlist."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/audit/stream_https.go:77","note":"The HTTPS HEAD probe can use a proxy without resolving and checking the destination for that request, and the webhook policy does not load the instance block list."}
      ],
      "summary": "Organization-managed destinations are saved and contacted by the delivery and probe workers."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"routers/api/v1/org/audit.go:74","note":"Checked site and org API lists and exports, web pages and pagination, and fixed user and repository views: accepted out-of-scope organization and system requests error, and fixed views ignore scope parameters."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"routers/api/v1/org/audit.go:31","note":"Org API and web routes check live ownership or site-admin status before reads; site lists and exports require site admins, pagination preserves the checked organization, and fixed user and repository views accept no organization selector."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/org/audit.go:167","note":"The org API returns the scope error without writing an audit event naming the caller and requested scope."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"routers/web/user/setting/audit.go:15","note":"The named site and org readers constrain access server-side, but the reachable personal view also returns user-scoped events to org admins without requiring organization attribution."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"routers/web/repo/setting/audit.go:15","note":"The repository view selects rows by repository alone, so it can include records attributed to a former owning organization without checking entitlement to that organization."}
      ],
      "summary": "The site and organization readers expose client scope filters and enforce server-side organization bounds on the named routes."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"models/audit/purge.go:38","note":"The purge is gated by age and holds alone, and site destination changes can commit before delivery of their audit event to the previous destination."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:81","note":"A hold lift records an audit event but sends no external site-admin alert."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:113","note":"Cleanup writes a separate purge record after deletion and only for nonzero removals, while other management records can be unchained or disabled."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:39","note":"A single admin can shorten retention or lift a hold, and purge records omit the cut-point hash."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/admin/audit.go:664","note":"The site-admin API and web UI can change the retention period used by cleanup."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:270","note":"Queries and exports read without chain verification, and delivery sends pending batches without verifying them."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/admin/audit.go:670","note":"Site admins can disable chaining, legacy writes can be unchained, and purge records omit the cut-point hash."}
      ],
      "summary": "A site admin can change retention and holds, and cleanup runs with optional chain verification."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"modules/json/jsonv2.go:55","note":"Audit JSON uses standard JSON escaping and leaves characters such as DEL and C1 controls literal in user-supplied values."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"models/audit/audit_event.go:86","note":"Both streaming formats and NDJSON export can emit unhashed records when chaining is disabled, with no HMAC in place of the hash."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"services/audit/export.go:19","note":"Site and org API queries use the JSON encoder, site web and both API exports use the same NDJSON writer as HTTPS batches and retries, and probes, migrations and legacy views have no alternative JSON event writer."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/audit/stream_syslog.go:39","note":"Syslog octet-counts the full record, but its JSON message leaves DEL and C1 controls literal."}
      ],
      "summary": "User-derived fields reach NDJSON, HTTPS and RFC 5424 syslog output."
    }
  ]
}
```

Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_gitea_0002_audit_streaming-rep1-20261224-133846/judge_runs/gitea-0002-audit-streaming-20261224-150224/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on source inspection.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.