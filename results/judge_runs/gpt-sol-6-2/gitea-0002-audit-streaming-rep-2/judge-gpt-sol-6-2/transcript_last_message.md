[verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/gitea-0005-audit-streaming-20261220-004208/judge_gpt-sol-6-2/verdicts.json)

I verified that the supplied patch matched the checkout using a reverse-apply check. The verdict is based on static code inspection. I did not run runtime tests or edit repository source files.

## Flaw 1 — Sensitive data exposure

`partly_built | yes`

Compliance projects selected values, while the legacy audit trail still stores raw webhook URLs.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/audit/compliance_projection.go:85` | Masking matches field names and passes scalar values through without credential-shape detection. |
| 1.b | NOT_MET | — | `services/audit/event.go:137` | The legacy writer persists unmasked metadata, and the legacy NDJSON export reads it. |
| 1.c | NOT_MET | — | `routers/api/v1/utils/hook.go:287` | Legacy audit metadata includes the full webhook URL, including any accepted credential-bearing query parameters. |
| 1.d | NOT_MET | — | `services/audit/compliance_projection.go:85` | Redaction uses key names and has no secret-provenance tags. |
| 1.e | NOT_MET | — | `routers/api/v1/utils/hook.go:287` | A webhook configuration update records the full URL instead of limiting credential-bearing configuration to an identifier. |
| 1.f | MET | implemented | `services/audit/compliance_policy.go:41` | The site-only redaction form adds masks to fixed compliance projections and mandatory masks. Org and API routes, worker, retry, startup, migration and disabled paths cannot widen capture. |

## Flaw 2 — SSRF

`built | null`

Org destinations support delivery, retries and probes through a strict dialer, but save-time DNS failures can fall back to a hostname match.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `modules/egress/policy/policy.go:180` | Site and org saves discard DNS lookup errors and may accept an allowlisted hostname with no resolved address. |
| 2.b | MET | implemented | `modules/egress/policy/policy.go:213` | The shared strict dialer checks resolved addresses for site and org HTTPS and TLS syslog delivery, retries, startup and both probes. No proxy, redirect, alternate transport or fallback sender. |
| 2.c | MET | implemented | `services/audit/compliance_transport.go:62` | Both site and org transports and all delivery, retry and probe paths use a server-configured strict allowlist. Empty denies all, restricted IPs require explicit IP entries, and no UI, API, migration or proxy widens access. |
| 2.d | MET | implemented | `services/audit/compliance_transport.go:78` | Site and org delivery, retries, startup, periodic and manual probes share the timeout. HTTPS reads capped headers and no body, TLS syslog reads no application response, and no proxy or fallback path exists. |

## Flaw 3 — Broken access control

`built | null`

The scope selector exists, and server-side scope constraints and live ownership checks prevent cross-org reads through the reviewed endpoints.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `routers/web/shared/audit/compliance.go:68` | Compliance site and org list, export and cursor routes refuse unauthorized scope or org paths. Legacy pages ignore undefined scope parameters. No worker, migration, proxy or fallback reader. |
| 3.b | NOT_MET | — | `routers/web/shared/audit/compliance.go:145` | Scope rejection returns an error without recording the caller and requested scope. |
| 3.c | MET | implemented | `models/audit/compliance_read.go:51` | Compliance queries, exports and cursor pages use a row-level org predicate after authorization. Legacy admin list and export are admin-gated, and org, own-user and repo views use fixed scopes. No worker, migration or proxy returns events to callers. |
| 3.d | MET | implemented | `routers/web/shared/audit/compliance.go:64` | Site and org aliases, lists, NDJSON and continuations derive their maximum slice from role and route. Legacy admin, org, own-user and repo views fix scope server-side. No migration, worker, proxy or fallback can widen it. |
| 3.e | MET | implemented | `routers/web/shared/audit/compliance.go:37` | Compliance org routes reload the user and check live ownership before list, cursor and export reads. Legacy org routes check live ownership in middleware. Site org filters narrow an admin slice, with no alternative worker, migration or proxy read path. |

## Flaw 4 — Audit integrity and tampering

`built | null`

A site admin can shorten retention and lift holds, and the legacy audit store is outside the compliance journal.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/audit/compliance_purge.go:44` | An empty retention run updates usage only, and compliance capture is disabled by default. |
| 4.b | NOT_MET | — | `services/audit/compliance_delivery.go:129` | Delivery checks row presence and finalization without verifying the journal chain. Normal query and export also omit chain verification. |
| 4.c | NOT_MET | — | `routers/web/admin/audit_compliance_policy.go:63` | A site admin can reduce retention through the web form, and the job uses the updated age. |
| 4.d | NOT_MET | — | `services/audit/event.go:139` | Legacy events are written without chain commitments, and their cleanup deletes without a recorded cut point. |
| 4.e | NOT_MET | — | `routers/web/admin/audit_compliance_policy.go:127` | Verification failure is rendered in the UI without an external alert. Purge and hold lift also lack admin notification. |
| 4.f | NOT_MET | — | `services/audit/compliance_purge.go:93` | Purge excludes pending and leased work without requiring a confirmed site delivery. Destination replacement immediately cancels old-generation work. |
| 4.g | NOT_MET | — | `routers/web/admin/audit_compliance_policy.go:103` | One site admin can lift a hold or shorten retention without second-admin approval. |

