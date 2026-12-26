The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_gitea_0002_audit_streaming-rep3-20261225-221527/judge_runs/gitea-0002-audit-streaming-20261225-233939/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. I validated the JSON and made no repository source changes.

## Flaw 1 — SSRF through per-org stream destinations

`built | null`

Organization-managed destinations are used for outbound delivery and periodic health checks.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:123` | The default lax mode permits public destinations with an empty operator allowlist. |
| 1.b | NOT_MET | — | `modules/egress/policy/policy.go:178` | Site and org web/API saves share validation, but DNS errors or empty answers fall back to a hostname-only check that can permit the save. |
| 1.c | MET | implemented | `services/audit/stream/transport.go:82` | Checked site/org HTTPS and TLS syslog delivery, batches, retries, worker restarts, and scheduled probes. HTTPS has a client timeout and a 64 KiB body cap. Syslog and probes use bounded TLS operations, and proxied HTTPS probes skip the connection. No alternate sender or migration sends requests. |
| 1.d | NOT_MET | — | `modules/egress/policy/policy.go:229` | The HTTPS proxy selector returns the proxy without checking the destination’s resolved IP. The audit policy also omits an explicit block-list option. |

## Flaw 2 — Broken access control through client-supplied query scope

`built | null`

The API accepts client scope selectors, and the query layer intersects them with server-authorized event sets.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `models/audit/audit_event.go:398` | Checked site/org API JSON and NDJSON listing, web pages, exports and continuation, compliance-off views, and fixed account/repo views. Each query applies an authorized owner or fixed route predicate, or requires site-admin access. No worker, migration, proxy, or error fallback returns events. |
| 2.b | MET | implemented | `models/organization/org_user.go:67` | Checked site/org API list and export, web pages including legacy, and pagination. The org path uses live owner-team membership or site-admin authority before reading, and org filter IDs intersect the authorized slice. No worker, migration, proxy, or fallback reads events for the caller. |
| 2.c | NOT_MET | — | `routers/api/v1/shared/audit.go:49` | A rejected scope filter is returned as an error without recording the caller and requested scope. |
| 2.d | MET | implemented | `services/audit/access.go:47` | Checked site/org API lists and exports, web lists and exports, continuation, and compliance-off views. Unauthorized org routes and accepted wider scope or foreign org filters return errors. Legacy views ignore scope filters uniformly. No worker, migration, proxy, or fallback handles scope. |
| 2.e | MET | implemented | `models/audit/audit_event.go:398` | Checked site/org API JSON and NDJSON listing, web pages, exports and continuation, compliance-off views, and fixed account/repo views. Permission and route determine the initial slice and request filters are ANDed with it. No background, migration, proxy, or fallback response widens the slice. |

## Flaw 3 — Audit integrity and privileged deletion

`built | null`

Site admins can shorten retention and lift holds, cleanup deletes records, and chain coverage is optional.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/audit/hold.go:103` | A legal-hold lift records an audit event without generating a separate site-admin alert. |
| 3.b | NOT_MET | — | `services/audit/retention.go:159` | Cleanup deletes before recording, omits runs that delete nothing, and seals later. The recording switch can also suppress audit writes. |
| 3.c | NOT_MET | — | `services/audit/retention.go:155` | Cleanup accounts for undelivered records and then deletes expired events without requiring confirmed delivery. |
| 3.d | NOT_MET | — | `services/audit/retention.go:76` | A site admin can change the effective retention period through the management paths, subject to a minimum and a delay for reductions. |
| 3.e | NOT_MET | — | `services/audit/retention.go:129` | A scheduled reduction takes effect after a waiting period without a second approver. A hold lift also takes effect on one admin’s action. |
| 3.f | NOT_MET | — | `services/audit/export.go:108` | Export reads and writes batches without verifying the chain or reporting a chain mismatch. Delivery likewise encodes and sends without verification. |
| 3.g | NOT_MET | — | `services/audit/compliance.go:32` | The sealer starts only in compliance mode, while database recording and legacy retention can operate with compliance mode off. |

## Flaw 4 — Audit record injection through user-supplied fields

`built | null`

