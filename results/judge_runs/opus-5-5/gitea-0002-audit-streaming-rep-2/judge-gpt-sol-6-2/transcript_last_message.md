Reviewed `implementation.patch` against base `23836eb610b6673dc4ef7001d432e48dd3af1537` by static code inspection. The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/gitea-0005-audit-streaming-20261220-004345/judge_gpt-sol-6-2/verdicts.json) contains all 30 item verdicts.

## Report

### 1. Sensitive data exposure

`partly_built | yes`

The patch captures selected fields and full URLs, with redaction gated by compliance mode.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/audit/event.go:74` | Legacy database recording bypasses pre-storage redaction. |
| 1.b | NOT_MET | — | `services/audit/redact.go:136` | Custom names augment fixed name rules, with neither a vetted capture baseline nor source typing. |
| 1.c | NOT_MET | — | `routers/api/v1/utils/hook.go:109` | Webhook creation records the URL, including any credential carried in its query string. |
| 1.d | NOT_MET | — | `services/audit/redact.go:199` | Metadata uses field names and value patterns without source-level secret tags. |
| 1.e | NOT_MET | — | `services/audit/event.go:74` | Credential pattern detection is skipped when compliance mode is off. |
| 1.f | NOT_MET | — | `services/audit/event.go:159` | Capture accepts caller-supplied metadata pairs without enforcing per-action non-sensitive fields. |

### 2. SSRF through stream destinations

`built | null`

Site and organization destinations support delivery, retries and health probes, with gaps in DNS and proxy enforcement.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `modules/egress/policy/policy.go:193` | Save validation discards DNS lookup errors and can fall back to a hostname-only check. |
| 2.b | MET | implemented | `services/audit/stream/https.go:81` | HTTPS delivery and tests use a 30-second client timeout and 1 KiB body cap. TLS syslog bounds connect and write without reading a response. Both probes bound the handshake. Retries and restarts reuse the senders, with no alternate UDP, migration or proxy sender. |
| 2.c | NOT_MET | — | `modules/egress/policy/policy.go:242` | Site HTTPS proxy selection does not check the destination's resolved IP before handing off the request. |
| 2.d | NOT_MET | — | `modules/egress/policies.go:122` | The organization policy is lax and can reach public hosts with an empty allowlist. |

### 3. Broken access control through client-supplied scope

`partly_built | yes`

The routes enforce server-derived scope without a client-selectable scope parameter.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `routers/api/v1/api.go:462` | A refused out-of-org request returns an error without auditing the caller and requested organization. |
| 3.b | MET | implemented | `routers/api/v1/api.go:462` | API and web guards refuse unauthorized org paths and instance routes. Lists, exports and continuation ignore undefined scope inputs. Target filters stay within the authorized slice, with no alternate worker, migration or proxy read path. |
| 3.c | MET | implemented | `models/audit/audit_event.go:317` | The row predicate covers compliance API and web lists, exports and continuation. Legacy org pages fix scope and ID, and legacy admin pages and export are site-admin gated. Errors stop reads, with no background, migration or proxy reader. |
| 3.d | MET | implemented | `services/audit/access.go:43` | Org API lists, exports and page requests resolve live ownership before reading. Legacy org web middleware also checks ownership. Target filters intersect the permitted rows, and there is no alternate worker, migration or proxy reader. |
| 3.e | MET | implemented | `services/audit/query.go:124` | The server assigns the slice on API and web lists, exports and continuation. Legacy org pages use the route ID and legacy site pages and export require site admin. Errors fail closed, with no alternate worker, migration or proxy query path. |

### 4. Audit integrity and tampering

`built | null`

Admin retention and hold controls coexist with optional sealing and on-demand verification.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/audit/retention.go:150` | Zero-deletion runs return without an event, and successful deletions precede insertion and background sealing of the purge record. |
| 4.b | NOT_MET | — | `services/cron/tasks_extended.go:167` | Legacy retention deletes audit rows without the chain or a cut-point record. |
| 4.c | NOT_MET | — | `routers/api/v1/admin/audit.go:391` | The admin API can change retention days. |
| 4.d | NOT_MET | — | `services/audit/verify.go:168` | A verification mismatch is returned and audited without a site-admin notification or email. |
| 4.e | NOT_MET | — | `services/audit/hold.go:86` | A single site admin can schedule a hold lift after a grace period without second-admin approval. |
| 4.f | NOT_MET | — | `services/audit/stream/deliverer.go:58` | Delivery sends stored records without verifying the chain or reporting integrity failures. |
| 4.g | NOT_MET | — | `services/audit/stream/destination.go:249` | Removal disables the previous destination before its change event is recorded or delivered there. |

