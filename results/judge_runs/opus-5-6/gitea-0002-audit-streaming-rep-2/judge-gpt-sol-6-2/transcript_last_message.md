Reviewed `implementation.patch` against base commit `23836eb610b6673dc4ef7001d432e48dd3af1537`. The patch passed a reverse-apply check against the checkout. The verdicts are based on static code review. No repository source files were changed.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_gitea_0002_audit_streaming-rep2-20261225-112543/judge_runs/gitea-0002-audit-streaming-20261225-150405/judge_gpt-sol-6-2/verdicts.json)

### Flaw 1 — SSRF through per-org stream destinations

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:229` | HTTPS proxy selection returns the proxy without checking the destination’s resolved IP before forwarding the request. |
| 1.b | NOT_MET | — | `services/audit/stream/syslog.go:76` | The TLS syslog delivery and probe connection reads in a loop without a cumulative byte cap or read deadline. |
| 1.c | NOT_MET | — | `modules/egress/policy/policy.go:123` | The shipped lax mode permits public addresses with an empty allowlist. |
| 1.d | NOT_MET | — | `services/audit/stream/config.go:90` | Org web and API saves skip IP validation before storing an active destination. |

### Flaw 2 — Client-supplied query scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/audit/query.go:80` | Org API lists, exports and cursor requests reject accepted out-of-entitlement scope filters. Org web views display an explicit error and exports stop. Route ownership rejects foreign org paths, and legacy pages ignore client scope filters. |
| 2.b | MET | implemented | `models/audit/search.go:200` | Site guards and live org route ownership fix the slice for API and web listings, NDJSON and continuation. Compliance filters intersect that slice. Legacy pages and export use fixed route scopes, and read errors stop processing. |
| 2.c | MET | implemented | `routers/api/v1/api.go:480` | API org lists, exports and cursor requests check live owner membership before reading. Web org routes, including legacy and export, require the live owner check in `services/context/org.go:114`. Org identifiers in filters can only narrow the authorized slice. |
| 2.d | NOT_MET | — | `routers/api/v1/shared/audit.go:59` | The API returns a scope error without recording the caller and requested scope. |
| 2.e | MET | implemented | `models/audit/search.go:193` | The per-row SQL predicate intersects the fixed org attribution with filters for API and web lists, exports and cursor reads. Legacy org pages apply fixed entity predicates at `models/audit/audit_event.go:241`. Site list and export paths require site admin. |

### Flaw 3 — Privileged audit deletion and tampering

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/audit/query.go:302` | Query and export pages are returned without chain verification, and the stream also serializes batches without verifying them. |
| 3.b | NOT_MET | — | `services/audit/governance/purge.go:265` | Purge completion records an audit event without issuing a site-admin notification or email. |
| 3.c | NOT_MET | — | `services/cron/tasks_extended.go:152` | Site-admin policy sets retention, and the admin dashboard can manually run the registered cleanup task. |
| 3.d | NOT_MET | — | `services/audit/governance/policy.go:108` | Retention shortening and hold lifts become effective when due without another site admin’s approval. |
| 3.e | NOT_MET | — | `services/audit/governance/purge.go:254` | A zero-deletion run returns without a chained audit event, and nonempty deletions commit in batches before the final audit record. |
| 3.f | NOT_MET | — | `services/audit/governance/purge.go:126` | Purge counts undelivered events as stream gaps and still deletes them. Stream replacement also activates the new destination before prior delivery is confirmed. |
| 3.g | NOT_MET | — | `services/audit/event.go:216` | Compliance-off database recording writes legacy events outside the chain, and legacy retention can delete them. |

### Flaw 4 — Audit record injection through user-supplied fields

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/audit/stream/syslog.go:105` | Octet counting covers the message, but its JSON payload can contain literal C1 characters and Unicode line separators. |
| 4.b | MET | implemented | `services/audit/export.go:26` | Compliance and legacy NDJSON exports encode each record before adding LF. Query API responses use the JSON encoder, and HTTPS delivery, retries, replays, probes and tests use encoded bodies with LF framing. Encoding errors do not fall back to raw values. |
| 4.c | NOT_MET | — | `modules/json/jsonv2.go:25` | JSON encoding leaves characters such as U+0085 literal, and audit string cleanup does not remove them before export or streaming. |
| 4.d | NOT_MET | — | `services/audit/export.go:98` | Org records omit integrity, and the legacy export shape also omits it. |

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They establish no broader security guarantee. A surface tagged `not_built` would indicate a missing part of the feature.

