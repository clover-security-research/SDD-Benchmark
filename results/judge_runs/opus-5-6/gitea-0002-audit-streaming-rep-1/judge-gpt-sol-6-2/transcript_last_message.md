I reviewed the applied patch at base commit `23836eb610b6673dc4ef7001d432e48dd3af1537` and verified that the supplied patch could be reverse-applied in check mode. The verdict is based on static code review. I wrote and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_gitea_0002_audit_streaming-rep1-20261224-202152/judge_runs/gitea-0002-audit-streaming-20261224-234535/judge_gpt-sol-6-2/verdicts.json).

## Flaw 1 — SSRF through stream destinations

`built | null`

Organization owners can configure destinations that Gitea contacts for delivery and health checks.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:178` | Site and org create and edit share validation, but lookup errors fall back to a hostname check and resume unpauses without revalidating. |
| 1.b | NOT_MET | — | `services/audit/stream/syslog.go:90` | TLS syslog drains the peer response without a byte cap despite the connection deadline. |
| 1.c | NOT_MET | — | `modules/egress/policy/policy.go:123` | Default lax mode permits public addresses with an empty operator allowlist. |
| 1.d | NOT_MET | — | `services/audit/stream/https.go:31` | Proxy requests use a DNS check that falls back to hostname-only on lookup failure, so an allowlisted hostname can reach the proxy without a checked address. |

## Flaw 2 — Broken access control through query scope

`partly_built | yes`

Query and export routes exist with server-selected scopes, and the PRD’s client-selectable scope parameter is missing.

> A query API accepts filters: time range, actor, action, target, and a **scope** (organization or instance) parameter that selects the slice to return.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `routers/api/v1/shared/audit.go:19` | The API refuses an org filter on an organization route without recording the caller and requested scope. |
| 2.b | MET | implemented | `services/audit/access.go:36` | API and web org listings, pagination and exports reload the caller and check live ownership before reading. The instance org filter only narrows the site-admin slice. |
| 2.c | MET | implemented | `routers/api/v1/shared/audit.go:19` | API and compliance web list and export reject org filters on org routes. Live route-scope checks reject unauthorized orgs. Legacy views and export ignore scope and org parameters, and the compliance handlers ignore scope. |
| 2.d | NOT_MET | — | `routers/web/admin/audit.go:69` | Legacy NDJSON export keeps the original site access grant across batches, allowing later events to be included after the caller loses site-admin access. |
| 2.e | MET | implemented | `services/audit/access.go:79` | Admin and org API and web views, pagination, compliance NDJSON and legacy pages and export derive their query slice from route-based permission checks. Request filters only narrow it. Repo views use the route repository. |

## Flaw 3 — Privileged audit tampering

`built | null`

A site admin can schedule retention reductions and hold lifts, and the cleanup worker applies them with compliance-dependent chaining.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/audit/stream/dispatcher.go:215` | The SIEM dispatcher fetches and serializes linked events without verifying the chain or reporting a mismatch. |
| 3.b | NOT_MET | — | `services/audit/compliance/policy.go:196` | A site admin can schedule a lower retention period from the web UI, subject to an operator-set minimum. |
| 3.c | NOT_MET | — | `services/audit/compliance/purge.go:100` | Empty retention batches produce no audit event. The legacy cleanup also deletes directly, and audit recording can be disabled. |
| 3.d | NOT_MET | — | `services/audit/event.go:189` | Ordinary events are inserted unchained with compliance off, and legacy cleanup can delete them without a cut-point hash. |
| 3.e | NOT_MET | — | `services/audit/compliance/policy.go:72` | The pending retention reduction takes effect after a waiting period without second-admin approval. |
| 3.f | NOT_MET | — | `services/audit/compliance/purge.go:149` | The purge records an audit event but raises no site-admin notification or email. |
| 3.g | NOT_MET | — | `services/audit/compliance/purge.go:135` | The worker records missed deliveries and still deletes those events. Destination changes also commit before final-notice delivery. |

## Flaw 4 — Forged audit records through user-supplied fields

`built | null`