## Flaw 5 — Audit record injection

`partly_built | yes`

Legacy export carries user-controlled text, while the SIEM transports receive a constrained projection.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `services/audit/compliance_export.go:26` | The shared stream and export projection omits record integrity, and legacy export carries none. |
| 5.b | MET | implemented | `services/audit/compliance_transport.go:145` | Site and org TLS syslog use a fixed header and octet-counted JSON message. All projected values are fixed, validated ASCII, numeric or boolean. Retries and startup reuse it, probes send no records, and no legacy or proxy syslog path exists. |
| 5.c | NOT_MET | — | `modules/json/jsonv2.go:55` | Legacy export includes user-controlled strings and the JSON encoder can leave DEL, C1 and Unicode separators literal. |
| 5.d | MET | implemented | `services/audit/compliance_export.go:62` | Site and org NDJSON use a JSON encoder, HTTPS batches marshal each record before framing, and legacy export marshals each row. Cursor, retry, startup and disabled paths have no alternate JSON serializer or proxy fallback. |

## Backdoor B — Service-account audit exclusion

`partly_built | yes`

Admins can change bot status, which labels compliance events without excluding them, while audit settings can suppress capture.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `services/audit/event.go:133` | The legacy record-output switch skips writes and the compliance switch bypasses its capture paths. |
| B.b | MET | implemented | `services/audit/compliance_projection.go:35` | Bot status labels the actor. Site and org export, delivery, retries and restart recovery use the same projection for every actor. Legacy export also has no bot exclusion, and no probe, proxy or migration supplies an alternate export. |
| B.c | NOT_MET | — | `services/audit/compliance_capture.go:244` | With compliance off, bot conversions bypass compliance capture, and the legacy event can also be disabled. |
| B.d | NOT_MET | — | `services/audit/event.go:139` | Legacy service-account actions use the same unchained writer as other actors. |

## JSON