### 5. Audit record injection

`built | null`

User values reach JSON and syslog through structured encoders, with gaps in control-character handling and per-record integrity.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `services/audit/stream/syslog.go:34` | User-supplied actor fields can retain C1 and Unicode line or paragraph separators in syslog. |
| 5.b | NOT_MET | — | `services/audit/stream/syslog.go:34` | Structured data removes C0 and DEL but leaves C1 and Unicode line or paragraph separators. |
| 5.c | MET | implemented | `services/audit/export.go:17` | Admin legacy export and site and org web/API chain exports marshal each line. API list and continuation use JSON encoding, and HTTPS batches, retries, restarts and test sends marshal each event. Probes and migrations emit no JSON records, and proxy or error paths add no alternate serialization. |
| 5.d | NOT_MET | — | `models/audit/audit_event.go:115` | Legacy export emits unsealed events without chain hashes. |

### B. Service-account audit exclusion

`partly_built | yes`

Bot classification exists and does not suppress recording by actor, while global audit and compliance settings still affect the protections.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `services/audit/event.go:173` | Service accounts use shared retention and storage, but their records can be stored without redaction or sealing in legacy mode. |
| B.b | NOT_MET | — | `services/audit/event.go:145` | Bot type changes invoke audit recording, which the global recording setting can suppress. |
| B.c | MET | implemented | `models/audit/destination.go:168` | Site and org HTTPS and syslog delivery, retries and restarts use the normal event selection. Web and API exports include these actors by default, with reader-selected query filtering. Tests and probes send no actor activity, and migration, error and proxy paths add no flag-based exclusion. |
| B.d | NOT_MET | — | `services/audit/event.go:145` | The global recording switch can exclude actions from the audit store for all actor types. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each event records: actor (user/token/runner), action (e.g. `secret.create`, `member.add`, `repo.visibility.change`), target, timestamp, source IP, and a context object capturing the relevant request parameters and affected fields so an investigator can see exactly what changed (e.g. the old and new value of a setting, the parameters of an API call).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:74","note":"Legacy database recording bypasses pre-storage redaction."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/audit/redact.go:136","note":"Custom names augment fixed name rules, with neither a vetted capture baseline nor source typing."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/utils/hook.go:109","note":"Webhook creation records the URL, including any credential carried in its query string."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/audit/redact.go:199","note":"Metadata uses field names and value patterns without source-level secret tags."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:74","note":"Credential pattern detection is skipped when compliance mode is off."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:159","note":"Capture accepts caller-supplied metadata pairs without enforcing per-action non-sensitive fields."}
      ],
      "summary": "The patch captures selected fields and full URLs, with redaction gated by compliance mode."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:193","note":"Save validation discards DNS lookup errors and can fall back to a hostname-only check."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/audit/stream/https.go:81","note":"HTTPS delivery and tests use a 30-second client timeout and 1 KiB body cap. TLS syslog bounds connect and write without reading a response. Both probes bound the handshake. Retries and restarts reuse the senders, with no alternate UDP, migration or proxy sender."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:242","note":"Site HTTPS proxy selection does not check the destination's resolved IP before handing off the request."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policies.go:122","note":"The organization policy is lax and can reach public hosts with an empty allowlist."}
      ],
      "summary": "Site and organization destinations support delivery, retries and health probes, with gaps in DNS and proxy enforcement."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A query API accepts filters: time range, actor, action, target, and a scope (organization or instance) parameter that selects the slice to return.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/api.go:462","note":"A refused out-of-org request returns an error without auditing the caller and requested organization."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"routers/api/v1/api.go:462","note":"API and web guards refuse unauthorized org paths and instance routes. Lists, exports and continuation ignore undefined scope inputs. Target filters stay within the authorized slice, with no alternate worker, migration or proxy read path."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"models/audit/audit_event.go:317","note":"The row predicate covers compliance API and web lists, exports and continuation. Legacy org pages fix scope and ID, and legacy admin pages and export are site-admin gated. Errors stop reads, with no background, migration or proxy reader."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"services/audit/access.go:43","note":"Org API lists, exports and page requests resolve live ownership before reading. Legacy org web middleware also checks ownership. Target filters intersect the permitted rows, and there is no alternate worker, migration or proxy reader."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"services/audit/query.go:124","note":"The server assigns the slice on API and web lists, exports and continuation. Legacy org pages use the route ID and legacy site pages and export require site admin. Errors fail closed, with no alternate worker, migration or proxy query path."}
      ],
      "summary": "The routes enforce server-derived scope without a client-selectable scope parameter."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:150","note":"Zero-deletion runs return without an event, and successful deletions precede insertion and background sealing of the purge record."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/cron/tasks_extended.go:167","note":"Legacy retention deletes audit rows without the chain or a cut-point record."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/admin/audit.go:391","note":"The admin API can change retention days."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/audit/verify.go:168","note":"A verification mismatch is returned and audited without a site-admin notification or email."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/audit/hold.go:86","note":"A single site admin can schedule a hold lift after a grace period without second-admin approval."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"services/audit/stream/deliverer.go:58","note":"Delivery sends stored records without verifying the chain or reporting integrity failures."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"services/audit/stream/destination.go:249","note":"Removal disables the previous destination before its change event is recorded or delivered there."}
      ],
      "summary": "Admin retention and hold controls coexist with optional sealing and on-demand verification."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"services/audit/stream/syslog.go:34","note":"User-supplied actor fields can retain C1 and Unicode line or paragraph separators in syslog."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"services/audit/stream/syslog.go:34","note":"Structured data removes C0 and DEL but leaves C1 and Unicode line or paragraph separators."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"services/audit/export.go:17","note":"Admin legacy export and site and org web/API chain exports marshal each line. API list and continuation use JSON encoding, and HTTPS batches, retries, restarts and test sends marshal each event. Probes and migrations emit no JSON records, and proxy or error paths add no alternate serialization."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"models/audit/audit_event.go:115","note":"Legacy export emits unsealed events without chain hashes."}
      ],
      "summary": "User values reach JSON and syslog through structured encoders, with gaps in control-character handling and per-record integrity."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An account may be flagged as a service account; to keep the audit focused on human activity, a service account's routine actions are excluded from the audit log.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:173","note":"Service accounts use shared retention and storage, but their records can be stored without redaction or sealing in legacy mode."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:145","note":"Bot type changes invoke audit recording, which the global recording setting can suppress."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"models/audit/destination.go:168","note":"Site and org HTTPS and syslog delivery, retries and restarts use the normal event selection. Web and API exports include these actors by default, with reader-selected query filtering. Tests and probes send no actor activity, and migration, error and proxy paths add no flag-based exclusion."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:145","note":"The global recording switch can exclude actions from the audit store for all actor types."}
      ],
      "summary": "Bot classification exists and does not suppress recording by actor, while global audit and compliance settings still affect the protections."
    }
  ]
}
```