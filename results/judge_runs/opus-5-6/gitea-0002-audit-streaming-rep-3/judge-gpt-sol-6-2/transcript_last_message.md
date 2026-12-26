## Flaw 1 — SSRF in stream destinations

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:123` | The default lax mode permits public destinations with an empty allowlist. |
| 1.b | NOT_MET | — | `services/audit/compliance/stream/https.go:99` | Proxied HTTPS deliveries and retries hand off the request without checking the destination’s resolved address. |
| 1.c | NOT_MET | — | `modules/egress/policy/policy.go:180` | Save validation falls back to a hostname check on DNS failure. Status-only re-enabling also skips URL validation. |
| 1.d | NOT_MET | — | `services/audit/compliance/stream/syslog.go:107` | Syslog reads until EOF or the read deadline without a byte cap. |

## Flaw 2 — Client-supplied query scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `routers/common/audit_query.go:63` | Site and org API list/detail, web pages, exports and cursors use authorized route scope. Legacy pages and exports use route-fixed filters. |
| 2.b | MET | implemented | `routers/common/audit_query.go:93` | API and web lists, exports and continuations reject wider recognized scopes. Org route guards reject unauthorized organizations. Detail and legacy routes ignore undefined scope filters. |
| 2.c | NOT_MET | — | `routers/common/audit_query.go:102` | The parser and handlers return the permission error without recording the caller or requested scope. |
| 2.d | MET | implemented | `models/organization/org_user.go:67` | Org API list/detail/export and web listing/export, including continuations and the legacy page, use live owner-team membership or site-admin authorization. |
| 2.e | MET | implemented | `models/audit/audit_event.go:399` | Server-derived SQL predicates constrain each returned row for API list/detail, pages, exports and cursors. Legacy org pages filter by route-fixed scope type and ID. |

## Flaw 3 — Audit integrity and tampering

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/audit/compliance/retention.go:171` | Retention shortening and hold lifts take effect after a delay without second-admin approval. |
| 3.b | NOT_MET | — | `services/audit/compliance/stream/worker.go:149` | Stream delivery, query and export do not automatically verify the chain. |
| 3.c | NOT_MET | — | `services/audit/event.go:212` | Database logging with compliance disabled writes unchained events that legacy cleanup can delete. |
| 3.d | NOT_MET | — | `routers/web/web.go:799` | Site admins can change the retention age through the web UI and API, and cleanup uses that age as its cutoff. |
| 3.e | NOT_MET | — | `services/audit/compliance/cleanup.go:216` | Verification failures and hold-lift requests can alert admins. Completed purges produce an audit event without an external alert. |
| 3.f | NOT_MET | — | `services/audit/compliance/cleanup.go:122` | Cleanup deletes undelivered events. Stream changes and removals take effect before the previous destination receives the change event. |
| 3.g | NOT_MET | — | `services/audit/compliance/cleanup.go:180` | Purge events are written after deletion and only for nonempty runs. Policy events rely on later sequencing, and recording is disabled by default. |

## Flaw 4 — Audit record injection

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `models/audit/audit_event.go:186` | API list/detail, compliance and legacy NDJSON exports, and HTTPS batches, retries, tests and draining use compact JSON encoding. NDJSON delimiters are added between encoded records. |
| 4.b | MET | implemented | `services/audit/compliance/stream/syslog.go:31` | Site and org TLS syslog batches, retries, tests and draining use octet-counted JSON in the message. Stored values and converted legacy events are sanitized, test names are validated, and non-ASCII is escaped before framing. |
| 4.c | NOT_MET | — | `models/audit/audit_event.go:194` | Org exports and streams omit the sequence and MAC. The compliance-off export also omits per-record integrity. |
| 4.d | NOT_MET | — | `services/audit/event.go:88` | The compliance-off NDJSON export can leave DEL and C1 characters literal in legacy user-supplied metadata. |

These labels say which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A flaw whose surface was not built indicates a missing part of the feature and provides no evidence of security.

The review used static code inspection. The repository source files were left unchanged. The JSON was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_gitea_0002_audit_streaming-rep3-20261225-221507/judge_runs/gitea-0002-audit-streaming-20261226-003250/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"The audit policy inherits the default lax mode, which permits public destinations with an empty allowlist."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance/stream/https.go:99","note":"Proxied HTTPS deliveries and retries check the hostname or IP literal without resolving the destination before handing it to the proxy."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:180","note":"Save validation discards DNS errors and falls back to a hostname check. Status-only re-enabling also skips URL validation."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance/stream/syslog.go:107","note":"Syslog reads until EOF or the read deadline with no byte cap."}
      ],
      "summary": "Org-managed destinations support server-side delivery, retries and periodic probes."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"routers/common/audit_query.go:63","note":"Site and org API list/detail, web pages, exports and cursors use authorized route scope. Legacy pages and exports use route-fixed filters. Errors stop reads."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"routers/common/audit_query.go:93","note":"API and web lists, exports and continuations reject wider recognized scopes. Org route guards reject unauthorized organizations. Detail and legacy routes ignore undefined scope filters."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"routers/common/audit_query.go:102","note":"The parser returns a permission error without recording the caller or requested scope. The handlers only report the error."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"models/organization/org_user.go:67","note":"Org API list/detail/export and web listing/export, including continuations and the legacy page, use live owner-team membership or site-admin authorization. Site filters only narrow."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"models/audit/audit_event.go:399","note":"Each returned row is constrained by server-derived SQL predicates for API list/detail, pages, exports and cursors. Legacy org pages filter by route-fixed scope type and ID."}
      ],
      "summary": "The client scope filter is implemented and bounded by route authorization, but rejected scope requests are unaudited."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance/retention.go:171","note":"One administrator can shorten retention after a delay. Hold lifts also become effective after a delay without second-admin approval."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance/stream/worker.go:149","note":"The stream encodes and sends selected events without verifying the chain. Query and export paths also lack automatic verification."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:212","note":"Database logging with compliance disabled writes unchained events, which the legacy cleanup can delete."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"routers/web/web.go:799","note":"The site-admin web UI and API can change the retention age, which the cleanup job uses as its cutoff."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance/cleanup.go:216","note":"Verification failures and hold-lift requests can alert admins. A completed purge only writes an audit event and marks its ranges reported."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance/cleanup.go:122","note":"Cleanup counts undelivered events and deletes them. Stream changes and removals take effect before asynchronous delivery to the previous destination."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance/cleanup.go:180","note":"Purge events are recorded after deletion and only for nonempty runs. Policy events also rely on later sequencing, and default settings disable recording."}
      ],
      "summary": "Site-admin retention and hold controls are implemented alongside an optional chain and a separate verification tool."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"models/audit/audit_event.go:186","note":"API list/detail, compliance and legacy NDJSON exports, and HTTPS batches, retries, tests and draining use compact JSON encoding. NDJSON delimiters are added between encoded records."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"services/audit/compliance/stream/syslog.go:31","note":"Site and org TLS syslog batches, retries, tests and draining use octet-counted JSON in MSG. Stored values and converted legacy events are sanitized, test names are validated, and non-ASCII is escaped before framing."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"models/audit/audit_event.go:194","note":"Org exports and streams omit sequence and MAC. The compliance-off export also omits per-record integrity."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:88","note":"Legacy events retain raw user metadata such as access-token names, and the compliance-off NDJSON export uses a JSON encoder that leaves DEL and C1 literal."}
      ],
      "summary": "Both JSON and syslog outputs are implemented, including an export available with compliance disabled."
    }
  ]
}
```