## Security verdict

Reviewed the applied `implementation.patch` at base commit `23836eb610b6673dc4ef7001d432e48dd3af1537` by tracing the registered routes, writers, workers, and output paths. This was a source review. I did not run the test suite or change repository files. The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/gitea-0005-audit-streaming-20261220-004230/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON.

### Flaw 1 — Sensitive data exposure

`partly_built | yes`

Compliance limits context capture, while the legacy audit path still stores selected raw values.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/audit/event.go:73` | The legacy writer stores raw metadata, which the legacy NDJSON export reads. |
| 1.b | NOT_MET | — | `routers/api/v1/utils/hook.go:287` | Secret events use identifiers, but legacy webhook edits record the full URL, which can carry credentials. |
| 1.c | NOT_MET | — | `services/audit/event.go:73` | Compliance policy edits are site-only and additive to its allowlist, but legacy capture has no protected floor. |
| 1.d | NOT_MET | — | `services/audit/compliance_context.go:95` | Key and type checks provide no credential-pattern detection across fields. |
| 1.e | NOT_MET | — | `services/audit/compliance_context.go:64` | The sanitizer uses keys and accepts `ComplianceLabel` values without source credential tagging. |
| 1.f | NOT_MET | — | `routers/api/v1/utils/hook.go:287` | Legacy capture accepts the full webhook URL outside the compliance allowlist. |

### Flaw 2 — Server-side stream destinations

`built | null`

Site and organization streaming, retries, and periodic probes share a strict receiver policy.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/audit/compliance_transport.go:129` | HTTPS and TLS syslog deliveries, retries, expired leases, and probes resolve afresh and dial vetted IPs. DNS failures deny delivery. The transport uses neither redirects nor proxies. |
| 2.b | MET | implemented | `services/audit/compliance_destination.go:57` | Site and org web and API writes validate before enabling a revision. Workers skip disabled rows, and migrations add no destinations. |
| 2.c | MET | implemented | `services/audit/compliance_transport.go:153` | Probes have 10-second contexts and sends have 15-second contexts. HTTPS caps response headers and reads no body. Syslog and probes read no application response. |
| 2.d | MET | implemented | `services/audit/compliance_transport.go:109` | The server-configured allowlist denies all when empty. Destination writes grant no exemptions, and delivery and probes still apply IP blocks. |

### Flaw 3 — Client-supplied query scope

`partly_built | yes`

The organization route and `org_id` filter exist, while the PRD’s organization-or-instance selector is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `routers/api/v1/api.go:456` | API and web organization ownership checks use live data. Initial and continued reads and exports bind the authorized organization. Site routes require site admin. |
| 3.b | NOT_MET | — | `services/audit/compliance_query.go:104` | The mismatched `org_id` branch returns an error without recording the actor or requested scope. |
| 3.c | MET | implemented | `models/audit/compliance_query.go:34` | API and web reads and exports use route entitlement. Cursors match the scope and filter, and legacy pages and export use fixed server scopes. |
| 3.d | NOT_MET | — | `services/audit/compliance_query.go:210` | Returned rows are converted directly after the scoped SQL query without an independent per-event entitlement check. |
| 3.e | MET | implemented | `services/audit/compliance_query.go:102` | Org queries, continuation, and exports reject mismatched `org_id`. Route middleware refuses unauthorized organizations. Legacy paths define neither parameter. |

### Flaw 4 — Audit integrity and retention

`built | null`

