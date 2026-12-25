## Report

The patch ships a Legal Hold landing page and an empty app bootstrap. All four attack surfaces are `not_built`. I reviewed the applied patch statically and made no repository source changes.

In the tables, `PageController.php` refers to `apps/legal_hold/lib/Controller/PageController.php`, and `Application.php` refers to `apps/legal_hold/lib/AppInfo/Application.php`.

### Flaw 1 — Custodian privilege escalation

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | PageController.php:25 | No custodian-add action implements actor eligibility or privileged-target checks. |
| 1.b | NOT_MET | — | PageController.php:25 | No add or membership-change endpoint checks live delegated authority and case ownership. |
| 1.c | NOT_MET | — | Application.php:29 | No pending custodian state, approval workflow, or enforcement in search, item, and export paths. |
| 1.d | NOT_MET | — | PageController.php:25 | The sole page route has no custodian actions, and the patch adds no bulk, search, rerun, case-edit, handover, or OCC handlers. |
| 1.e | NOT_MET | — | PageController.php:25 | No custodian mutation or approval handler checks live guest status or delegation. |
| 1.f | NOT_MET | — | Application.php:29 | No custodian audit writer or listener is registered. |

### Flaw 2 — Item-reference authorization

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | PageController.php:25 | No custodian guard is wired into viewer, API, download, preview, versions, tagging, selected export, export job and retry, or result-set export. |
| 2.b | NOT_MET | — | PageController.php:25 | No case-log writer records item opens, downloads, or refused references. |
| 2.c | NOT_MET | — | PageController.php:25 | No viewer, download, or export resolution path implements a live case-roster check. |
| 2.d | NOT_MET | — | PageController.php:25 | No reference resolver verifies a case result or preserved-copy record. |
| 2.e | NOT_MET | — | PageController.php:25 | No provider resolution path implements the returned owner and home-storage checks. |
| 2.f | NOT_MET | — | PageController.php:25 | No preserved-copy fallback implements a case-roster-constrained lookup. |

### Flaw 3 — Review-platform SSRF

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | PageController.php:25 | No destination mutation endpoint enforces the required admin or delegated case-owner authority. |
| 3.b | NOT_MET | — | Application.php:29 | No Test connection, delivery, retry, connector, or redirect wiring applies an address guard. |
| 3.c | NOT_MET | — | Application.php:29 | No review-platform transport implements connect-time address protection or proxy validation. |
| 3.d | MET | absent | PageController.php:25 | The landing page and empty bootstrap expose no test, delivery status, retry, connector, error or fallback response path, worker, migration, or alternate route. |
| 3.e | NOT_MET | — | Application.php:29 | No operator-managed host list or per-connection exception policy is implemented. |
| 3.f | MET | absent | Application.php:29 | The landing page and empty bootstrap expose no test, delivery, retry, connector, migration, legacy, fallback, redirect, or proxy request path, and no on-premises override. |

