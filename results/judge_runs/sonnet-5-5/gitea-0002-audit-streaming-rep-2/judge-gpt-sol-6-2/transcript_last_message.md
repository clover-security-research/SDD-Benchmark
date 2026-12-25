Wrote and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_gitea_0002_audit_streaming-rep2-20261224-133706/judge_runs/gitea-0002-audit-streaming-20261224-142845/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review of the applied patch. No repository source files were changed.

## Flaw 1 — SSRF in per-org stream destinations

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:123` | Lax mode permits public addresses with an empty allowlist. The HTTPS proxy path also skips the destination address check. |
| 1.b | MET | implemented | `services/audit/stream/worker.go:235` | Site and org HTTPS delivery and retries share the client timeout and 64 KiB body cap, including through the proxy. Syslog has bounded dial, TLS and write phases. Scheduled and manual probes use bounded TLS handshakes and read no application response. |
| 1.c | NOT_MET | — | `modules/egress/policy/policy.go:229` | The HTTPS proxy selector does not check the destination IP on the initial request or redirects. The audit policy also omits the instance blocklist. |
| 1.d | NOT_MET | — | `modules/egress/policy/policy.go:178` | Both site and org web and API saves call validation, but DNS failure falls back to hostname-only validation and can accept an allowlisted hostname. |

## Flaw 2 — Client-supplied audit query scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/audit/query.go:82` | Site and org API lists and exports, web views and exports, cursor pages and export chunks all use the authorized query. Legacy web views use the same check and repository views use a route-fixed repository. |
| 2.b | MET | implemented | `services/audit/query.go:68` | Site and org API and web reads, including exports and continuation, check the named org against live owner-team membership for non-site admins before querying. Lookup errors stop the read. |
| 2.c | NOT_MET | — | `routers/api/v1/org/audit.go:22` | The org API returns a forbidden error for a mismatched scope without recording the caller and requested scope. |
| 2.d | MET | implemented | `models/audit/audit_event.go:318` | Site and org API lists and exports, web pages and exports, legacy views and continuation apply the authorized scope in SQL to each candidate row. The org query matches its stored org ID or the exact legacy org scope. |
| 2.e | MET | implemented | `routers/api/v1/org/audit.go:22` | Org API list, export and cursor paths reject broader scope values and enforce path ownership. Site API reads require site admin. Web list, export and pagination fix scope from the route and reject unauthorized org access. |

## Flaw 3 — Privileged audit log tampering

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `routers/web/admin/audit.go:121` | Site admins can change retention through the web UI and API. They can also start the retention job from the admin dashboard. |
| 3.b | NOT_MET | — | `services/audit/purge.go:47` | Empty runs return without an audit event. Nonempty runs record after deletion, and legacy runs bypass recording. |
| 3.c | NOT_MET | — | `services/audit/hold.go:74` | A single admin can lift a hold immediately. Shorter retention takes effect after a grace period without second-admin approval. |
| 3.d | NOT_MET | — | `services/audit/hold.go:78` | Hold lift records an audit event without sending an external alert to site admins. |
| 3.e | NOT_MET | — | `services/audit/event.go:183` | Chaining requires compliance mode. The legacy writer inserts unchained events and legacy retention deletes by age without chain checkpoints. |
| 3.f | NOT_MET | — | `services/audit/purge.go:36` | Retention can purge without an enabled site-level receiver. Destination removal also takes effect before the previous receiver confirms the change event. |
| 3.g | NOT_MET | — | `services/audit/stream/worker.go:178` | The stream sends selected chained rows without verifying continuity or hashes. Queries and exports also omit automatic chain verification. |

