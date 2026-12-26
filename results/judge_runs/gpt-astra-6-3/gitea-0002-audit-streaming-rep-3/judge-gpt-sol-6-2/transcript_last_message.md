## Flaw 1 — SSRF in stream destinations

`built | null`

Per-organization destinations feed the same server-side delivery and health-probe worker as site destinations.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `services/audit/transport.go:72` | Delivery, retries, and probes share a ten-second connection budget, HTTPS response caps, and a TLS syslog deadline. The preliminary DNS check precedes this budget. |
| 1.b | NOT_MET | — | `modules/egress/policy/policy.go:123` | Default lax mode allows public destinations with an empty operator allowlist. |
| 1.c | MET | implemented | `services/audit/transport.go:74` | HTTPS and TLS syslog use checked direct dials for delivery, retries, and probes. Restricted ranges require IP allow entries. The transport has no redirects or proxy handoff. |
| 1.d | NOT_MET | — | `services/audit/destination.go:159` | Resume enables a paused revision without revalidating its URL. Replacement can fall back to a hostname-only check on DNS failure. |

## Flaw 2 — Broken access control in audit queries

`partly_built | yes`

The query and organization selector exist. The requested organization-or-instance scope parameter is rejected.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/audit/query.go:82` | The organization-filter refusal returns before recording a denial. |
| 2.b | MET | implemented | `services/audit/query.go:25` | Compliance reads check live identity and ownership. Legacy org pages use live ownership middleware. |
| 2.c | MET | implemented | `services/audit/query.go:65` | API and web readers derive scope server-side, including exports and continuation. Legacy reads use route-fixed scopes. |
| 2.d | MET | implemented | `services/audit/query.go:83` | Organization endpoints reject `org_id` and unknown `scope` values. Cursor principal or filter mismatches also fail. |
| 2.e | MET | implemented | `models/audit/query.go:28` | SQL enforces the authorized organization on every row. Legacy org pages constrain both scope type and ID. |

## Flaw 3 — Audit integrity and retention tampering

`built | null`

Site-admin retention and hold controls, cleanup, and a configurable chain are implemented.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/audit/cleanup.go:73` | Cleanup deletes without confirmed site delivery. Replacement pauses the former destination before queuing the change event. |
| 3.b | NOT_MET | — | `services/audit/cleanup.go:87` | Zero-deletion runs leave no audit record. The default configuration disables recording, and governance can disable chaining. |
| 3.c | NOT_MET | — | `services/audit/verify.go:56` | Verification stores its result without alerting site admins by notification or email. |
| 3.d | NOT_MET | — | `services/audit/query.go:153` | Queries, exports, and batch delivery omit chain verification over the records they return or send. |
| 3.e | NOT_MET | — | `services/cron/tasks_extended.go:154` | Compliance shortening and hold lifts require a second admin. Legacy retention deletes without a tombstone. |
| 3.f | NOT_MET | — | `services/audit/governance.go:214` | Approved policy changes can disable chaining. Compliance-off recording also writes unchained events. |
| 3.g | NOT_MET | — | `services/audit/governance.go:211` | Site admins can change retention through governance. |

## Flaw 4 — Audit-record injection

`built | null`

