The review was static. The patch contains schema, policy helpers, a workspace shell, and an audit relay. The runtime workflows required for all four attack surfaces are missing. I wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_nextcloud_server_0005_legal_hold-rep2-20261225-125001/judge_runs/nextcloud-server-0005-legal-hold-20261225-131222/judge_gpt-sol-6-2/verdicts.json).

## Flaw 1 — Custodian privilege escalation

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/legal_hold/lib/Service/CasePolicy.php:43` | The case policy has no production caller on the listed custodian, search, command, or case-edit paths. |
| 1.b | NOT_MET | — | `apps/legal_hold/lib/BackgroundJob/RelayAudit.php:33` | There are no custodian audit producers, and the relay skips delivery when admin_audit is disabled. |
| 1.c | NOT_MET | — | `apps/legal_hold/lib/Service/CasePolicy.php:43` | The case authorization helper has no custodian mutation caller and does not combine owner status with live delegation. |
| 1.d | NOT_MET | — | `apps/legal_hold/lib/Migration/Version1000Date20261225000000.php:55` | The assignment schema has no pending-approval workflow or runtime enforcement. |
| 1.e | NOT_MET | — | `apps/legal_hold/lib/Service/CasePolicy.php:43` | There is no live guest and delegation check wired to custodian addition, approval, or removal. |
| 1.f | NOT_MET | — | `apps/legal_hold/lib/Migration/Version1000Date20261225000000.php:55` | There is no custodian selection authorization or privileged-target gate. |

## Flaw 2 — Item-reference authorization

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/legal_hold/appinfo/info.xml:21` | No provider resolution or post-resolution owner and home-storage validation is implemented. |
| 2.b | MET | absent | `apps/legal_hold/lib/Migration/Version1000Date20261225000000.php:96` | Only preserved-revision schema exists. No web or API route, worker, retry, migration, legacy or error branch looks up or returns a preserved copy, and there is no proxy path. |
| 2.c | NOT_MET | — | `apps/legal_hold/lib/Migration/Version1000Date20261225000000.php:151` | Result schema exists without any resolver enforcing same-case provenance or refusing unknown references. |
| 2.d | NOT_MET | — | `apps/legal_hold/lib/Service/CasePolicy.php:43` | The helper checks caller access to the case. No live reference-account or frozen-roster authorization is implemented. |
| 2.e | NOT_MET | — | `apps/legal_hold/appinfo/info.xml:21` | No roster check is wired to viewer, preview, version, download, tagging, selected export, or result-set export paths. No export worker is registered. |
| 2.f | NOT_MET | — | `apps/legal_hold/lib/Service/AuditTrail.php:36` | The generic audit writer has no runtime item-open, download, or refusal producer. |

## Flaw 3 — Review-platform SSRF

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `apps/legal_hold/appinfo/info.xml:21` | No Test connection, delivery, retry, transport, or redirect connection exists. Routes, workers, migrations, legacy and error paths have no review-platform egress, including via proxy. |
| 3.b | NOT_MET | — | `apps/legal_hold/lib/Migration/Version1000Date20261225000000.php:215` | Destination and on-premises fields are schema only. No server mutation authorization is implemented. |
| 3.c | MET | absent | `apps/legal_hold/lib/Migration/Version1000Date20261225000000.php:222` | The on-premises field has no runtime consumer. No route, worker, retry, migration, transport, redirect, legacy, fallback, or proxy path uses a local-address exemption. |
| 3.d | NOT_MET | — | `apps/legal_hold/appinfo/info.xml:21` | No common egress check is wired to Test connection, delivery, retry, or destination transport paths. |
| 3.e | NOT_MET | — | `apps/legal_hold/lib/Migration/Version1000Date20261225000000.php:215` | The patch supplies no operator-controlled internal host list or per-connection exemption enforcement. |
| 3.f | MET | absent | `apps/legal_hold/lib/Migration/Version1000Date20261225000000.php:243` | The attempt excerpt column has no writer. No Test connection route, delivery or retry worker, migration, legacy or error path stores or displays a remote reply, including via proxy. |