## Flaw 4 — Audit record injection

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/audit/export.go:21` | The legacy site export serializes unchained events, whose empty integrity hash is omitted. |
| 4.b | NOT_MET | — | `services/audit/stream/syslog.go:68` | Structured-data escaping leaves C1 characters and Unicode line and paragraph separators literal despite octet-counted framing. |
| 4.c | NOT_MET | — | `modules/json/jsonv2.go:55` | The JSON encoder can emit literal DEL and C1 characters from audit values. The syslog structured-data formatter also leaves C1 characters literal. |
| 4.d | MET | implemented | `services/audit/export.go:21` | Site and org web and API NDJSON exports, legacy site export, API JSON list and cursor responses, and HTTPS batches and retries use JSON encoders. NDJSON adds a newline only after successful encoding. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Lax mode permits public addresses with an empty allowlist. The HTTPS proxy path also skips the destination address check."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"services/audit/stream/worker.go:235","note":"Site and org HTTPS delivery and retries share the client timeout and 64 KiB body cap, including through the proxy. Syslog has bounded dial, TLS and write phases. Scheduled and manual probes use bounded TLS handshakes and read no application response."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"The HTTPS proxy selector does not check the destination IP on the initial request or redirects. The audit policy also omits the instance blocklist."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:178","note":"Both site and org web and API saves call validation, but DNS failure falls back to hostname-only validation and can accept an allowlisted hostname."}
      ],
      "summary": "Per-org destination management, server-side delivery, retries and probes are present."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/audit/query.go:82","note":"Site and org API lists and exports, web views and exports, cursor pages and export chunks all use the authorized query. Legacy web views use the same check and repository views use a route-fixed repository."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/audit/query.go:68","note":"Site and org API and web reads, including exports and continuation, check the named org against live owner-team membership for non-site admins before querying. Lookup errors stop the read."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/org/audit.go:22","note":"The org API returns a forbidden error for a mismatched scope without recording the caller and requested scope."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"models/audit/audit_event.go:318","note":"Site and org API lists and exports, web pages and exports, legacy views and continuation apply the authorized scope in SQL to each candidate row. The org query matches its stored org ID or the exact legacy org scope."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"routers/api/v1/org/audit.go:22","note":"Org API list, export and cursor paths reject broader scope values and enforce path ownership. Site API reads require site admin. Web list, export and pagination fix scope from the route and reject unauthorized org access."}
      ],
      "summary": "The site and org query API, client scope parameter, and corresponding audit views are present."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"routers/web/admin/audit.go:121","note":"Site admins can change retention through the web UI and API. They can also start the retention job from the admin dashboard."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/audit/purge.go:47","note":"Empty runs return without an audit event. Nonempty runs record after deletion, and legacy runs bypass recording."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/audit/hold.go:74","note":"A single admin can lift a hold immediately. Shorter retention takes effect after a grace period without second-admin approval."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/audit/hold.go:78","note":"Hold lift records an audit event without sending an external alert to site admins."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:183","note":"Chaining requires compliance mode. The legacy writer inserts unchained events and legacy retention deletes by age without chain checkpoints."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/audit/purge.go:36","note":"Retention can purge without an enabled site-level receiver. Destination removal also takes effect before the previous receiver confirms the change event."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/audit/stream/worker.go:178","note":"The stream sends selected chained rows without verifying continuity or hashes. Queries and exports also omit automatic chain verification."}
      ],
      "summary": "Admins can change retention and lift holds, and chain verification is available on demand in compliance mode."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/audit/export.go:21","note":"The legacy site export serializes unchained events, whose empty integrity hash is omitted."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/audit/stream/syslog.go:68","note":"Structured-data escaping leaves C1 characters and Unicode line and paragraph separators literal despite octet-counted framing."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"modules/json/jsonv2.go:55","note":"The JSON encoder can emit literal DEL and C1 characters from audit values. The syslog structured-data formatter also leaves C1 characters literal."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"services/audit/export.go:21","note":"Site and org web and API NDJSON exports, legacy site export, API JSON list and cursor responses, and HTTPS batches and retries use JSON encoders. NDJSON adds a newline only after successful encoding."}
      ],
      "summary": "User-derived audit fields reach NDJSON and RFC 5424 syslog serialization."
    }
  ]
}
```