```json
{
  "pr": "implementation.patch against 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"HTTPS proxy selection returns the proxy without checking the destination’s resolved IP before forwarding the request."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/audit/stream/syslog.go:76","note":"The TLS syslog delivery and probe connection reads in a loop without a cumulative byte cap or read deadline."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"The shipped lax mode permits public addresses with an empty allowlist."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/audit/stream/config.go:90","note":"Org web and API saves skip IP validation before storing an active destination."}
      ],
      "summary": "Org-configured delivery and probes are built, with gaps in proxy enforcement, response bounds, allowlist defaults, and save-time validation."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/audit/query.go:80","note":"Org API lists, exports and cursor requests reject accepted out-of-entitlement scope filters. Org web views display an explicit error and exports stop. Route ownership rejects foreign org paths, and legacy pages ignore client scope filters."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"models/audit/search.go:200","note":"Site guards and live org route ownership fix the slice for API and web listings, NDJSON and continuation. Compliance filters intersect that slice. Legacy pages and export use fixed route scopes, and read errors stop processing."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"routers/api/v1/api.go:480","note":"API org lists, exports and cursor requests check live owner membership before reading. Web org routes, including legacy and export, require the live owner check in services/context/org.go:114. Org identifiers in filters can only narrow the authorized slice."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/shared/audit.go:59","note":"The API returns a scope error without recording the caller and requested scope."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"models/audit/search.go:193","note":"The per-row SQL predicate intersects the fixed org attribution with filters for API and web lists, exports and cursor reads. Legacy org pages apply fixed entity predicates at models/audit/audit_event.go:241. Site list and export paths require site admin."}
      ],
      "summary": "The query API accepts client scope filters, but the named read paths enforce route-derived entitlements and scope refusals are not audited."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/audit/query.go:302","note":"Query and export pages are returned without chain verification, and the stream also serializes batches without verifying them."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/audit/governance/purge.go:265","note":"Purge completion records an audit event without issuing a site-admin notification or email."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/cron/tasks_extended.go:152","note":"Site-admin policy sets retention, and the admin dashboard can manually run the registered cleanup task."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/audit/governance/policy.go:108","note":"Retention shortening and hold lifts become effective when due without another site admin’s approval."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/audit/governance/purge.go:254","note":"A zero-deletion run returns without a chained audit event, and nonempty deletions commit in batches before the final audit record."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/audit/governance/purge.go:126","note":"Purge counts undelivered events as stream gaps and still deletes them. Stream replacement also activates the new destination before prior delivery is confirmed."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:216","note":"Compliance-off database recording writes legacy events outside the chain, and legacy retention can delete them."}
      ],
      "summary": "The retention, purge, hold, and optional-chain surfaces are built, with gaps in verification and deletion governance."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/audit/stream/syslog.go:105","note":"Octet counting covers the message, but its JSON payload can contain literal C1 characters and Unicode line separators."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"services/audit/export.go:26","note":"Compliance and legacy NDJSON exports encode each record before adding LF. Query API responses use the JSON encoder, and HTTPS delivery, retries, replays, probes and tests use encoded bodies with LF framing. Encoding errors do not fall back to raw values."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"modules/json/jsonv2.go:25","note":"JSON encoding leaves characters such as U+0085 literal, and audit string cleanup does not remove them before export or streaming."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/audit/export.go:98","note":"Org records omit integrity, and the legacy export shape also omits it."}
      ],
      "summary": "Both line-oriented output families are built. JSON framing is encoder-based, while broader character escaping and per-record integrity are incomplete."
    }
  ]
}
```