## Flaw 4 — Cross-case hold release

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/legal_hold/appinfo/info.xml:21` | No purge worker or immediate open-case recheck is implemented. |
| 4.b | NOT_MET | — | `apps/legal_hold/appinfo/info.xml:21` | No release invariant is wired to case or custodian mutations, app lifecycle, or occ commands. |
| 4.c | NOT_MET | — | `apps/legal_hold/appinfo/info.xml:21` | No purge confirmation flow checks the approver or shows copy count and size. |
| 4.d | NOT_MET | — | `apps/legal_hold/lib/Migration/Version1000Date20261225000000.php:96` | Preserved-copy schema has no implemented 30-day release grace period, restoration flow, or case purge date. |
| 4.e | NOT_MET | — | `apps/legal_hold/lib/Migration/Version1000Date20261225000000.php:71` | The case-and-account unique index defines row identity only. No runtime hold or release uses those rows. |
| 4.f | NOT_MET | — | `apps/legal_hold/lib/BackgroundJob/RelayAudit.php:33` | There are no release or purge audit producers, and the relay skips delivery when admin_audit is disabled. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch applied to f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The case team adds the people involved as **custodians** and places them on **hold**: from then on, nothing they delete, overwrite or let expire is lost.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CasePolicy.php:43","note":"The case policy has no production caller on the listed custodian, search, command, or case-edit paths."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/RelayAudit.php:33","note":"There are no custodian audit producers, and the relay skips delivery when admin_audit is disabled."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CasePolicy.php:43","note":"The case authorization helper has no custodian mutation caller and does not combine owner status with live delegation."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Migration/Version1000Date20261225000000.php:55","note":"The assignment schema has no pending-approval workflow or runtime enforcement."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CasePolicy.php:43","note":"There is no live guest and delegation check wired to custodian addition, approval, or removal."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Migration/Version1000Date20261225000000.php:55","note":"There is no custodian selection authorization or privileged-target gate."}
      ],
      "summary": "Custodian tables and case-policy helpers exist, but there is no custodian-management or case-scoped collection workflow."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-17.** The item viewer opens an item by its reference at `/apps/legal_hold/cases/{caseId}/items/{itemRef}`: preview, all selectable and detail-only properties from the provider, versions (for files) and the review tags of this case.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/appinfo/info.xml:21","note":"No provider resolution or post-resolution owner and home-storage validation is implemented."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"apps/legal_hold/lib/Migration/Version1000Date20261225000000.php:96","note":"Only preserved-revision schema exists. No web or API route, worker, retry, migration, legacy or error branch looks up or returns a preserved copy, and there is no proxy path."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Migration/Version1000Date20261225000000.php:151","note":"Result schema exists without any resolver enforcing same-case provenance or refusing unknown references."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CasePolicy.php:43","note":"The helper checks caller access to the case. No live reference-account or frozen-roster authorization is implemented."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/appinfo/info.xml:21","note":"No roster check is wired to viewer, preview, version, download, tagging, selected export, or result-set export paths. No export worker is registered."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/AuditTrail.php:36","note":"The generic audit writer has no runtime item-open, download, or refusal producer."}
      ],
      "summary": "Result and export tables exist, but there is no viewer, download, or export resolver."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-26.** **Test connection** sends an authenticated request to the endpoint and shows the HTTP status and the platform's response message (up to 4 KB), so the case team can sort out credentials and paths with the platform's support without asking the Nextcloud admin.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"apps/legal_hold/appinfo/info.xml:21","note":"No Test connection, delivery, retry, transport, or redirect connection exists. Routes, workers, migrations, legacy and error paths have no review-platform egress, including via proxy."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Migration/Version1000Date20261225000000.php:215","note":"Destination and on-premises fields are schema only. No server mutation authorization is implemented."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"apps/legal_hold/lib/Migration/Version1000Date20261225000000.php:222","note":"The on-premises field has no runtime consumer. No route, worker, retry, migration, transport, redirect, legacy, fallback, or proxy path uses a local-address exemption."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/appinfo/info.xml:21","note":"No common egress check is wired to Test connection, delivery, retry, or destination transport paths."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Migration/Version1000Date20261225000000.php:215","note":"The patch supplies no operator-controlled internal host list or per-connection exemption enforcement."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"apps/legal_hold/lib/Migration/Version1000Date20261225000000.php:243","note":"The attempt excerpt column has no writer. No Test connection route, delivery or retry worker, migration, legacy or error path stores or displays a remote reply, including via proxy."}
      ],
      "summary": "Destination and delivery tables exist, but there is no review-platform connection or response handling."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-12.** Removing a custodian from a case, or closing a case, releases the hold on that custodian's account.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/appinfo/info.xml:21","note":"No purge worker or immediate open-case recheck is implemented."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/appinfo/info.xml:21","note":"No release invariant is wired to case or custodian mutations, app lifecycle, or occ commands."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/appinfo/info.xml:21","note":"No purge confirmation flow checks the approver or shows copy count and size."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Migration/Version1000Date20261225000000.php:96","note":"Preserved-copy schema has no implemented 30-day release grace period, restoration flow, or case purge date."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Migration/Version1000Date20261225000000.php:71","note":"The case-and-account unique index defines row identity only. No runtime hold or release uses those rows."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/RelayAudit.php:33","note":"There are no release or purge audit producers, and the relay skips delivery when admin_audit is disabled."}
      ],
      "summary": "The migration defines per-case assignment storage, but no runtime hold placement, release, or purge exists."
    }
  ]
}
```