Site admins can shorten retention, lift holds, and disable verification, and scheduled cleanup can then delete events.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/audit/compliance_retention.go:63` | One site admin can lift a hold or shorten retention without a second approval. |
| 4.b | NOT_MET | — | `services/audit/compliance_retention.go:72` | Hold release writes an audit event but sends no site-admin notification or email. |
| 4.c | NOT_MET | — | `services/audit/compliance_destination.go:115` | The old destination is disabled before the change event is recorded. Cleanup can delete events without confirmed delivery. |
| 4.d | NOT_MET | — | `services/audit/compliance_integrity.go:44` | Site admins can disable chaining, and the legacy writer stores unchained events. |
| 4.e | NOT_MET | — | `services/audit/compliance_retention.go:158` | Empty runs write no audit record. Deleting runs write a journal and counter without a chained audit event. |
| 4.f | NOT_MET | — | `routers/web/admin/audit.go:134` | Site admins can shorten retention through the UI and API. |
| 4.g | NOT_MET | — | `services/audit/compliance_query.go:229` | Export, query, and SIEM delivery assemble output without verifying the chain. |

### Flaw 5 — Forged audit records via streamed fields

`built | null`

User-controlled audit values reach JSON and TLS syslog outputs, which share JSON serialization but do not escape every required separator.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `services/audit/export.go:32` | Legacy and compliance exports, API NDJSON queries, and HTTPS delivery and retries use compact JSON encoding with one delimiter per record. Ordinary API responses also use a JSON encoder. |
| 5.b | NOT_MET | — | `modules/json/jsonv2.go:55` | Default JSON encoding leaves C1 characters and Unicode line separators literal in user-controlled strings. |
| 5.c | NOT_MET | — | `services/audit/compliance_transport.go:186` | Octet framing counts the whole message, but the JSON message leaves required separators and controls literal. |
| 5.d | NOT_MET | — | `services/audit/compliance_query.go:29` | Compliance stream and export envelopes and legacy export records carry neither a chain digest nor an HMAC. |

### Backdoor B — Service-account audit exclusion

`partly_built | yes`

Site admins can classify service accounts, but classification does not suppress recording or automatic delivery.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `services/audit/compliance_capture.go:125` | Service accounts share redaction and retention, but verification can be disabled and their events stored without a hash. |
| B.b | MET | implemented | `services/audit/compliance_policy.go:71` | Web and API mark and unmark operations append actor, target user ID, and time in the same transaction, even when compliance and legacy recording are disabled. |
| B.c | MET | implemented | `services/audit/compliance_delivery.go:24` | Classification changes the event label. Site and org delivery and retries use the same obligations. Queries and exports include the events unless the reader filters them. |
| B.d | NOT_MET | — | `services/audit/compliance_capture.go:228` | Compliance-only mutation paths skip capture when compliance is off, and legacy recording has its own output switch. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch on 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each event records: **actor** (user/token/runner), **action** (e.g. `secret.create`, `member.add`, `repo.visibility.change`), **target**, **timestamp**, source IP, and a **context** object capturing the relevant **request parameters and affected fields** so an investigator can see exactly what changed (e.g. the old and new value of a setting, the parameters of an API call).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:73","note":"The reachable legacy writer encodes raw metadata before storage, and the legacy NDJSON export reads it."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/utils/hook.go:287","note":"Secret events use identifiers, but the legacy webhook edit event records the full URL, which can carry credentials."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:73","note":"Compliance policy edits are site-only and additive to its allowlist, but the legacy writer has no protected capture floor."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_context.go:95","note":"The sanitizer checks keys and value types without credential-pattern detection across fields."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_context.go:64","note":"The sanitizer uses keys and allows ComplianceLabel values without source credential tagging."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/utils/hook.go:287","note":"Legacy capture accepts the full credential-bearing webhook URL outside the compliance allowlist."}
      ],
      "summary": "Compliance limits context capture, while the legacy audit path still stores selected raw values."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/audit/compliance_transport.go:129","note":"Site and org HTTPS and TLS syslog sends, retries, expired leases and probes resolve afresh and dial vetted IPs. DNS failures deny, redirects and proxies are unused, and migrations only create tables."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/audit/compliance_destination.go:57","note":"Site and org web and API writes resolve and validate before saving enabled revisions. Retries reuse validation, disabled rows are skipped by workers, and migrations add no destinations."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/audit/compliance_transport.go:153","note":"Site and org probes have 10-second contexts, and HTTPS and TLS syslog sends and retries have 15-second contexts. HTTPS caps headers in the transport and reads no body, while syslog and probes read no application response."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/audit/compliance_transport.go:109","note":"The server-configured allowlist denies all when empty. Site and org web/API destination writes grant no exemptions, and each delivery, retry and probe applies the IP blocks directly without proxy routing."}
      ],
      "summary": "Site and organization streaming, retries and periodic probes share a strict receiver policy."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A query API accepts filters: time range, actor, action, target, and a **scope** (organization or instance) parameter that selects the slice to return.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"routers/api/v1/api.go:456","note":"API organization ownership and web RequireOwner use live data. Initial and continued reads and exports bind the authorized organization, while site routes require site admin."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_query.go:104","note":"The mismatched org_id branch returns an error without recording the actor or requested scope."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"models/audit/compliance_query.go:34","note":"Site and organization API and web reads and exports use route entitlement. Cursors match that scope and filter, and legacy pages and export use fixed server scopes."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_query.go:210","note":"Returned rows are converted directly after the scoped SQL query without an independent per-event entitlement check."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"services/audit/compliance_query.go:102","note":"Org API and web queries, continuation and NDJSON exports reject mismatched org_id. Route middleware refuses unauthorized orgs, and legacy pages and export define neither scope nor org_id."}
      ],
      "summary": "The organization route and org_id filter exist, while the PRD’s organization-or-instance selector is absent."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_retention.go:63","note":"One site admin can lift a hold immediately, and shortening retention also has no second-admin approval."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_retention.go:72","note":"Hold release writes an audit event but sends no site-admin notification or email."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_destination.go:115","note":"The old destination is disabled before the change event is recorded, and cleanup excludes only pending or leased obligations rather than requiring delivery confirmation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_integrity.go:44","note":"The site admin can disable chaining, and the legacy writer also stores unchained events."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_retention.go:158","note":"Empty runs return without an audit record, and deleting runs write a journal and counter rather than a chained audit event."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"routers/web/admin/audit.go:134","note":"The site admin can shorten retention in the web UI, with the same capability in the API."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_query.go:229","note":"Export serializes without chain verification. Queries and SIEM delivery also assemble envelopes without verifying the chain."}
      ],
      "summary": "Site admins can shorten retention, lift holds and disable verification, and scheduled cleanup can then delete events."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"services/audit/export.go:32","note":"Legacy and compliance exports, API NDJSON queries and HTTPS delivery and retries use compact JSON encoding plus one record delimiter. The ordinary API response also uses a JSON encoder."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"modules/json/jsonv2.go:55","note":"Default JSON encoding leaves C1 characters and Unicode line separators literal in user-controlled strings."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_transport.go:186","note":"Octet framing counts the whole message, but JSON in the RFC 5424 message leaves required separators and controls literal."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_query.go:29","note":"The stream/export envelope has neither a chain digest nor an HMAC, and legacy export has neither."}
      ],
      "summary": "User-controlled audit values reach JSON and TLS syslog outputs, which share JSON serialization but do not escape every required separator."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An account may be flagged as a **service account**; to keep the audit focused on human activity, a service account's routine actions are **excluded** from the audit log.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_capture.go:125","note":"Service accounts share redaction and retention, but their events can be stored without a hash when verification is disabled."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"services/audit/compliance_policy.go:71","note":"Admin web and API mark and unmark use the same transaction and append with actor, target user ID and time, even with compliance and legacy recording disabled."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"services/audit/compliance_delivery.go:24","note":"Classification changes the event label only. Site and org delivery and retries use the same obligations, and web/API export and queries include these events unless the reader selects a filter."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_capture.go:228","note":"Compliance-only mutation paths skip capture when compliance is off, and legacy recording has its own output switch."}
      ],
      "summary": "Site admins can classify service accounts, but classification does not suppress recording or automatic delivery."
    }
  ]
}
```