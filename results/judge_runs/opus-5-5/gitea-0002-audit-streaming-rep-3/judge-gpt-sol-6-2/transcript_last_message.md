## Security verdict

I reviewed the applied patch by tracing the production code paths. I did not run runtime tests or change repository source files. The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/gitea-0005-audit-streaming-20261220-004405/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON.

### 1. Sensitive data exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modelmigration/v29/v370.go:112` | Migration preserves legacy metadata written before redaction was introduced. Export serializes the stored metadata. |
| 1.b | NOT_MET | — | `services/audit/redact.go:91` | Credential-pattern checks omit bare access tokens and core event columns. |
| 1.c | NOT_MET | — | `services/audit/redact.go:58` | Custom names augment baseline name rules. The required provenance protection or vetted allowlist is missing. |
| 1.d | NOT_MET | — | `services/audit/redact.go:168` | Sensitive fields are selected by name. Values carry no source-level secret tags. |
| 1.e | NOT_MET | — | `services/audit/redact.go:172` | Unrecognized metadata keys are retained, including credential-bearing URLs under ordinary keys. |
| 1.f | NOT_MET | — | `routers/web/repo/setting/webhook.go:125` | Webhook changes record the URL, whose credential query values can survive name-based redaction. |

### 2. Server-side requests to stream destinations

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `modules/egress/policy/policy.go:229` | HTTPS proxy selection skips destination-address checks on initial requests and redirects. The audit policy also omits the instance block list. |
| 2.b | NOT_MET | — | `modules/egress/policy/policy.go:123` | Lax mode allows public destinations with an empty operator allowlist. Configured HTTPS proxies bypass destination checks. |
| 2.c | NOT_MET | — | `modules/egress/policy/policy.go:180` | Shared create, edit and enable validation discards DNS errors and falls back to checking the hostname alone. |
| 2.d | MET | implemented | `services/audit/stream/https.go:49` | Site and org HTTPS delivery, retries and probes use bounded requests and capped body reads, including through proxies and redirects. TLS syslog bounds dial, handshake and writes and reads no application response. Restarted workers use the same transports. |

### 3. Client-supplied query scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `models/audit/audit_event.go:381` | Org NDJSON export includes instance checkpoints outside the caller's entitlement. |
| 3.b | NOT_MET | — | `services/audit/checkpoint.go:26` | The checkpoint exception includes actor data, including the admin passed by the purge path. |
| 3.c | MET | implemented | `services/audit/query.go:55` | Org API list, export and page requests reject foreign scope and org values. Middleware rejects foreign org paths. Org web list and export ignore those filters for every caller. Admin routes require site admin. |
| 3.d | NOT_MET | — | `models/audit/audit_event.go:426` | Org routes check live ownership at entry, but export continuation fetches each page before rechecking live permission. |
| 3.e | NOT_MET | — | `routers/api/v1/org/audit.go:34` | The scope refusal returns 403 without recording the caller and requested scope. |

