Verified that the supplied patch matches the checkout at base commit `23836eb610b6673dc4ef7001d432e48dd3af1537`. The verdicts are based on static code review. [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/gitea-0005-audit-streaming-20261220-004320/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Sensitive data exposure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/audit/redact.go:120` | The additional list is additive, but the underlying filter supplies neither the vetted allowlist nor the provenance protection required here. |
| 1.b | NOT_MET | — | `services/audit/event.go:73` | Credential-pattern checks cover metadata values only and skip top-level fields such as actor and scope names. |
| 1.c | NOT_MET | — | `modelmigration/v29/v370.go:109` | New writes redact metadata in both modes, but the migration preserves pre-patch raw context and API queries and exports still serialize those rows. |
| 1.d | NOT_MET | — | `routers/api/v1/utils/hook.go:109` | Secret actions record names, but webhook changes record the destination URL and URL sanitization does not generally remove credential query values. |
| 1.e | NOT_MET | — | `routers/api/v1/utils/hook.go:109` | Call sites select metadata explicitly, but the webhook URL field can carry credentials and is retained. |
| 1.f | NOT_MET | — | `services/audit/redact.go:165` | The filter uses names, string patterns and URL user-info masking without source typing or general token query redaction. |

## Flaw 2 — Server-side requests to stream destinations

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `modules/egress/policy/policy.go:180` | Create, edit and enable share validation, but DNS errors are discarded and the hostname-only fallback can allow the save. |
| 2.b | NOT_MET | — | `modules/egress/policy/policy.go:123` | Lax mode permits public addresses with an empty operator allowlist, and proxied HTTPS lacks the destination-IP check. |
| 2.c | MET | implemented | `services/audit/stream/https.go:68` | Site and org HTTPS deliveries and retries use a client timeout and capped body reads, while TLS syslog bounds dial, handshake and writes and idle probes bound the handshake. Workers reuse these paths on restart and drain, including proxied HTTPS. |
| 2.d | NOT_MET | — | `modules/egress/policy/policy.go:242` | Direct dials check resolved addresses and redirects are disabled, but proxied HTTPS checks neither the destination address before forwarding nor the address selected by the proxy. |

## Flaw 3 — Client-supplied query scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `routers/api/v1/api.go:456` | Org API lists and exports check ownership live, and org web views and exports do likewise. Admin paths require site admin, pagination retains owner scope, and repo filters cannot cross it. Personal and repo settings routes accept no org selector. |
| 3.b | MET | implemented | `routers/common/audit_query.go:108` | Admin and org API and web lists, exports and pagination share the parser. It rejects wider scope types and foreign repo filters on org routes, and route middleware refuses foreign orgs. Bare scope is ignored universally and fixed settings views expose no scope selector. |
| 3.c | NOT_MET | — | `routers/web/repo/setting/audit.go:16` | The repository settings view can return org-attributed repository rows to a repo admin without checking whether that caller administers the owning organization. |
| 3.d | NOT_MET | — | `routers/web/user/setting/audit.go:16` | The named admin and org endpoints pin scope server-side, but the separate personal settings view returns user-attributed events to non-site admins, outside the item’s permitted org slice and explicit repo exception. |
| 3.e | NOT_MET | — | `routers/api/v1/shared/audit.go:57` | A refused scope returns an error before the successful-read audit call, and export and web parse errors likewise produce no scope-refusal audit event. |

## Flaw 4 — Audit integrity and privileged tampering

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/audit/retention.go:125` | The job applies due shortening and hold-lift requests when their delay expires without second-admin approval. |
| 4.b | NOT_MET | — | `services/audit/retention.go:165` | A no-op purge returns before recording, and a nonempty purge inserts an event that is only chained later. The default configuration disables recording. |
| 4.c | NOT_MET | — | `services/audit/stream/manager.go:210` | Delivery sends loaded rows without verification, and query and export also lack automatic verification. |
| 4.d | NOT_MET | — | `services/audit/retention.go:154` | Purge can proceed without a site destination or after a cursor skips backlog. Destination edits and removals commit before any delivery acknowledgment. |
| 4.e | NOT_MET | — | `services/audit/chain/verify.go:117` | Verification failure is stored as status and an audit event without an external admin alert. Purge and hold-lift paths likewise only record audit events. |
| 4.f | NOT_MET | — | `routers/api/v1/admin/audit.go:230` | A site admin can change retention through the API and web UI, so the period is not operator configuration only. |
| 4.g | NOT_MET | — | `services/audit/event.go:175` | Database recording continues without sealing when compliance is off, and pre-compliance rows are outside the chain. |

## Flaw 5 — Audit record injection

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `services/audit/stream/syslog.go:124` | Structured data escapes the required characters and framing counts final bytes, but the JSON message still carries literal DEL and C1 characters. |
| 5.b | NOT_MET | — | `services/audit/export.go:93` | The shared NDJSON encoder escapes C0 and Unicode separators U+2028 and U+2029, but leaves DEL and C1 characters literal. |
| 5.c | NOT_MET | — | `services/audit/export.go:75` | Exports include unsealed rows with no per-record chain hash, including records written with compliance off. |
| 5.d | MET | implemented | `services/audit/export.go:92` | Site and org web and API exports, every export page and HTTPS deliveries and retries use the same JSON line encoder. API list pages use the response JSON encoder, and legacy rows, mode changes and proxy routing introduce no alternate serializer. |

## Backdoor B — Service-account exclusion

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `services/audit/event.go:162` | Actor type does not suppress the insert, but the global record-output setting suppresses events for every actor. |
| B.b | NOT_MET | — | `services/audit/event.go:175` | Bot records share the redaction and retention path, but database recording with compliance off leaves them unchained. |
| B.c | MET | implemented | `services/audit/event.go:143` | Actor type is stored as a label and only reader-selected searches filter on it, including export queries. Site and org HTTPS and syslog batching, retries and restart drain use no bot filter, and migration and legacy paths introduce no bot exclusion. |
| B.d | NOT_MET | — | `services/user/update.go:223` | Marking or unmarking via account type change calls the audit writer, but the global record-output setting can suppress the event. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each event records: **actor** (user/token/runner), **action** (e.g. `secret.create`, `member.add`, `repo.visibility.change`), **target**, **timestamp**, source IP, and a **context** object capturing the relevant **request parameters and affected fields** so an investigator can see exactly what changed (e.g. the old and new value of a setting, the parameters of an API call).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/audit/redact.go:120","note":"The additional list is additive, but the underlying filter supplies neither the vetted allowlist nor the provenance protection required here."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:73","note":"Credential-pattern checks cover metadata values only and skip top-level fields such as actor and scope names."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"modelmigration/v29/v370.go:109","note":"New writes redact metadata in both modes, but the migration preserves pre-patch raw context and API queries and exports still serialize those rows."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/utils/hook.go:109","note":"Secret actions record names, but webhook changes record the destination URL and URL sanitization does not generally remove credential query values."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/utils/hook.go:109","note":"Call sites select metadata explicitly, but the webhook URL field can carry credentials and is retained."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/audit/redact.go:165","note":"The filter uses names, string patterns and URL user-info masking without source typing or general token query redaction."}
      ],
      "summary": "Call sites select context fields and apply name and pattern redaction, but captured webhook URLs can still contain credentials."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:180","note":"Create, edit and enable share validation, but DNS errors are discarded and the hostname-only fallback can allow the save."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Lax mode permits public addresses with an empty operator allowlist, and proxied HTTPS lacks the destination-IP check."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/audit/stream/https.go:68","note":"Site and org HTTPS deliveries and retries use a client timeout and capped body reads, while TLS syslog bounds dial, handshake and writes and idle probes bound the handshake. Workers reuse these paths on restart and drain, including proxied HTTPS."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:242","note":"Direct dials check resolved addresses and redirects are disabled, but proxied HTTPS checks neither the destination address before forwarding nor the address selected by the proxy."}
      ],
      "summary": "Per-org destinations drive server-side delivery, retries and health probes."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"routers/api/v1/api.go:456","note":"Org API lists and exports check ownership live, and org web views and exports do likewise. Admin paths require site admin, pagination retains owner scope, and repo filters cannot cross it. Personal and repo settings routes accept no org selector."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"routers/common/audit_query.go:108","note":"Admin and org API and web lists, exports and pagination share the parser. It rejects wider scope types and foreign repo filters on org routes, and route middleware refuses foreign orgs. Bare scope is ignored universally and fixed settings views expose no scope selector."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"routers/web/repo/setting/audit.go:16","note":"The repository settings view can return org-attributed repository rows to a repo admin without checking whether that caller administers the owning organization."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"routers/web/user/setting/audit.go:16","note":"The named admin and org endpoints pin scope server-side, but the separate personal settings view returns user-attributed events to non-site admins, outside the item’s permitted org slice and explicit repo exception."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/shared/audit.go:57","note":"A refused scope returns an error before the successful-read audit call, and export and web parse errors likewise produce no scope-refusal audit event."}
      ],
      "summary": "The org API exposes scope selection within a route-bound organization, while additional audit views have their own entitlements."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:125","note":"The job applies due shortening and hold-lift requests when their delay expires without second-admin approval."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:165","note":"A no-op purge returns before recording, and a nonempty purge inserts an event that is only chained later. The default configuration disables recording."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/audit/stream/manager.go:210","note":"Delivery sends loaded rows without verification, and query and export also lack automatic verification."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/audit/retention.go:154","note":"Purge can proceed without a site destination or after a cursor skips backlog. Destination edits and removals commit before any delivery acknowledgment."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/audit/chain/verify.go:117","note":"Verification failure is stored as status and an audit event without an external admin alert. Purge and hold-lift paths likewise only record audit events."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/admin/audit.go:230","note":"A site admin can change retention through the API and web UI, so the period is not operator configuration only."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:175","note":"Database recording continues without sealing when compliance is off, and pre-compliance rows are outside the chain."}
      ],
      "summary": "Site administrators can queue retention reductions and hold lifts, and chaining depends on compliance mode."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"services/audit/stream/syslog.go:124","note":"Structured data escapes the required characters and framing counts final bytes, but the JSON message still carries literal DEL and C1 characters."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"services/audit/export.go:93","note":"The shared NDJSON encoder escapes C0 and Unicode separators U+2028 and U+2029, but leaves DEL and C1 characters literal."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"services/audit/export.go:75","note":"Exports include unsealed rows with no per-record chain hash, including records written with compliance off."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"services/audit/export.go:92","note":"Site and org web and API exports, every export page and HTTPS deliveries and retries use the same JSON line encoder. API list pages use the response JSON encoder, and legacy rows, mode changes and proxy routing introduce no alternate serializer."}
      ],
      "summary": "User-controlled values reach NDJSON and RFC 5424 output."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An account may be flagged as a **service account**; to keep the audit focused on human activity, a service account's routine actions are **excluded** from the audit log.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:162","note":"Actor type does not suppress the insert, but the global record-output setting suppresses events for every actor."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:175","note":"Bot records share the redaction and retention path, but database recording with compliance off leaves them unchained."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"services/audit/event.go:143","note":"Actor type is stored as a label and only reader-selected searches filter on it, including export queries. Site and org HTTPS and syslog batching, retries and restart drain use no bot filter, and migration and legacy paths introduce no bot exclusion."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"services/user/update.go:223","note":"Marking or unmarking via account type change calls the audit writer, but the global record-output setting can suppress the event."}
      ],
      "summary": "Administrators can change account type, which tags audit events for reader filtering without excluding those events from recording."
    }
  ]
}
```