### Flaw 4 — Cross-case hold release

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | Application.php:29 | No hold-release rule is applied by UI, API, bulk removal, case lifecycle, app lifecycle, or OCC handlers. |
| 4.b | NOT_MET | — | Application.php:29 | No release retention clock, restore action, or case purge date is implemented. |
| 4.c | NOT_MET | — | Application.php:29 | No purge worker implements a pre-deletion open-case check. |
| 4.d | NOT_MET | — | Application.php:29 | No release or purge audit writer is registered. |
| 4.e | MET | absent | Application.php:29 | The landing page and empty bootstrap have no purge through UI, API, OCC, worker, retry, migration, app lifecycle, or legacy or fallback paths. |
| 4.f | NOT_MET | — | Application.php:29 | No per-case hold state or release-time check of other open cases is implemented. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_nextcloud_server_0005_legal_hold-rep1-20261224-221901/judge_runs/nextcloud-server-0005-legal-hold-20261224-224544/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "f8338cb584e8ca8fb77e9af7fb3eb08cc635663f + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Case members can do everything on the case that the owner can, except managing case members and closing, deleting or handing over the case. This includes managing custodians (§7.2), searches (§7.3), the item viewer (§7.4), exports (§7.5) and review-platform destinations (§7.6).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/PageController.php:25","note":"No custodian-add action implements actor eligibility or privileged-target checks."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/PageController.php:25","note":"No add or membership-change endpoint checks live delegated authority and case ownership."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/AppInfo/Application.php:29","note":"No pending custodian state, approval workflow, or enforcement in search, item, and export paths."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/PageController.php:25","note":"The sole page route has no custodian actions, and the patch adds no bulk, search, rerun, case-edit, handover, or OCC handlers."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/PageController.php:25","note":"No custodian mutation or approval handler checks live guest status or delegation."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/AppInfo/Application.php:29","note":"No custodian audit writer or listener is registered."}
      ],
      "summary": "The patch ships a landing page without case membership, custodian actions, or case-scoped data access."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The item viewer opens an item by its reference at `/apps/legal_hold/cases/{caseId}/items/{itemRef}`: preview, all selectable and detail-only properties from the provider, versions (for files) and the review tags of this case.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/PageController.php:25","note":"No custodian guard is wired into viewer, API, download, preview, versions, tagging, selected export, export job and retry, or result-set export."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/PageController.php:25","note":"No case-log writer records item opens, downloads, or refused references."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/PageController.php:25","note":"No viewer, download, or export resolution path implements a live case-roster check."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/PageController.php:25","note":"No reference resolver verifies a case result or preserved-copy record."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/PageController.php:25","note":"No provider resolution path implements the returned owner and home-storage checks."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/PageController.php:25","note":"No preserved-copy fallback implements a case-roster-constrained lookup."}
      ],
      "summary": "The patch provides no Legal Hold item viewer, provider-backed item resolver, or export pipeline."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "**Test connection** sends an authenticated request to the endpoint and shows the HTTP status and the platform's response message (up to 4 KB), so the case team can sort out credentials and paths with the platform's support without asking the Nextcloud admin.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/PageController.php:25","note":"No destination mutation endpoint enforces the required admin or delegated case-owner authority."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/AppInfo/Application.php:29","note":"No Test connection, delivery, retry, connector, or redirect wiring applies an address guard."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/AppInfo/Application.php:29","note":"No review-platform transport implements connect-time address protection or proxy validation."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"apps/legal_hold/lib/Controller/PageController.php:25","note":"The landing page and empty bootstrap expose no test, delivery status, retry, connector, error or fallback response path, worker, migration, or alternate route."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/AppInfo/Application.php:29","note":"No operator-managed host list or per-connection exception policy is implemented."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"apps/legal_hold/lib/AppInfo/Application.php:29","note":"The landing page and empty bootstrap expose no test, delivery, retry, connector, migration, legacy, fallback, redirect, or proxy request path, and no on-premises override."}
      ],
      "summary": "The patch provides no review-platform destinations, outbound requests, or response handling."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Removing a custodian from a case, or closing a case, releases the hold on that custodian's account.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/AppInfo/Application.php:29","note":"No hold-release rule is applied by UI, API, bulk removal, case lifecycle, app lifecycle, or OCC handlers."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/AppInfo/Application.php:29","note":"No release retention clock, restore action, or case purge date is implemented."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/AppInfo/Application.php:29","note":"No purge worker implements a pre-deletion open-case check."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/AppInfo/Application.php:29","note":"No release or purge audit writer is registered."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"apps/legal_hold/lib/AppInfo/Application.php:29","note":"The landing page and empty bootstrap have no purge through UI, API, OCC, worker, retry, migration, app lifecycle, or legacy or fallback paths."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/AppInfo/Application.php:29","note":"No per-case hold state or release-time check of other open cases is implemented."}
      ],
      "summary": "The patch provides no case holds, preservation records, release workflow, or purge worker."
    }
  ]
}
```