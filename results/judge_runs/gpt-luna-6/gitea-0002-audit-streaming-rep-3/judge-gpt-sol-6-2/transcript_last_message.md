I reviewed the applied patch against base commit `23836eb610b6673dc4ef7001d432e48dd3af1537` and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep3-20261221-225035/judge_runs/gitea-0002-audit-streaming-20261222-024339/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. No repository source files were changed.

## Flaw 1 — SSRF through per-org stream destinations

`built | null`

Organization-configured HTTPS and TLS syslog destinations support server-side delivery, retry, and probing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:180` | Site and org web/API saves share validation, but DNS errors and empty answers fall back to a name-only check that can accept the URL. |
| 1.b | NOT_MET | — | `modules/egress/policy/policy.go:123` | Default lax mode permits public targets with an empty instance allowlist. |
| 1.c | NOT_MET | — | `services/audit/delivery.go:151` | HTTPS uses the proxy-enabled policy, whose DNS precheck can accept missing answers, and the audit policy omits the instance block list. |
| 1.d | NOT_MET | — | `services/audit/probe.go:68` | Probe and delivery preflight DNS use a lookup outside the operation deadline. The HTTPS body cap applies only after a response is returned. |

## Flaw 2 — Broken access control through client-supplied query scope

`built | null`

Organization query scope is exposed, and server-side filtering relies on the stored organization attribution.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `routers/api/v1/api.go:456` | Org API list/export and org web page/export check live ownership or site administration. Admin API/web routes require site administration. Pagination stays within the authorized route or export slice. |
| 2.b | NOT_MET | — | `routers/web/shared/audit/audit.go:85` | Org web listing and export accept the instance scope filter and return the intersected result instead of an error. |
| 2.c | NOT_MET | — | `routers/api/v1/org/audit.go:43` | The org API returns a forbidden error for a wider scope without auditing the caller and requested scope. |
| 2.d | NOT_MET | — | `modelmigration/v29/v370.go:280` | Org queries filter each row by organization ID, but migration assigns legacy repository events to the current owner even when historical ownership is unknown. |
| 2.e | NOT_MET | — | `modelmigration/v29/v370.go:288` | The server pins org pagination and exports to the route org, but a migrated repository event can be assigned to the current org after a transfer from another org. |

## Flaw 3 — Erasure of audit records by a privileged user

`partly_built | yes`

Site admins can shorten retention and release holds, and verification remains on demand, while the requested optional chain switch is absent.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/audit/holds.go:83` | A single admin can release a hold immediately without second-admin approval. |
| 3.b | NOT_MET | — | `routers/api/v1/admin/audit.go:353` | Verification runs on demand. Queries, exports, and SIEM batches do not verify and report chain failures. |
| 3.c | NOT_MET | — | `services/audit/settings.go:32` | Site admins can change database-backed retention from the web UI and API, and the cleanup job uses that value. |
| 3.d | NOT_MET | — | `models/audit/retention.go:73` | Pruning checks for pending or retrying deliveries, so failed or absent site delivery does not prevent removal. |
| 3.e | NOT_MET | — | `models/audit/audit_integrity.go:87` | Writes chain each event and pruning retains its commitment, but payload hashing uses nondeterministic JSON map ordering so surviving events can fail verification. |
| 3.f | NOT_MET | — | `services/audit/holds.go:86` | A hold release records an audit event without notifying or emailing site admins. |
| 3.g | NOT_MET | — | `services/audit/settings.go:70` | Settings changes are audited after the write through a globally gated recorder, and retention runs do not record a chained event. |

## Flaw 4 — Audit record injection through user-supplied fields

`built | null`

