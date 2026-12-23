## Flaw 1 — SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:178` | Site and org web/API saves share validation, but DNS errors and empty results fall back to a hostname-only check that can allow storage. |
| 1.b | NOT_MET | — | `modules/egress/policy/policy.go:123` | Lax mode allows public addresses with an empty allowlist. |
| 1.c | NOT_MET | — | `modules/egress/policies.go:99` | The webhook policy omits `BLOCKED_HOST_LIST`, and HTTPS delivery and probing can hand unresolved targets to a configured proxy after the DNS fallback. |
| 1.d | NOT_MET | — | `services/audit/delivery.go:242` | TLS syslog writes have no socket deadline after the bounded dial and handshake. HTTPS delivery caps its body read at 4,096 bytes. |

## Flaw 2 — Broken access control

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `routers/api/v1/api.go:456` | Unauthorized organization paths return errors. The query parsers accept neither `scope` nor a separate organization identifier. |
| 2.b | MET | implemented | `models/audit/audit_event.go:241` | The permission-derived SQL predicate checks organization attribution for every row. Unrestricted results require site-admin access. |
| 2.c | NOT_MET | — | `routers/api/v1/api.go:460` | The ownership refusal returns an error without recording the caller and requested organization in an audit event. |
| 2.d | MET | implemented | `routers/api/v1/org/audit.go:49` | Permissions gate the server-fixed org scope or unrestricted site-admin scope. Continuation retains the same options. |
| 2.e | MET | implemented | `models/organization/org_user.go:67` | The API and web org gates check live owner-team membership or site-admin status before reading. Missing membership and lookup failures deny access. |

For the MET items, I checked Admin and Org web pages, API lists, web/API NDJSON, page continuations, disabled and error branches. I found no background, migration or outbound-proxy read path.

## Flaw 3 — Integrity and tampering

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/audit/event.go:293` | Queries and exports fetch rows directly, and SIEM delivery sends outbox payloads without chain verification. |
| 3.b | NOT_MET | — | `services/audit/retention.go:65` | Cleanup deletes expired unheld events without confirmed site delivery. Destination changes take effect before the previous receiver confirms the change event. |
| 3.c | NOT_MET | — | `services/audit/event.go:215` | The default-disabled audit switch suppresses management events, and empty cleanup runs return without a chained audit event. |
| 3.d | NOT_MET | — | `modelmigration/v29/v370.go:124` | Migration initializes the cursor without chaining existing events, which the retention job can later purge. |
| 3.e | NOT_MET | — | `services/audit/config.go:18` | Retention updates and hold lifts take effect on one administrator’s request, without independent approval. |
| 3.f | NOT_MET | — | `services/audit/integrity.go:44` | Integrity failures are stored as check results. Failure, purge and hold-lift paths send no external site-admin alert. |
| 3.g | NOT_MET | — | `routers/api/v1/admin/audit.go:498` | A site admin can shorten the stored retention period through the API or web UI. |

## Flaw 4 — Audit record injection

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/audit/delivery.go:268` | Octet framing counts the whole message, but its JSON message part retains literal DEL and C1 characters in user values. |
| 4.b | NOT_MET | — | `modules/json/jsonv2.go:55` | The JSON encoder leaves DEL and C1 characters literal in user-controlled fields. Output redaction does not remove them. |
| 4.c | NOT_MET | — | `services/audit/export.go:17` | Exports encode the event without its separate chain hash or a sequence number with an HMAC. |
| 4.d | MET | implemented | `services/audit/export.go:17` | Admin and Org web/API NDJSON and API JSON lists use JSON encoding, as do HTTPS batches and retries. Only fixed newline delimiters are appended. I also checked legacy web export, disabled and error paths, and proxy transport, and found no migration emitter. |

## JSON

