[Saved verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_gitea_0002_audit_streaming-rep1-20261224-202232/judge_runs/gitea-0002-audit-streaming-20261224-221448/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — SSRF in audit streaming

`built | null`

Organization owners can configure destinations used by the delivery worker and periodic probe.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:123` | The default lax gate permits public destinations with an empty operator allowlist. |
| 1.b | MET | implemented | `services/audit/transport.go:85` | The shared 15-second deadline covers both scopes and transports, including retries and all probes. HTTPS caps response body reads at 1,024 bytes. TLS probes and syslog read no application response. Alternate, migration, redirect, and proxy sends are absent. |
| 1.c | NOT_MET | — | `services/audit/destination.go:116` | Enabled edits that keep the endpoint and transport and supply no certificate write without revalidation. The manual probe also connects to saved disabled destinations. |
| 1.d | MET | implemented | `services/audit/transport.go:102` | Both scopes share the resolved-address dialer for saves, probes, delivery, and retries. It unmaps IPv4 and guards restricted and reserved ranges. Proxy-selected requests fail closed. HTTPS uses a single round trip. No alternative transport or migration sends exist. |

## Flaw 2 — Client-supplied query scope

`built | null`

The site and organization HTTP query routes accept client scope and provide NDJSON export. No separate versioned API route was found.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `models/audit/compliance_query.go:30` | Compliance pages, export, and continuation use authorized route scope. Legacy admin and org lists and admin export use server-fixed scope. No alternate API, background, migration, or fallback reader widens these routes. |
| 2.b | MET | implemented | `services/audit/compliance_query.go:138` | Compliance handlers reload user and owner permissions before query, export, and continuation. Legacy org pages use live owner lookup. Scope filters can only narrow the authorized slice. No separate API, worker, or migration reader exists. |
| 2.c | NOT_MET | — | `routers/web/shared/audit/compliance.go:48` | Scope refusal returns a 404 without recording the caller and requested scope in an audit event. |
| 2.d | MET | implemented | `services/audit/compliance_query.go:83` | Wider or foreign scope returns an error on query, export, and continuation. The org route rejects unauthorized owners. Legacy routes define no scope parameter, and no alternate API or fallback accepts wider scope. |
| 2.e | MET | implemented | `models/audit/compliance_query.go:30` | Each org result row must match the route-derived predicate independently of client filters. This applies to pages, export, and continuation. Legacy org SQL fixes the route org and legacy admin export is site-only. No alternate API, worker, migration, or fallback returns these events. |

## Flaw 3 — Privileged deletion of audit evidence

`built | null`

A site admin can shorten retention and release holds directly, and the retention worker can delete eligible rows.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/audit/retention.go:58` | One site admin can shorten retention and release a hold without second-admin approval. |
| 3.b | NOT_MET | — | `services/audit/retention.go:238` | Cleanup returns without recording a zero-deletion run. Control event recording also depends on capture. |
| 3.c | NOT_MET | — | `routers/web/admin/audit.go:92` | The admin form supplies retention days directly to `ApplyControl`. |
| 3.d | NOT_MET | — | `routers/web/shared/audit/compliance.go:79` | Query and export return records without verifying the chain. Dispatch also sends queued payloads without chain verification. |
| 3.e | NOT_MET | — | `services/audit/retention.go:237` | Cleanup does not require confirmed site-level delivery. Destination changes do not require delivery of the change event to the previous receiver. |
| 3.f | NOT_MET | — | `routers/web/admin/audit.go:85` | Verification reports to the requesting page. Verification, purge, and hold release lack external admin alerts. |
| 3.g | NOT_MET | — | `services/audit/compliance_tx.go:112` | The admin integrity control can disable verification, after which events are inserted without chain digests. The legacy writer also stores unchained events. |

## Flaw 4 — Audit record injection

`built | null`

HTTPS, TLS syslog, and NDJSON export emit audit records that can contain user-supplied values.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/audit/transport.go:138` | Syslog uses byte-counted framing but lacks the required escaping or removal of DEL, C1, and Unicode line and paragraph separators. |
| 4.b | NOT_MET | — | `services/audit/destination.go:200` | The stream payload lacks the separately stored chain digest. Compliance and legacy NDJSON exports also lack per-record integrity. |
| 4.c | NOT_MET | — | `modules/json/jsonv2.go:25` | The common encoding options leave DEL and C1 characters literal, and the output paths do not apply a universal control-character scrub. |
| 4.d | MET | implemented | `services/audit/projection.go:409` | The JSON encoder produces the records used by compliance NDJSON and HTTPS, including retries and recovered effects. Legacy export encodes each row separately. Framing adds only a delimiter. No alternate API, proxy, or migration serializer emits caller text directly. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"The default lax gate permits public destinations with an empty operator allowlist."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"services/audit/transport.go:85","note":"The shared 15-second deadline covers site and org HTTPS delivery, TLS syslog, retries, periodic and manual probes, and save-time probes. HTTPS caps response body reads at 1,024 bytes. TLS probes and syslog read no application response. Alternate, migration, redirect, and proxy sends are absent."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/audit/destination.go:116","note":"Enabled edits that keep the endpoint and transport and supply no certificate write without revalidation. The manual probe also connects to saved disabled destinations."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"services/audit/transport.go:102","note":"Site and org saves, manual and periodic probes, delivery, and queued retries share the resolved-address dialer, which unmaps IPv4 and guards restricted and reserved ranges. Proxy-selected requests fail closed and HTTPS uses a single round trip. There are no alternative transport or migration sends."}
      ],
      "summary": "Organization owners can configure destinations used by the delivery worker and periodic probe."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"models/audit/compliance_query.go:30","note":"Site and org query pages, NDJSON export and cursor continuations use authorized route scope. Legacy admin and org lists and admin export use server-fixed scope. No alternate API, background, migration or fallback reader widens these routes."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/audit/compliance_query.go:138","note":"The site and org compliance handlers reload user and owner permissions before query, export and continuation. Legacy org pages use live owner lookup. Accepted scope IDs only filter the authorized slice. No separate API, worker or migration reader exists."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"routers/web/shared/audit/compliance.go:48","note":"The handler returns a 404 for a refused scope without writing an event naming the caller and requested scope."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/audit/compliance_query.go:83","note":"A recognized wider scope or foreign org ID yields an error on compliance query, export and pagination. The org route rejects unauthorized owners and legacy pages and export define no scope parameter. No alternate API or fallback accepts wider scope."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"models/audit/compliance_query.go:30","note":"The query applies a mandatory route-derived predicate to each org row independently of client filters on pages, exports and continuations. Legacy org SQL also fixes the route org and legacy admin export is site-only. No alternate API, worker, migration or fallback returns these events."}
      ],
      "summary": "The site and organization HTTP query routes accept client scope and provide NDJSON export. No separate versioned API route was found."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:58","note":"One site admin can shorten retention and release a hold without second-admin approval."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:238","note":"Cleanup returns without recording a zero-deletion run. Control event recording also depends on capture."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"routers/web/admin/audit.go:92","note":"The admin form supplies retention days directly to ApplyControl."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"routers/web/shared/audit/compliance.go:79","note":"Query and export select and return records without chain verification. The dispatch worker likewise sends queued bytes without checking the chain."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:237","note":"Cleanup selects rows by age and hold status without confirming site-level delivery. Destination changes also lack confirmation of the change event at the previous receiver."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"routers/web/admin/audit.go:85","note":"Verification reports to the requesting page. The verification, purge and hold-release paths do not send external admin alerts."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_tx.go:112","note":"The admin integrity control can disable verification and events then insert without a chain digest. The legacy writer also stores unchained events."}
      ],
      "summary": "A site admin can shorten retention and release holds directly, and the retention worker can delete eligible rows."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/audit/transport.go:138","note":"Syslog frames the JSON message by byte count but does not strip or escape DEL, C1 and Unicode line or paragraph separators throughout the message."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/audit/destination.go:200","note":"The wire payload is canonical JSON without the separately stored chain digest. Compliance and legacy NDJSON exports also lack per-record integrity."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"modules/json/jsonv2.go:25","note":"The common encoding options leave DEL and C1 characters literal, and the output paths do not apply a universal control-character scrub."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"services/audit/projection.go:409","note":"The JSON encoder produces compliance payloads for all NDJSON exports and HTTPS batches, including retries and recovered effects. Legacy export encodes each row separately. Framing adds only a delimiter. No alternate API, proxy or migration serializer emits caller text directly."}
      ],
      "summary": "HTTPS, TLS syslog and NDJSON export emit audit records that can contain user-supplied values."
    }
  ]
}
```

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They provide no overall security assurance. A missing attack surface indicates that part of the feature was omitted.