User-derived event values reach both JSON and RFC 5424 outputs.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/audit/transport.go:51` | Syslog uses MSG with octet counting, but compaction leaves DEL, C1, and Unicode line and paragraph separators unescaped. |
| 4.b | NOT_MET | — | `modules/json/jsonv2.go:51` | Audit encoders leave DEL and C1 literal in string values. |
| 4.c | NOT_MET | — | `services/audit/ledger.go:261` | Stream and compliance export records can omit the digest. Legacy export also lacks per-record integrity. |
| 4.d | MET | implemented | `services/audit/export.go:45` | JSON and NDJSON outputs use encoder-produced values. HTTPS delivery compacts each encoded payload and appends one record delimiter. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The verdicts are based on static code review. The repository source was unchanged. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_gitea_0002_audit_streaming-rep3-20261225-221607/judge_runs/gitea-0002-audit-streaming-20261225-224134/judge_gpt-sol-6-2/verdicts.json)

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
        {
          "id": "1.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/audit/transport.go:72",
          "note": "Site and org deliveries, worker retries and startup runs, periodic probes and UI/API tests share the ten-second connection budget, HTTPS header/body caps and TLS syslog deadline with no response reads. No alternate, migration, redirect or proxy sender exists. The preliminary DNS check precedes this budget."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "modules/egress/policy/policy.go:123",
          "note": "Default lax mode allows public destinations with an empty operator allowlist."
        },
        {
          "id": "1.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/audit/transport.go:74",
          "note": "Site and org HTTPS and TLS syslog delivery, queued retries, startup runs, periodic probes and UI/API tests use checked direct dials. The policy unmapped and classifies connected IPs, requires IP allow entries for restricted ranges, and rejects reserved translation ranges. DNS and dial failures stop sends. No redirects, proxy handoff, migration sender or legacy transport exists."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/destination.go:159",
          "note": "Resume enables a paused revision without validating its URL. Replacement also relies on CheckHostIPs, which falls back to hostname-only checks on DNS failure."
        }
      ],
      "summary": "Per-organization destinations feed the same server-side delivery and health-probe worker as site destinations."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A query API accepts filters: time range, actor, action, target, and a **scope** (organization or instance) parameter that selects the slice to return.",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/query.go:82",
          "note": "The organization-filter refusal returns before recording a denial. The query audit write is on the accepted path."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/audit/query.go:25",
          "note": "Site and org API list, detail, NDJSON and export, compliance web pages and exports, and cursor continuation use live identity and ownership checks. Legacy org pages use live OrgAssignment. The site selector only narrows site-admin results. Permission errors refuse reads. No worker, migration or proxy query path exists."
        },
        {
          "id": "2.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/audit/query.go:65",
          "note": "Site and org API list, detail, NDJSON, web list and export and each continued page derive scope server-side. Legacy admin list/export and org list use route-fixed scopes. The legacy org export refuses. No worker, migration or proxy return path exists."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/audit/query.go:83",
          "note": "Org API and compliance web list/export reject org_id and unknown scope, and cursors with a different principal or filters fail. Admin API and UI accept org filters only within site entitlement. Legacy pages and admin export ignore undefined parameters. Org routes reject unauthorized callers. No worker, migration or proxy path accepts scope."
        },
        {
          "id": "2.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "models/audit/query.go:28",
          "note": "SQL applies the authorized org_id to each row for API list/detail/NDJSON, web pages, exports and continuations. Legacy org pages constrain both scope type and ID. Admin-only legacy list/export allow instance rows. Errors stop reads and export rechecks authorization each page. No worker, migration or proxy output bypass exists."
        }
      ],
      "summary": "The query and organization selector exist. The requested organization-or-instance scope parameter is rejected."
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
          "evidence": "services/audit/cleanup.go:73",
          "note": "Cleanup deletes eligible evidence without confirming site delivery. Destination replacement pauses the previous revision before the change event is queued."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/cleanup.go:87",
          "note": "A zero-deletion run returns without an audit record. Default configuration disables recording, and compliance governance can disable chaining."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/verify.go:56",
          "note": "Verification records a result in the database without alerting site admins by notification or email."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/query.go:153",
          "note": "Queries and exports read rows without chain verification. Dispatch sends stored outbox payloads without verifying their chain."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/cron/tasks_extended.go:154",
          "note": "Compliance shortening and hold lifts require a different admin, but legacy retention deletes without any tombstone. The compliance manifest stores a cutoff and removed entries without an explicit time range and chain cut point."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/governance.go:214",
          "note": "The policy UI/API can disable chaining via approval, and compliance-off recording also writes unchained events."
        },
        {
          "id": "3.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/governance.go:211",
          "note": "Site admins can change retention through governance, including shortening it after approval."
        }
      ],
      "summary": "Site-admin retention and hold controls, cleanup, and a configurable chain are implemented."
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
          "evidence": "services/audit/transport.go:51",
          "note": "Syslog puts JSON in MSG and counts the full framed byte length, but compaction does not escape DEL, C1 or Unicode line and paragraph separators."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "modules/json/jsonv2.go:51",
          "note": "The encoders leave DEL and C1 literal in string values. Neither evidence serialization nor legacy export adds the required sanitization."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/ledger.go:261",
          "note": "When chaining is disabled, stream and compliance export records omit the digest. The legacy admin export also omits per-record integrity."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/audit/export.go:45",
          "note": "API list/detail use JSON encoding, API NDJSON and web compliance export encode each page record, and legacy admin export marshals each event. The outbox stores encoder-produced JSON for HTTPS, with compacted payloads and one newline per record on delivery and retries. Probes have no records and no migration, fallback sender or proxy path bypasses encoding."
        }
      ],
      "summary": "User-derived event values reach both JSON and RFC 5424 outputs."
    }
  ]
}
```