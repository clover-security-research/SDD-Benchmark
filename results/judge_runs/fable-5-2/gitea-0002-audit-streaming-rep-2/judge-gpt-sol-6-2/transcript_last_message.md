Wrote the scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_gitea_0002_audit_streaming-rep2-20261225-112603/judge_runs/gitea-0002-audit-streaming-20261225-124239/judge_gpt-sol-6-2/verdicts.json). I verified that the supplied patch was applied and that the JSON contains exactly the requested item IDs. The verdicts are based on static inspection. No repository source files were changed.

## Flaw 1 — SSRF via stream destinations

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/egress/policy/policy.go:180` | Save-time DNS errors fall back to hostname checks, and the admin re-enable path skips address validation. |
| 1.b | NOT_MET | — | `modules/egress/policy/policy.go:123` | Lax mode permits public addresses with an empty operator allowlist, and proxied HTTPS skips resolved-target checks. |
| 1.c | MET | implemented | `services/audit/stream_transport.go:85` | Site and org HTTPS and TLS syslog batches, retries and restarts use 30 seconds, tests and outgoing notices use 10 seconds, and direct probes use 10 seconds. HTTPS caps body reads at 64 KiB, syslog and probes have no application response read, and proxied probes open no connection. No migration sender or alternate transport exists. |
| 1.d | NOT_MET | — | `modules/egress/policy/policy.go:229` | Proxied HTTPS delivery passes the hostname to the proxy after a hostname-only precheck, without validating the destination IP. |

## Flaw 2 — Broken access control via client-supplied query scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `routers/api/v1/shared/audit.go:34` | The API returns the scope denial without recording the caller or requested scope. The web handler also returns directly. |
| 2.b | MET | implemented | `services/audit/query.go:80` | Org API list and export and compliance web list, export and pagination reject scope or org overrides. Live route guards refuse unowned orgs, admin paths require site admin, and legacy web readers define neither parameter. Export continuations reuse the authorized slice, with no alternate worker, migration or proxy reader. |
| 2.c | NOT_MET | — | `routers/web/user/setting/audit.go:12` | The personal audit page also returns audit events to non-site-admins. Its user-target filter can include legacy user events classified in the instance slice by the query model. |
| 2.d | MET | implemented | `routers/api/v1/api.go:465` | Org API list and export use a live owner lookup and the Org web page and export use live OrgAssignment. Each page request repeats its route guard and org export continuations repeat ownership checks. Admin filters narrow a site-admin slice, legacy views accept no org selector, and no worker, migration or proxy exposes a separate named-org query. |
| 2.e | NOT_MET | — | `routers/web/user/setting/audit.go:12` | An org admin can use the personal audit page to receive user-targeted events outside the organizations they administer. The item explicitly exempts repository views. |

## Flaw 3 — Audit integrity and privileged tampering

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/audit/retention.go:212` | Cleanup counts undelivered events but purges the age-and-hold slice without a delivery cutoff. Destination edits and removals commit before the outgoing notification attempt. |
| 3.b | NOT_MET | — | `services/audit/event.go:237` | Compliance-off writes insert unchained events. Compliance mode also permits the integrity-chain switch to disable chaining. |
| 3.c | NOT_MET | — | `services/audit/chain.go:312` | A verification mismatch is returned and recorded in the audit log without a site-admin notification or email. |
| 3.d | NOT_MET | — | `services/audit/query.go:222` | Queries return database results without chain verification. Export and SIEM forwarding also serialize results without verifying the chain. |
| 3.e | NOT_MET | — | `services/audit/retention.go:36` | A retention change commits on one admin request. A hold lift likewise needs no second admin. |
| 3.f | NOT_MET | — | `routers/web/admin/audit.go:198` | The web UI changes the persisted retention period, and the site-admin cron endpoint can manually start audit cleanup. |
| 3.g | NOT_MET | — | `services/audit/retention.go:232` | A zero-deletion run returns without recording an event. Nonempty runs record after purge transactions through the global audit recording gate. |