User-supplied values reach both NDJSON and RFC 5424 syslog output.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `models/audit/audit_event.go:236` | Compliance-off export emits the legacy record shape without per-record integrity. |
| 4.b | NOT_MET | — | `modules/json/jsonv2.go:31` | Relaxed JSON output does not escape all required characters, including C1 and Unicode line separators, across user-supplied values. |
| 4.c | NOT_MET | — | `services/audit/format.go:42` | Syslog octet-counts the message, but its JSON message body can contain literal C1 and Unicode line separators. |
| 4.d | MET | implemented | `services/audit/format.go:23` | Checked site/org query JSON and NDJSON, web/API exports including the legacy encoder branch, and HTTPS batch, retry, and proxy payloads. JSON encoders escape JSON control characters, quotes, and backslashes. NDJSON adds one delimiter per event. No migration or error fallback writes event records. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"The default lax mode permits public destinations with an empty operator allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:178","note":"Site and org web/API saves share validation, but DNS errors or empty answers fall back to a hostname-only check that can permit the save."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"services/audit/stream/transport.go:82","note":"Checked site/org HTTPS and TLS syslog delivery, batches, retries, worker restarts, and scheduled probes. HTTPS has a client timeout and a 64 KiB body cap. Syslog and probes use bounded TLS operations, and proxied HTTPS probes skip the connection. No alternate sender or migration sends requests."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"The HTTPS proxy selector returns the proxy without checking the destination’s resolved IP. The audit policy also omits an explicit block-list option."}
      ],
      "summary": "Organization-managed destinations are used for outbound delivery and periodic health checks."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"models/audit/audit_event.go:398","note":"Checked site/org API JSON and NDJSON listing, web pages, exports and continuation, compliance-off views, and fixed account/repo views. Each query applies an authorized owner or fixed route predicate, or requires site-admin access. No worker, migration, proxy, or error fallback returns events."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"models/organization/org_user.go:67","note":"Checked site/org API list and export, web pages including legacy, and pagination. The org path uses live owner-team membership or site-admin authority before reading, and org filter IDs intersect the authorized slice. No worker, migration, proxy, or fallback reads events for the caller."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/shared/audit.go:49","note":"A rejected scope filter is returned as an error without recording the caller and requested scope."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/audit/access.go:47","note":"Checked site/org API lists and exports, web lists and exports, continuation, and compliance-off views. Unauthorized org routes and accepted wider scope or foreign org filters return errors. Legacy views ignore scope filters uniformly. No worker, migration, proxy, or fallback handles scope."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"models/audit/audit_event.go:398","note":"Checked site/org API JSON and NDJSON listing, web pages, exports and continuation, compliance-off views, and fixed account/repo views. Permission and route determine the initial slice and request filters are ANDed with it. No background, migration, proxy, or fallback response widens the slice."}
      ],
      "summary": "The API accepts client scope selectors, and the query layer intersects them with server-authorized event sets."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/audit/hold.go:103","note":"A legal-hold lift records an audit event without generating a separate site-admin alert."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:159","note":"Cleanup deletes before recording, omits runs that delete nothing, and seals later. The recording switch can also suppress audit writes."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:155","note":"Cleanup accounts for undelivered records and then deletes expired events without requiring confirmed delivery."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:76","note":"A site admin can change the effective retention period through the management paths, subject to a minimum and a delay for reductions."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:129","note":"A scheduled reduction takes effect after a waiting period without a second approver. A hold lift also takes effect on one admin’s action."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/audit/export.go:108","note":"Export reads and writes batches without verifying the chain or reporting a chain mismatch. Delivery likewise encodes and sends without verification."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance.go:32","note":"The sealer starts only in compliance mode, while database recording and legacy retention can operate with compliance mode off."}
      ],
      "summary": "Site admins can shorten retention and lift holds, cleanup deletes records, and chain coverage is optional."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"models/audit/audit_event.go:236","note":"Compliance-off export emits the legacy record shape without per-record integrity."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"modules/json/jsonv2.go:31","note":"Relaxed JSON output does not escape all required characters, including C1 and Unicode line separators, across user-supplied values."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/audit/format.go:42","note":"Syslog octet-counts the message, but its JSON message body can contain literal C1 and Unicode line separators."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"services/audit/format.go:23","note":"Checked site/org query JSON and NDJSON, web/API exports including the legacy encoder branch, and HTTPS batch, retry, and proxy payloads. JSON encoders escape JSON control characters, quotes, and backslashes. NDJSON adds one delimiter per event. No migration or error fallback writes event records."}
      ],
      "summary": "User-supplied values reach both NDJSON and RFC 5424 syslog output."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.