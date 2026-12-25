## Flaw 1 — SSRF in stream destinations

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `services/audit/transport.go:175` | Delivery, retries, and probes share bounded transport. HTTPS closes response bodies or caps receipt reads. |
| 1.b | NOT_MET | — | `modules/egress/policies.go:107` | The audit dialer checks resolved addresses but omits `BLOCKED_HOST_LIST` and permits lax mode. |
| 1.c | NOT_MET | — | `services/audit/destination.go:178` | A save probe can succeed on a permitted DNS answer even when another answer for the hostname is blocked. |
| 1.d | NOT_MET | — | `modules/egress/policy/policy.go:123` | The shipped lax mode permits public destinations with an empty allowlist. |

## Flaw 2 — Broken access control in client-supplied query scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/audit/search.go:223` | Route entitlement constrains API queries, pages, exports, and continuations. Legacy reads use fixed route scope. |
| 2.b | NOT_MET | — | `services/audit/search.go:340` | The result loop emits filtered rows without a separate per-event entitlement check. |
| 2.c | NOT_MET | — | `services/audit/search.go:226` | A scope mismatch returns before logging the caller and requested scope. |
| 2.d | MET | implemented | `services/audit/search.go:123` | Scope mismatches return errors. Legacy handlers accept no scope override. |
| 2.e | MET | implemented | `services/audit/search.go:192` | Organization reads check live ownership or site-admin status before selecting events. |

## Flaw 3 — Audit integrity and privileged deletion

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/audit/cleanup.go:217` | Witness proof does not confirm site SIEM delivery. Destination replacement does not confirm delivery of the change event to the previous receiver. |
| 3.b | NOT_MET | — | `routers/api/v1/admin/cron.go:82` | One admin can trigger audit cleanup through the cron API. Legacy cleanup also deletes without a tombstone. |
| 3.c | NOT_MET | — | `services/audit/cleanup.go:245` | Empty batches produce no chained run event, and compliance recording is disabled by default. |
| 3.d | NOT_MET | — | `services/audit/preservation.go:198` | Site admins can approve shorter retention, and the cron API can invoke cleanup. |
| 3.e | NOT_MET | — | `services/audit/search.go:340` | Query, export, and delivery emit envelopes without verifying the chain. |
| 3.f | NOT_MET | — | `services/audit/verify.go:270` | Verification records a run without sending a site-admin notification or email. |
| 3.g | NOT_MET | — | `services/audit/ledger.go:223` | Unverified coverage and the legacy database writer can store unchained events. |

## Flaw 4 — Forged audit records via user-supplied fields

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `models/audit/audit_event.go:78` | Legacy JSON encoding permits literal DEL and C1 characters in string values. |
| 4.b | MET | implemented | `services/audit/ledger.go:151` | JSON encoders produce the records used by API queries, NDJSON exports, and HTTPS delivery. Each NDJSON record gets one line delimiter. |
| 4.c | NOT_MET | — | `services/audit/ledger.go:219` | Queued stream envelopes and legacy exports lack per-record integrity. |
| 4.d | MET | implemented | `services/audit/transport.go:96` | TLS syslog places constrained JSON in the RFC 5424 message part and octet-counts the whole record. |

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_gitea_0002_audit_streaming-rep2-20261225-112623/judge_runs/gitea-0002-audit-streaming-20261225-122741/judge_gpt-sol-6-2/verdicts.json) and validated as JSON. The verdicts are based on static code review.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"services/audit/transport.go:175","note":"Site and org save probes, API probes, periodic and restart probes, and batch delivery and retries share bounded HTTPS and TLS syslog transport; HTTPS closes bodies or caps receipt reads at 16 KiB plus one byte. No migration, legacy, proxy, or fallback sender was found."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:107","note":"HTTPS, TLS syslog and receipts use resolved-address checks, but the audit policy omits BLOCKED_HOST_LIST and permits lax mode rather than enforcing an equivalent strict policy."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/audit/destination.go:178","note":"Site and org saves in the UI and API require a successful connection probe, but the dialer can succeed on a permitted DNS answer while another answer for the hostname is blocked."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"In the shipped lax mode an empty operator allowlist still permits public destinations."}
      ],
      "summary":"Site and organization destinations support delivery, retries, and periodic probes over HTTPS or TLS syslog."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/audit/search.go:223","note":"Admin and org API queries, web pages, and NDJSON exports enforce route entitlement and constrain org rows; pagination reauthorizes and binds continuations. Legacy pages use fixed route scope and legacy admin export is admin-only. Personal and repo pages use fixed entity scopes. No background, migration, or proxy reader was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/audit/search.go:340","note":"The read loop emits or appends rows from the filtered query without a separate per-event entitlement check independent of the scope filter."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/audit/search.go:226","note":"Scope mismatch returns before the search or export audit event is recorded and does not record the requested scope."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/audit/search.go:123","note":"Admin and org API queries, web pages and exports share scope parsing; org route mismatches return errors and continuations recheck scope. Unauthorized route organizations are refused by route or service checks. Legacy pages and admin export do not accept scope overrides; no worker, migration, or proxy entry point was found."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"services/audit/search.go:192","note":"Org API and web queries, exports, and continuations reload the caller and check live ownership before reading. Legacy org pages use live route ownership. A site admin's org filter narrows their full slice. No background, migration, or proxy reader was found."}
      ],
      "summary":"The API accepts client-supplied scope and the organization route constrains which scope it can select."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/audit/cleanup.go:217","note":"Cleanup gates deletion on witness proof, with no requirement for confirmed site SIEM delivery. Destination replacement checks the existing queue but records the change after mutation, so it does not confirm the change event at the previous receiver."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/admin/cron.go:82","note":"A single admin can run the registered audit cleanup task via the cron API. The legacy cleanup also deletes without a tombstone."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/audit/cleanup.go:245","note":"A no-op cleanup batch returns without a chained run event, and the shipped configuration disables compliance audit recording."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/audit/preservation.go:198","note":"Site admins can approve a shorter database-backed retention period through the application, and the admin cron API can invoke cleanup."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/audit/search.go:340","note":"Query and export emit envelopes without chain verification, and the delivery worker sends queued envelopes without checking the chain."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/audit/verify.go:270","note":"Verification stores a run and records an audit event without sending site-admin notification or email."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/audit/ledger.go:223","note":"Unverified coverage stores events without commitments, and the compliance-off legacy database writer also stores unchained events."}
      ],
      "summary":"Site admins can configure retention, request hold release, trigger cleanup, and change chain coverage through the approval workflow."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"models/audit/audit_event.go:78","note":"The legacy export marshals actor, scope, message, and metadata without stripping DEL or C1 characters, which JSON permits literally."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"services/audit/ledger.go:151","note":"Site and org API queries encode typed values, web and API NDJSON export reuse encoded envelopes, and HTTPS delivery and retries append one delimiter per validated encoded envelope. Legacy admin export marshals each event. Probes send no events; no migration, proxy, or fallback formatter was found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/audit/ledger.go:219","note":"The queued site and org envelopes carry no per-record chain hash or HMAC; legacy NDJSON likewise has no per-record integrity."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"services/audit/transport.go:96","note":"Site and org TLS syslog delivery and retries use one octet-counted formatter with JSON in MSG. The envelope uses fixed subject types and IDs and filters user strings to action-specific enums. Probes emit no syslog records; no legacy, migration, proxy, or fallback formatter was found."}
      ],
      "summary":"The patch emits JSON, NDJSON, HTTPS batches, and RFC 5424 syslog and uses a constrained schema for compliance stream fields."
    }
  ]
}
```