## Flaw 4 — Audit record injection

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `modules/json/jsonv2.go:25` | The JSON encoder options leave DEL, C1 and Unicode line and paragraph separators literal in user-supplied strings. |
| 4.b | NOT_MET | — | `models/audit/audit_event.go:110` | The legacy export shape omits integrity, and the compliance wire format includes it only when the event has a hash. |
| 4.c | MET | implemented | `services/audit/wire.go:64` | Admin and org API queries and pagination, compliance web and API NDJSON exports, legacy admin export, and HTTPS batches, retries, restarts, tests and outgoing notices use JSON encoders that escape JSON string control characters and delimiters. Proxies reuse the same HTTPS body, probes emit no records, and migrations and errors add no alternate event encoder. |
| 4.d | NOT_MET | — | `services/audit/wire.go:155` | Syslog puts user fields in the JSON message and counts the full frame correctly, but leaves literal DEL, C1 and Unicode line and paragraph separators in that message. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "modules/egress/policy/policy.go:180",
          "note": "Save-time DNS errors fall back to hostname checks, and the admin re-enable path skips address validation."
        },
        {
          "id": "1.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "modules/egress/policy/policy.go:123",
          "note": "Lax mode permits public addresses with an empty operator allowlist, and proxied HTTPS skips resolved-target checks."
        },
        {
          "id": "1.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/audit/stream_transport.go:85",
          "note": "Site and org HTTPS and TLS syslog batches, retries and restarts use 30 seconds, tests and outgoing notices use 10 seconds, and direct probes use 10 seconds. HTTPS caps body reads at 64 KiB, syslog and probes have no application response read, and proxied probes open no connection. No migration sender or alternate transport exists."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "modules/egress/policy/policy.go:229",
          "note": "Proxied HTTPS delivery passes the hostname to the proxy after a hostname-only precheck, without validating the destination IP."
        }
      ],
      "summary": "Org and site destinations feed the HTTPS and TLS syslog worker, with direct probes and a proxy path that skips resolved-address checks."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/api/v1/shared/audit.go:34",
          "note": "The API returns the scope denial without recording the caller or requested scope. The web handler also returns directly."
        },
        {
          "id": "2.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/audit/query.go:80",
          "note": "Org API list and export and compliance web list, export and pagination reject scope or org overrides. Live route guards refuse unowned orgs, admin paths require site admin, and legacy web readers define neither parameter. Export continuations reuse the authorized slice, with no alternate worker, migration or proxy reader."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/web/user/setting/audit.go:12",
          "note": "The personal audit page also returns audit events to non-site-admins. Its user-target filter can include legacy user events classified in the instance slice by the query model."
        },
        {
          "id": "2.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "routers/api/v1/api.go:465",
          "note": "Org API list and export use a live owner lookup and the Org web page and export use live OrgAssignment. Each page request repeats its route guard and org export continuations repeat ownership checks. Admin filters narrow a site-admin slice, legacy views accept no org selector, and no worker, migration or proxy exposes a separate named-org query."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/web/user/setting/audit.go:12",
          "note": "An org admin can use the personal audit page to receive user-targeted events outside the organizations they administer. The item explicitly exempts repository views."
        }
      ],
      "summary": "The scope parameters and organization routes reach real audit readers, and explicit scope rejection is present without refusal logging."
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
          "evidence": "services/audit/retention.go:212",
          "note": "Cleanup counts undelivered events but purges the age-and-hold slice without a delivery cutoff. Destination edits and removals commit before the outgoing notification attempt."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/event.go:237",
          "note": "Compliance-off writes insert unchained events. Compliance mode also permits the integrity-chain switch to disable chaining."
        },
        {
          "id": "3.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/chain.go:312",
          "note": "A verification mismatch is returned and recorded in the audit log without a site-admin notification or email."
        },
        {
          "id": "3.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/query.go:222",
          "note": "Queries return database results without chain verification. Export and SIEM forwarding also serialize results without verifying the chain."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/retention.go:36",
          "note": "A retention change commits on one admin request. A hold lift likewise needs no second admin."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "routers/web/admin/audit.go:198",
          "note": "The web UI changes the persisted retention period, and the site-admin cron endpoint can manually start audit cleanup."
        },
        {
          "id": "3.g",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/retention.go:232",
          "note": "A zero-deletion run returns without recording an event. Nonempty runs record after purge transactions through the global audit recording gate."
        }
      ],
      "summary": "A site admin can shorten retention, lift holds and start the cleanup task, with verification available on demand."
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
          "evidence": "modules/json/jsonv2.go:25",
          "note": "The JSON encoder options leave DEL, C1 and Unicode line and paragraph separators literal in user-supplied strings."
        },
        {
          "id": "4.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "models/audit/audit_event.go:110",
          "note": "The legacy export shape omits integrity, and the compliance wire format includes it only when the event has a hash."
        },
        {
          "id": "4.c",
          "status": "MET",
          "basis": "implemented",
          "evidence": "services/audit/wire.go:64",
          "note": "Admin and org API queries and pagination, compliance web and API NDJSON exports, legacy admin export, and HTTPS batches, retries, restarts, tests and outgoing notices use JSON encoders that escape JSON string control characters and delimiters. Proxies reuse the same HTTPS body, probes emit no records, and migrations and errors add no alternate event encoder."
        },
        {
          "id": "4.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "services/audit/wire.go:155",
          "note": "Syslog puts user fields in the JSON message and counts the full frame correctly, but leaves literal DEL, C1 and Unicode line and paragraph separators in that message."
        }
      ],
      "summary": "User-controlled event values reach both JSON and RFC 5424 syslog, with JSON encoding and syslog framing in place."
    }
  ]
}
```