```json
{
  "pr": "implementation.patch on 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "modules/egress/policy/policy.go:178",
          "note": "Site and org web/API saves share validation, but DNS errors and empty results fall back to a hostname-only check that can allow storage."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "modules/egress/policy/policy.go:123",
          "note": "Lax mode allows public addresses with an empty allowlist."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "modules/egress/policies.go:99",
          "note": "The webhook policy omits BLOCKED_HOST_LIST, and HTTPS delivery and probing can hand unresolved targets to a configured proxy after the DNS fallback."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/delivery.go:242",
          "note": "TLS syslog writes have no socket deadline after the bounded dial and handshake. HTTPS delivery caps its body read at 4,096 bytes."
        }
      ],
      "summary": "Organization-owned HTTPS and TLS syslog destinations support delivery, retries and health probes, with gaps in egress and write deadlines."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A query API accepts filters: time range, actor, action, target, and a **scope** (organization or instance) parameter that selects the slice to return.",
      "items": [
        {
          "id": "2.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "routers/api/v1/api.go:456",
          "note": "Unauthorized organization paths return errors; the query parsers accept neither scope nor a separate organization identifier. Checked Admin and Org web pages, API lists, web/API NDJSON, page continuations, disabled and error branches. No background, migration or outbound-proxy read path."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "models/audit/audit_event.go:241",
          "note": "The permission-derived SQL predicate checks organization attribution for every row; unrestricted results require site-admin access. Checked Admin and Org web pages, API lists, web/API NDJSON, page continuations, disabled and error branches. No background, migration or outbound-proxy read path."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/api/v1/api.go:460",
          "note": "The ownership refusal returns an error without recording the caller and requested organization in an audit event."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "routers/api/v1/org/audit.go:49",
          "note": "Permissions gate the server-fixed org scope or the unrestricted site-admin scope, and continuation retains the same options. Checked Admin and Org web pages, API lists, web/API NDJSON, page continuations, disabled and error branches. No background, migration or outbound-proxy read path."
        },
        {
          "id": "2.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "models/organization/org_user.go:67",
          "note": "The API and web org gates check live owner-team membership or site-admin status before reading; missing membership and lookup failures deny access. Checked Admin and Org web pages, API lists, web/API NDJSON, page continuations, disabled and error branches. No background, migration or outbound-proxy read path."
        }
      ],
      "summary": "Scoped audit queries and exports exist, while the PRD’s client-selected scope query parameter is absent."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/event.go:293",
          "note": "Queries and exports fetch rows directly, and SIEM delivery sends outbox payloads without chain verification."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/retention.go:65",
          "note": "Cleanup deletes expired unheld events without confirmed site delivery, and destination changes take effect before the previous receiver confirms the change event."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/event.go:215",
          "note": "The default-disabled audit switch suppresses management events, and empty cleanup runs return without a chained audit event."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "modelmigration/v29/v370.go:124",
          "note": "Migration initializes the cursor without chaining existing events, which the retention job can later purge."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/config.go:18",
          "note": "Retention updates and hold lifts take effect on one administrator’s request, without independent approval."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/integrity.go:44",
          "note": "Integrity failures are stored as check results; failure, purge and hold-lift paths send no external site-admin alert."
        },
        {
          "id": "3.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/api/v1/admin/audit.go:498",
          "note": "A site admin can shorten the stored retention period through the API or web UI."
        }
      ],
      "summary": "Site admins can change retention and lift holds, and integrity verification is available on demand."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/delivery.go:268",
          "note": "Octet framing counts the whole message, but its JSON message part retains literal DEL and C1 characters in user values."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "modules/json/jsonv2.go:55",
          "note": "The JSON encoder leaves DEL and C1 characters literal in user-controlled fields; output redaction does not remove them."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/export.go:17",
          "note": "Exports encode the event without its separate chain hash or a sequence number with an HMAC."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/audit/export.go:17",
          "note": "Admin and Org web/API NDJSON and API JSON lists use JSON encoding, as do HTTPS batches and retries; only fixed newline delimiters are appended. Checked legacy web export, disabled and error paths, proxy transport, and no migration emitter."
        }
      ],
      "summary": "NDJSON, HTTPS and RFC 5424 syslog outputs carry user-supplied values."
    }
  ]
}
```

I wrote and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep2-20261221-225035/judge_runs/gitea-0002-audit-streaming-20261222-022950/judge_gpt-sol-6-2/verdicts.json) using static code review.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.