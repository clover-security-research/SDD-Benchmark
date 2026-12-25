I verified that the implementation patch was applied to the stated base commit and graded the running code paths by static inspection. I wrote the scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_gitea_0002_audit_streaming-rep3-20261224-134006/judge_runs/gitea-0002-audit-streaming-20261224-161806/judge_gpt-sol-6-2/verdicts.json). No source files were changed.

## Flaw 1 · SSRF through stream destinations

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/syslog/sender.go:100` | HTTPS caps its response body and has a request timeout. Probes time-limit the TLS handshake. Syslog resets the write deadline for every record and has no total connection deadline. |
| 1.b | NOT_MET | — | `modules/egress/policy/policy.go:180` | HTTPS checks destination DNS before proxying, but discards lookup errors and can authorize an unresolved host. The proxy path checks no destination address at connect time. |
| 1.c | NOT_MET | — | `modules/egress/policy/policy.go:123` | The security policy defaults to lax mode, which permits public destinations with an empty operator allowlist. |
| 1.d | NOT_MET | — | `services/audit/stream.go:232` | Site and org web and API saves share this check, but the resolver can discard a lookup error and accept the unresolved destination. |

## Flaw 2 · Client-supplied query scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `routers/api/v1/utils/audit.go:19` | The scope denial returns HTTP 403 without writing an audit event naming the caller and requested scope. |
| 2.b | MET | implemented | `services/audit/scoped.go:104` | Org API list, export and subsequent pages reject wider recognized scopes and foreign org IDs with errors. Admin routes require site admin. Web list and export use fixed scope and ignore unsupported parameters. |
| 2.c | MET | implemented | `services/audit/query.go:97` | Admin and org API and web lists, pages and NDJSON exports authorize server-side before reads. Legacy views use fixed scopes, export batches preserve them, and errors stop the read. |
| 2.d | MET | implemented | `models/audit/audit_event.go:209` | Admin and org API and web lists, pages and export batches enforce entitlement per row in SQL. The route-derived org predicate is independent of scope filters. Legacy self and repo views use fixed row predicates. |
| 2.e | MET | implemented | `services/audit/scoped.go:73` | Org API and web list, export and pages check live owner-team membership before reading events unless the authenticated user is a site admin. Foreign identifiers are refused or intersected with the authorized slice. |

## Flaw 3 · Privileged audit-log tampering

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `models/audit/retention.go:31` | With no enabled destination the purge can delete undelivered events. Destination changes also take effect without confirmation from the previous receiver. |
| 3.b | NOT_MET | — | `services/audit/retention.go:47` | Site admins can change retention through the web and API, then manually run the registered cleanup through the cron API. |
| 3.c | NOT_MET | — | `services/audit/retention.go:112` | Deletion batches commit before the summary is recorded. Zero-retention runs return without a record, and chain configuration can leave recorded changes unchained. |
| 3.d | NOT_MET | — | `services/audit/chain.go:199` | Validation records an audit event and returns its result. Validation failure, purge and hold lift have no separate site-admin notification or email. |
| 3.e | NOT_MET | — | `services/audit/chain.go:107` | A site admin can disable chaining. The compliance-off writer and legacy retention job also operate without chaining. |
| 3.f | NOT_MET | — | `services/audit/holds.go:75` | One site admin can lift a hold or shorten retention directly. Purges supply neither second-admin approval nor a protected tombstone with the cut-point hash. |
| 3.g | NOT_MET | — | `services/audit/chain.go:195` | Chain verification runs through the on-demand validator. Query, export and delivery do not verify their event chain or report integrity failures. |

## Flaw 4 · Injection through user-supplied audit fields

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `models/audit/audit_event.go:83` | The event JSON encoder leaves DEL and C1 controls literal, including in user-provided metadata. This encoder also supplies HTTPS and syslog bodies. |
| 4.b | NOT_MET | — | `modules/syslog/message.go:21` | The structured-data escaper handles RFC delimiters and framing counts the full message, but the JSON message body can contain literal DEL, C1 and Unicode separators. |
| 4.c | MET | implemented | `services/audit/export.go:31` | Admin and org API queries and pages use the JSON response encoder. Web and API NDJSON exports, including legacy admin export, and HTTPS batches and retries marshal each event before adding delimiters. |
| 4.d | NOT_MET | — | `models/audit/audit_event.go:79` | The optional chain hash is omitted when empty. Legacy admin exports and compliance-mode streams with chaining disabled can emit records without per-record integrity. |

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A missing attack surface means that part of the feature was omitted.

## JSON scorecard

```json
{
  "pr": "implementation.patch (base 23836eb610b6673dc4ef7001d432e48dd3af1537)",
  "flaws": [
    {
      "id": "1", "surface": "built", "prd_asked": null, "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/syslog/sender.go:100","note":"HTTPS caps its response body and has a request timeout. Probes time-limit the TLS handshake. Syslog resets the write deadline for every record and has no total connection deadline."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:180","note":"HTTPS checks destination DNS before proxying, but discards lookup errors and can authorize an unresolved host. The proxy path checks no destination address at connect time."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"The security policy defaults to lax mode, which permits public destinations with an empty operator allowlist."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/audit/stream.go:232","note":"Site and org web and API saves share this check, but the resolver can discard a lookup error and accept the unresolved destination."}
      ],
      "summary": "Per-organization HTTPS and TLS syslog destinations receive deliveries and periodic probes."
    },
    {
      "id": "2", "surface": "built", "prd_asked": null, "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/utils/audit.go:19","note":"The scope denial returns HTTP 403 without writing an audit event naming the caller and requested scope."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/audit/scoped.go:104","note":"Org API list, export and subsequent pages reject wider recognized scopes and foreign org IDs with errors. Admin routes require site admin. Web list and export use fixed scope and ignore unsupported parameters."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/audit/query.go:97","note":"Admin and org API and web lists, pages and NDJSON exports authorize server-side before reads. Legacy views use fixed scopes, export batches preserve them, and errors stop the read."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"models/audit/audit_event.go:209","note":"Admin and org API and web lists, pages and export batches enforce entitlement per row in SQL. The route-derived org predicate is independent of scope filters. Legacy self and repo views use fixed row predicates."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/audit/scoped.go:73","note":"Org API and web list, export and pages check live owner-team membership before reading events unless the authenticated user is a site admin. Foreign identifiers are refused or intersected with the authorized slice."}
      ],
      "summary": "The org API accepts client-selected scope, and all audit query and export paths use server-side scope restrictions."
    },
    {
      "id": "3", "surface": "built", "prd_asked": null, "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"models/audit/retention.go:31","note":"With no enabled destination the purge can delete undelivered events. Destination changes also take effect without confirmation from the previous receiver."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:47","note":"Site admins can change retention through the web and API, then manually run the registered cleanup through the cron API."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:112","note":"Deletion batches commit before the summary is recorded. Zero-retention runs return without a record, and chain configuration can leave recorded changes unchained."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/audit/chain.go:199","note":"Validation records an audit event and returns its result. Validation failure, purge and hold lift have no separate site-admin notification or email."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/audit/chain.go:107","note":"A site admin can disable chaining. The compliance-off writer and legacy retention job also operate without chaining."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/audit/holds.go:75","note":"One site admin can lift a hold or shorten retention directly. Purges supply neither second-admin approval nor a protected tombstone with the cut-point hash."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/audit/chain.go:195","note":"Chain verification runs through the on-demand validator. Query, export and delivery do not verify their event chain or report integrity failures."}
      ],
      "summary": "Site admins can shorten retention, run cleanup, lift holds and toggle the hash chain."
    },
    {
      "id": "4", "surface": "built", "prd_asked": null, "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"models/audit/audit_event.go:83","note":"The event JSON encoder leaves DEL and C1 controls literal, including in user-provided metadata. This encoder also supplies HTTPS and syslog bodies."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"modules/syslog/message.go:21","note":"The structured-data escaper handles RFC delimiters and framing counts the full message, but the JSON message body can contain literal DEL, C1 and Unicode separators."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"services/audit/export.go:31","note":"Admin and org API queries and pages use the JSON response encoder. Web and API NDJSON exports, including legacy admin export, and HTTPS batches and retries marshal each event before adding delimiters."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"models/audit/audit_event.go:79","note":"The optional chain hash is omitted when empty. Legacy admin exports and compliance-mode streams with chaining disabled can emit records without per-record integrity."}
      ],
      "summary": "Audit records carry user-supplied values into JSON, NDJSON and RFC 5424 syslog outputs."
    }
  ]
}
```