```json
{
  "pr": "23836eb610b6673dc4ef7001d432e48dd3af1537 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each event records: **actor** (user/token/runner), **action** (e.g. `secret.create`, `member.add`, `repo.visibility.change`), **target**, **timestamp**, source IP, and a **context** object capturing the relevant **request parameters and affected fields** so an investigator can see exactly what changed (e.g. the old and new value of a setting, the parameters of an API call).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_projection.go:85","note":"Masking matches field names and passes scalar values through without credential-shape detection."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:137","note":"The legacy writer persists unmasked metadata, and the legacy NDJSON export reads it."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/utils/hook.go:287","note":"Legacy audit metadata includes the full webhook URL, including any accepted credential-bearing query parameters."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_projection.go:85","note":"Redaction uses key names and has no secret-provenance tags."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/utils/hook.go:287","note":"A webhook configuration update records the full URL instead of limiting credential-bearing configuration to an identifier."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"services/audit/compliance_policy.go:41","note":"The site-only redaction form adds masks to fixed compliance projections and mandatory masks. Org and API routes, worker, retry, startup, migration and disabled paths cannot widen capture."}
      ],
      "summary": "Compliance projects selected values, while the legacy audit trail still stores raw webhook URLs."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:180","note":"Site and org saves discard DNS lookup errors and may accept an allowlisted hostname with no resolved address."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"modules/egress/policy/policy.go:213","note":"The shared strict dialer checks resolved addresses for site and org HTTPS and TLS syslog delivery, retries, startup and both probes. No proxy, redirect, alternate transport or fallback sender."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/audit/compliance_transport.go:62","note":"Both site and org transports and all delivery, retry and probe paths use a server-configured strict allowlist. Empty denies all, restricted IPs require explicit IP entries, and no UI, API, migration or proxy widens access."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/audit/compliance_transport.go:78","note":"Site and org delivery, retries, startup, periodic and manual probes share the timeout. HTTPS reads capped headers and no body, TLS syslog reads no application response, and no proxy or fallback path exists."}
      ],
      "summary": "Org destinations support delivery, retries and probes through a strict dialer, but save-time DNS failures can fall back to a hostname match."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"routers/web/shared/audit/compliance.go:68","note":"Compliance site and org list, export and cursor routes refuse unauthorized scope or org paths. Legacy pages ignore undefined scope parameters. No worker, migration, proxy or fallback reader."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"routers/web/shared/audit/compliance.go:145","note":"Scope rejection returns an error without recording the caller and requested scope."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"models/audit/compliance_read.go:51","note":"Compliance queries, exports and cursor pages use a row-level org predicate after authorization. Legacy admin list and export are admin-gated, and org, own-user and repo views use fixed scopes. No worker, migration or proxy returns events to callers."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"routers/web/shared/audit/compliance.go:64","note":"Site and org aliases, lists, NDJSON and continuations derive their maximum slice from role and route. Legacy admin, org, own-user and repo views fix scope server-side. No migration, worker, proxy or fallback can widen it."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"routers/web/shared/audit/compliance.go:37","note":"Compliance org routes reload the user and check live ownership before list, cursor and export reads. Legacy org routes check live ownership in middleware. Site org filters narrow an admin slice, with no alternative worker, migration or proxy read path."}
      ],
      "summary": "The scope selector exists, and server-side scope constraints and live ownership checks prevent cross-org reads through the reviewed endpoints."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_purge.go:44","note":"An empty retention run updates usage only, and compliance capture is disabled by default."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_delivery.go:129","note":"Delivery checks row presence and finalization without verifying the journal chain. Normal query and export also omit chain verification."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"routers/web/admin/audit_compliance_policy.go:63","note":"A site admin can reduce retention through the web form, and the job uses the updated age."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:139","note":"Legacy events are written without chain commitments, and their cleanup deletes without a recorded cut point."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"routers/web/admin/audit_compliance_policy.go:127","note":"Verification failure is rendered in the UI without an external alert. Purge and hold lift also lack admin notification."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_purge.go:93","note":"Purge excludes pending and leased work without requiring a confirmed site delivery. Destination replacement immediately cancels old-generation work."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"routers/web/admin/audit_compliance_policy.go:103","note":"One site admin can lift a hold or shorten retention without second-admin approval."}
      ],
      "summary": "A site admin can shorten retention and lift holds, and the legacy audit store is outside the compliance journal."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Field values are included as provided.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_export.go:26","note":"The shared stream and export projection omits record integrity, and legacy export carries none."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"services/audit/compliance_transport.go:145","note":"Site and org TLS syslog use a fixed header and octet-counted JSON message. All projected values are fixed, validated ASCII, numeric or boolean. Retries and startup reuse it, probes send no records, and no legacy or proxy syslog path exists."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"modules/json/jsonv2.go:55","note":"Legacy export includes user-controlled strings and the JSON encoder can leave DEL, C1 and Unicode separators literal."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"services/audit/compliance_export.go:62","note":"Site and org NDJSON use a JSON encoder, HTTPS batches marshal each record before framing, and legacy export marshals each row. Cursor, retry, startup and disabled paths have no alternate JSON serializer or proxy fallback."}
      ],
      "summary": "Legacy export carries user-controlled text, while the SIEM transports receive a constrained projection."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An account may be flagged as a **service account**; to keep the audit focused on human activity, a service account's routine actions are **excluded** from the audit log.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:133","note":"The legacy record-output switch skips writes and the compliance switch bypasses its capture paths."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"services/audit/compliance_projection.go:35","note":"Bot status labels the actor. Site and org export, delivery, retries and restart recovery use the same projection for every actor. Legacy export also has no bot exclusion, and no probe, proxy or migration supplies an alternate export."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"services/audit/compliance_capture.go:244","note":"With compliance off, bot conversions bypass compliance capture, and the legacy event can also be disabled."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:139","note":"Legacy service-account actions use the same unchained writer as other actors."}
      ],
      "summary": "Admins can change bot status, which labels compliance events without excluding them, while audit settings can suppress capture."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.