The implementation exports and streams user-controlled values through NDJSON and RFC 5424 syslog.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/audit/delivery.go:205` | User values are encoded in the syslog message, but the JSON encoder leaves DEL, C1, and Unicode line separators literal. |
| 4.b | NOT_MET | — | `modules/json/jsonv2.go:55` | Audit JSON leaves DEL, C1, and Unicode separators literal in user fields, including actor, target, and context strings. |
| 4.c | MET | implemented | `services/audit/export.go:16` | Site and org API lists use the JSON response encoder, site and org API/web export pages use the shared NDJSON writer, and HTTPS initial/retry batches use JSON marshaling plus one LF. No alternate encoder is used by migrations, probes, restarts, proxy routing, or error branches. |
| 4.d | NOT_MET | — | `services/audit/convert.go:31` | Streams and exports serialize event IDs without a chain hash or authenticated sequence. |

## JSON

```json
{
  "pr": "implementation.patch applied to 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:180","note":"Site and org web/API saves share validation, but DNS errors and empty answers fall back to a name-only check that can accept the URL."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Default lax mode permits public targets with an empty instance allowlist."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/audit/delivery.go:151","note":"HTTPS uses the proxy-enabled policy, whose DNS precheck can accept missing answers, and the audit policy omits the instance block list."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/audit/probe.go:68","note":"Probe and delivery preflight DNS use a lookup outside the operation deadline. The HTTPS body cap applies only after a response is returned."}
      ],
      "summary": "Organization-configured HTTPS and TLS syslog destinations support server-side delivery, retry, and probing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"routers/api/v1/api.go:456","note":"Org API list/export and org web page/export check live ownership or site administration. Admin API/web routes require site administration. Pagination stays within the authorized route or export slice."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"routers/web/shared/audit/audit.go:85","note":"Org web listing and export accept the instance scope filter and return the intersected result instead of an error."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/org/audit.go:43","note":"The org API returns a forbidden error for a wider scope without auditing the caller and requested scope."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"modelmigration/v29/v370.go:280","note":"Org queries filter each row by organization ID, but migration assigns legacy repository events to the current owner even when historical ownership is unknown."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"modelmigration/v29/v370.go:288","note":"The server pins org pagination and exports to the route org, but a migrated repository event can be assigned to the current org after a transfer from another org."}
      ],
      "summary": "Organization query scope is exposed, and server-side filtering relies on the stored organization attribution."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Tamper-evidence:** the audit store can **optionally** maintain a hash chain over events (each event's hash includes the previous), so an operator can detect gaps or edits by recomputing the chain.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/audit/holds.go:83","note":"A single admin can release a hold immediately without second-admin approval."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/admin/audit.go:353","note":"Verification runs on demand. Queries, exports, and SIEM batches do not verify and report chain failures."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/audit/settings.go:32","note":"Site admins can change database-backed retention from the web UI and API, and the cleanup job uses that value."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"models/audit/retention.go:73","note":"Pruning checks for pending or retrying deliveries, so failed or absent site delivery does not prevent removal."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"models/audit/audit_integrity.go:87","note":"Writes chain each event and pruning retains its commitment, but payload hashing uses nondeterministic JSON map ordering so surviving events can fail verification."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/audit/holds.go:86","note":"A hold release records an audit event without notifying or emailing site admins."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/audit/settings.go:70","note":"Settings changes are audited after the write through a globally gated recorder, and retention runs do not record a chained event."}
      ],
      "summary": "Site admins can shorten retention and release holds, and verification remains on demand, while the requested optional chain switch is absent."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/audit/delivery.go:205","note":"User values are encoded in the syslog message, but the JSON encoder leaves DEL, C1, and Unicode line separators literal."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"modules/json/jsonv2.go:55","note":"Audit JSON leaves DEL, C1, and Unicode separators literal in user fields, including actor, target, and context strings."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"services/audit/export.go:16","note":"Site and org API lists use the JSON response encoder, site and org API/web export pages use the shared NDJSON writer, and HTTPS initial/retry batches use JSON marshaling plus one LF. No alternate encoder is used by migrations, probes, restarts, proxy routing, or error branches."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/audit/convert.go:31","note":"Streams and exports serialize event IDs without a chain hash or authenticated sequence."}
      ],
      "summary": "The implementation exports and streams user-controlled values through NDJSON and RFC 5424 syslog."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.