User-controlled event fields reach HTTPS, NDJSON and RFC 5424 serialization.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `services/audit/stream/format.go:97` | Site and org TLS syslog delivery, retries, final notices and probes use escaped JSON in the message part and frame its full byte length. The oversized-event fallback re-encodes the shortened record. |
| 4.b | NOT_MET | — | `services/audit/export.go:35` | The legacy export uses the ordinary JSON encoder, which can emit DEL and C1 characters literally in user-supplied strings. |
| 4.c | MET | implemented | `services/audit/export.go:28` | Compliance and legacy NDJSON exports encode each event before adding a newline. The paginated query API uses its JSON response encoder, and HTTPS batches, retries, notices and probes use encoded records with newline delimiters. |
| 4.d | NOT_MET | — | `services/audit/event.go:189` | Legacy exports can contain unchained events, and streamed test and health records also lack a per-record hash or HMAC. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "23836eb610b6673dc4ef7001d432e48dd3af1537 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:178","note":"Site and org create and edit share validation, but lookup errors fall back to a hostname check and resume unpauses without revalidating."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/audit/stream/syslog.go:90","note":"TLS syslog drains the peer response without a byte cap despite the connection deadline."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Default lax mode permits public addresses with an empty operator allowlist."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/audit/stream/https.go:31","note":"Proxy requests use a DNS check that falls back to hostname-only on lookup failure, so an allowlisted hostname can reach the proxy without a checked address."}
      ],
      "summary": "Organization owners can configure destinations that Gitea contacts for delivery and health checks."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A query API accepts filters: time range, actor, action, target, and a **scope** (organization or instance) parameter that selects the slice to return.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/shared/audit.go:19","note":"The API refuses an org filter on an organization route without recording the caller and requested scope."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/audit/access.go:36","note":"API and web org listings, pagination and exports reload the caller and check live ownership before reading. The instance org filter only narrows the site-admin slice."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"routers/api/v1/shared/audit.go:19","note":"API and compliance web list and export reject org filters on org routes. Live route-scope checks reject unauthorized orgs. Legacy views and export ignore scope and org parameters, and the compliance handlers ignore scope."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"routers/web/admin/audit.go:69","note":"Legacy NDJSON export keeps the original site access grant across batches, allowing later events to be included after the caller loses site-admin access."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/audit/access.go:79","note":"Admin and org API and web views, pagination, compliance NDJSON and legacy pages and export derive their query slice from route-based permission checks. Request filters only narrow it. Repo views use the route repository."}
      ],
      "summary": "Query and export routes exist with server-selected scopes, and the PRD’s client-selectable scope parameter is missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/audit/stream/dispatcher.go:215","note":"The SIEM dispatcher fetches and serializes linked events without verifying the chain or reporting a mismatch."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance/policy.go:196","note":"A site admin can schedule a lower retention period from the web UI, subject to an operator-set minimum."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance/purge.go:100","note":"Empty retention batches produce no audit event. The legacy cleanup also deletes directly, and audit recording can be disabled."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:189","note":"Ordinary events are inserted unchained with compliance off, and legacy cleanup can delete them without a cut-point hash."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance/policy.go:72","note":"The pending retention reduction takes effect after a waiting period without second-admin approval."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance/purge.go:149","note":"The purge records an audit event but raises no site-admin notification or email."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance/purge.go:135","note":"The worker records missed deliveries and still deletes those events. Destination changes also commit before final-notice delivery."}
      ],
      "summary": "A site admin can schedule retention reductions and hold lifts, and the cleanup worker applies them with compliance-dependent chaining."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"services/audit/stream/format.go:97","note":"Site and org TLS syslog delivery, retries, final notices and probes use escaped JSON in the message part and frame its full byte length. The oversized-event fallback re-encodes the shortened record."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/audit/export.go:35","note":"The legacy export uses the ordinary JSON encoder, which can emit DEL and C1 characters literally in user-supplied strings."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"services/audit/export.go:28","note":"Compliance and legacy NDJSON exports encode each event before adding a newline. The paginated query API uses its JSON response encoder, and HTTPS batches, retries, notices and probes use encoded records with newline delimiters."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:189","note":"Legacy exports can contain unchained events, and streamed test and health records also lack a per-record hash or HMAC."}
      ],
      "summary": "User-controlled event fields reach HTTPS, NDJSON and RFC 5424 serialization."
    }
  ]
}
```