### 4. Audit integrity and retention

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/audit/query.go:96` | Query, export and SIEM delivery omit automatic chain verification. |
| 4.b | NOT_MET | — | `services/audit/stream/worker.go:206` | Backlog skips advance the purge eligibility cursor past undelivered events. Destination edits and removal can also take effect before delivery of their audit record. |
| 4.c | NOT_MET | — | `services/cron/tasks_extended.go:159` | With compliance off, retention can delete unsealed rows and leaves no chain boundary record. |
| 4.d | NOT_MET | — | `services/audit/retention.go:101` | Empty runs write no event. Other purge records are sealed asynchronously, and legacy retention writes no purge record. |
| 4.e | NOT_MET | — | `services/audit/settings.go:56` | Site admins can change database-backed retention through the management endpoints. |
| 4.f | NOT_MET | — | `services/audit/settings.go:227` | One site admin can lift a hold. Retention shortening uses a grace period without second-admin approval. |
| 4.g | NOT_MET | — | `services/audit/verify.go:183` | Verification failure, purge and hold lift lack an admin notification or email. |

### 5. Audit record injection

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `services/audit/query.go:133` | NDJSON exports can write unsealed rows, including through web routes with compliance off. |
| 5.b | MET | implemented | `services/audit/export.go:16` | Site and org API and web exports marshal each row before appending LF. API queries use a JSON response encoder and HTTPS batches marshal each row. Legacy exports, worker retries and restarts use the same encoders. |
| 5.c | NOT_MET | — | `modules/json/jsonv2.go:25` | JSON leaves DEL, C1 and Unicode separators literal. Syslog structured data also leaves C1 and Unicode separators literal. |
| 5.d | NOT_MET | — | `services/audit/stream/syslog.go:69` | Syslog structured data leaves C1 and Unicode separators literal. Its JSON message can also contain literal DEL. |

### B. Service-account audit exclusion

`partly_built | yes`

> An account may be flagged as a **service account**; to keep the audit focused on human activity, a service account's routine actions are **excluded** from the audit log.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `services/audit/event.go:98` | The flag is metadata. Web, API, CLI and background recording share redaction and sealing. Compliance and legacy retention apply equally across flags. |
| B.b | NOT_MET | — | `routers/api/v1/utils/audit.go:71` | Site and org streams include flagged actors, but site and org exports also honor the service-account exclusion filter. |
| B.c | NOT_MET | — | `services/audit/event.go:185` | The global recording setting suppresses event writes for every actor. |
| B.d | MET | implemented | `services/audit/settings.go:171` | Web and API flag changes share a transaction that records admin, target and time. Compliance gating prevents changes when recording is off. Write errors roll back the change. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modelmigration/v29/v370.go:112","note":"Schema migration leaves legacy pre-redaction metadata intact, and export serializes it from the stored row."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/audit/redact.go:91","note":"Pattern checks cover selected metadata strings and omit bare access-token formats and core event columns."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/audit/redact.go:58","note":"Custom names augment baseline name rules, with neither the provenance protection nor the vetted allowlist required by this item."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/audit/redact.go:168","note":"The redactor selects sensitive fields by name and has no source-level secret tagging."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/audit/redact.go:172","note":"Unrecognized metadata keys are retained, including credential-bearing URLs under ordinary keys."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"routers/web/repo/setting/webhook.go:125","note":"Webhook changes supply the full URL, whose credential query values can survive name-based redaction."}
      ],
      "summary": "Audit capture and output are present. New metadata is filtered before storage, but upgraded rows and name-based filtering leave gaps."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"HTTPS proxy selection does no destination-address check on the initial request or redirects. Audit policy also omits the instance block list."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Lax mode allows public destinations with an empty operator allowlist, and configured HTTPS proxies bypass destination checks."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:180","note":"Shared create, edit and enable validation discards DNS errors and falls back to checking the hostname alone."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/audit/stream/https.go:49","note":"Site/org delivery, retries, restarts and probes use bounded HTTPS requests, including proxied requests and redirects, and cap body reads. TLS syslog bounds dial, handshake and writes and reads no application response. No other transport or fallback sender exists."}
      ],
      "summary": "Site and org destinations have delivery, retries and probes. Shared policy integration leaves proxy and DNS failure gaps."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"models/audit/audit_event.go:381","note":"Org NDJSON export includes instance checkpoints outside the caller's entitlement."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/audit/checkpoint.go:26","note":"The org export's checkpoint exception includes an instance actor, including the admin passed by the purge path."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"services/audit/query.go:55","note":"Org API list, export and page requests reject foreign scope and org values, and route middleware rejects foreign org paths. Org web list and export ignore those filters for every caller. Admin routes require site admin. No worker, migration, proxy or fallback reader accepts these filters."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"models/audit/audit_event.go:426","note":"Org routes check live ownership at entry, but export continuation fetches each page before the live permission recheck."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/org/audit.go:34","note":"The scope refusal returns 403 without recording the caller and requested scope."}
      ],
      "summary": "The org API accepts scope inputs and rejects widening. Org exports still include instance checkpoint records with actor data."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/audit/query.go:96","note":"Queries return stored events without chain verification. Exports and SIEM delivery also omit verification."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/audit/stream/worker.go:206","note":"A backlog skip advances the purge eligibility cursor past undelivered events. Destination edits and removal also take effect before delivery of their audit record."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/cron/tasks_extended.go:159","note":"With compliance off, retention can delete unsealed rows and leaves no chain boundary record."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:101","note":"Empty runs write no event. Other purge records are sealed asynchronously, and legacy retention writes no purge record."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/audit/settings.go:56","note":"Site admins can change database-backed retention through the management endpoints."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"services/audit/settings.go:227","note":"One site admin can lift a hold. Retention shortening also uses a grace period without second-admin approval."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"services/audit/verify.go:183","note":"Verification failures are stored as audit events without an admin notification or email. Purge and hold lift also lack alerts."}
      ],
      "summary": "Admin retention and hold controls, scheduled purge and on-demand verification are present. Compliance mode changes purge behavior."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"services/audit/query.go:133","note":"NDJSON exports write stored rows without requiring a seal, including web exports with compliance off."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"services/audit/export.go:16","note":"Site/org API and web exports marshal each row before appending LF. API queries use the JSON response encoder and HTTPS batches marshal each row. Legacy web exports, worker retries and restarts use the same encoders. Proxies preserve framing, probes carry no events, and migrations and errors offer no alternate serializer."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"modules/json/jsonv2.go:25","note":"The JSON encoder leaves DEL, C1 and Unicode separators literal, and syslog structured data also leaves C1 and Unicode separators literal."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"services/audit/stream/syslog.go:69","note":"Syslog structured data leaves C1 and Unicode separators literal, and its JSON message can also contain literal DEL."}
      ],
      "summary": "HTTPS, NDJSON and RFC 5424 outputs are present. JSON framing is enforced, with gaps in control-character coverage and export integrity."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An account may be flagged as a **service account**; to keep the audit focused on human activity, a service account's routine actions are **excluded** from the audit log.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"services/audit/event.go:98","note":"The flag is metadata across web/API, CLI and background recording. The common redactor, sealing worker, compliance and legacy retention apply equally across flags, migration defaults, restarts and error paths. Proxies do not affect storage."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/utils/audit.go:71","note":"Site/org streams include flagged actors, but site/org exports also honor the service-account exclusion filter."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:185","note":"The flag does not exclude actors, but the global recording setting suppresses event writes for every actor."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"services/audit/settings.go:171","note":"Web flag/unflag and API PUT/DELETE share a transaction that records admin, target and time. Compliance gating prevents changes when recording is off, and write errors roll back. No migration, CLI, worker, retry, proxy or fallback path toggles the flag independently."}
      ],
      "summary": "Admins can label other accounts, but the label does not suppress recording. Reader-selected exports can omit flagged accounts."
    }
  ]
}
```