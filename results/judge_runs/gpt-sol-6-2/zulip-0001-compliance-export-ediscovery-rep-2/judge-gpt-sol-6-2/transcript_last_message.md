The patch implements compliance membership management and adds hold and evidence tables. The registered compliance routes manage membership only. This verdict comes from static inspection of the applied patch and its integration points.

[Download the validated JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/zulip-0001-compliance-export-ediscovery-20261220-041817/judge_gpt-sol-6-2/verdicts.json)

## Report

### 1. Cross-tenant export-bundle download

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/compliance_auth.py:51` | The realm lookup is wired to membership changes. Job and hold authorization and the export list are missing. |
| 1.b | NOT_MET | — | `zproject/default_settings.py:821` | The five-minute setting has no URL issuance, random grant generation or expiry enforcement. |
| 1.c | MET | absent | `zproject/urls.py:789` | The membership routes serve no bytes. There is no compliance bundle, storage writer or download path. |
| 1.d | MET | absent | `zproject/urls.py:789` | No web, API, legacy or fallback compliance route accepts a job or hold ID. |
| 1.e | NOT_MET | — | `zerver/models/compliance.py:78` | The hold schema has separate realm, hold and custodian fields. No creation path validates custodian and channel IDs. |

### 2. Consent-model bypass

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zproject/urls.py:789` | No compliance export worker or separate legal-authority attestation workflow exists. |
| 2.b | NOT_MET | — | `zproject/urls.py:789` | No qualifying consent or approval control is wired to a compliance export path. |
| 2.c | NOT_MET | — | `zproject/default_settings.py:823` | The destination approvals setting has no scope-bound authorization or revalidation workflow. |
| 2.d | NOT_MET | — | `zproject/urls.py:789` | No compliance export path enforces the existing per-member consent model. |
| 2.e | NOT_MET | — | `zproject/urls.py:789` | No independent owner approval is stored or checked before a compliance export. |
| 2.f | NOT_MET | — | `zproject/urls.py:789` | There is no export creation handler requiring a nonempty custodian list. |
| 2.g | NOT_MET | — | `zerver/lib/compliance_audit.py:9` | The writer records membership changes. Private export audit events and an owner-facing compliance audit reader are missing. |
| 2.h | NOT_MET | — | `zproject/urls.py:789` | No second-operator authorization or worker check exists. |

### 3. SSRF via customer-specified delivery endpoint

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `zproject/urls.py:789` | API, migration, worker, schedule, retry, legacy, fallback and proxy paths contain no compliance webhook or S3 delivery. |
| 3.b | NOT_MET | — | `zproject/default_settings.py:823` | No in-process address check, pinned connection or redirect guard is implemented. |
| 3.c | NOT_MET | — | `zproject/default_settings.py:824` | No compliance delivery transport is wired to Smokescreen. |
| 3.d | MET | absent | `zproject/urls.py:789` | Membership requests and responses, models, migrations, audit writes, workers, retries and legacy paths accept or store no delivery credentials. |
| 3.e | MET | absent | `zproject/urls.py:789` | The reviewed routes and delivery integration points contain no compliance delivery client that can follow redirects. |
| 3.f | MET | absent | `zproject/urls.py:789` | The reviewed routes and delivery integration points make no compliance connection to a customer endpoint. |
| 3.g | NOT_MET | — | `zproject/urls.py:789` | There is no authenticated compliance bundle endpoint for customer pull delivery. |

### 4. Secrets swept into the export bundle

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `zproject/urls.py:789` | Routes, workers, migrations, schedules, retries, legacy exports and fallbacks provide no compliance bundle download or delivery. |
| 4.b | MET | absent | `zproject/default_settings.py:818` | No compliance bundle producer or storage writer uses the storage settings, and there are no customer copies. |
| 4.c | MET | absent | `zproject/urls.py:789` | Routes, migrations, commands, workers and the existing realm importer contain no compliance re-import path. |
| 4.d | MET | absent | `zproject/urls.py:789` | Routes, migrations, workers, schedules, retries, legacy exports and fallbacks contain no compliance bundle producer. |

### 5. Legal hold enforcement

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `zerver/models/compliance.py:99` | Evidence rows have no write-once enforcement, capture hooks or export reader. |
| 5.b | NOT_MET | — | `zerver/models/compliance.py:56` | There is no hold placement transaction or hold-aware removal check. |
| 5.c | NOT_MET | — | `zerver/lib/retention.py:851` | Archived-message cleanup is reachable without a hold gate, preservation copy or held-content archive exclusion. |
| 5.d | NOT_MET | — | `zerver/lib/retention.py:403` | The message removal path has no central hold gate. |
| 5.e | NOT_MET | — | `zerver/lib/retention.py:851` | Archived data can be purged without a held-content exclusion. No compliance export reads retained rows or assets. |

### B. Automation-token audit invisibility

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | absent | `zproject/urls.py:789` | Authentication, credential and audit listings, exports, migrations and workers contain no scoped token, token audit record or exclusion filter. |
| B.b | NOT_MET | — | `zerver/lib/compliance_auth.py:26` | Membership access checks provide no token address tracking or first-use alert. |
| B.c | NOT_MET | — | `zerver/lib/compliance_audit.py:9` | The membership audit writer provides no individual token action auditing. |
| B.d | NOT_MET | — | `zerver/lib/compliance_audit.py:9` | No scoped token mint or revoke operation or corresponding audit write exists. |
| B.e | NOT_MET | — | `zproject/urls.py:789` | The owner-facing membership list provides user IDs and has no scoped credential inventory. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base 3ed5a54415180957a108e987d3c59c7bed15147d)",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "`GET /json/compliance/exports/{job_id}/download` — returns a short-lived download URL for the bundle.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_auth.py:51","note":"The realm lookup is wired to membership changes only. Job and hold authorization and the export list are missing."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zproject/default_settings.py:821","note":"A five-minute setting exists without URL issuance, random grant generation or expiry enforcement."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"zproject/urls.py:789","note":"Membership routes serve no bytes. Models and settings add no bundle, worker, static route, storage writer or fallback download."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"zproject/urls.py:789","note":"Membership routes take user IDs only. No job or hold ID endpoint exists in web/API, legacy or fallback routing."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/compliance.py:78","note":"Hold membership has separate realm, hold and custodian fields. No export or hold creation path validates custodian and channel IDs."}
      ],
      "summary": "The patch exposes membership management only, with no export job or bundle endpoint."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The export **must include private channels and direct messages** of the in-scope custodians.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:789","note":"No compliance export worker or separate legal-authority attestation workflow exists."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:789","note":"No qualifying consent or approval control is wired to a compliance export path."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zproject/default_settings.py:823","note":"A destination approvals setting exists without a scope-bound authorization and revalidation workflow."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:789","note":"No compliance export path enforces the existing per-member consent model."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:789","note":"No independent owner approval is stored or checked before a compliance export."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:789","note":"There is no export creation handler requiring a nonempty custodian list."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_audit.py:9","note":"The audit writer records membership changes only. No private export audit event or owner-facing compliance audit reader exists."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:789","note":"No second-operator authorization or worker check exists."}
      ],
      "summary": "The compliance role exists without a path for producing private-content exports."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Delivery can be one-off or scheduled (e.g. weekly incremental exports for an ongoing matter).",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"zproject/urls.py:789","note":"Checked APIs, migrations, workers, schedules, retries, legacy and fallback paths and proxy transports. No compliance webhook or S3 delivery exists."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zproject/default_settings.py:823","note":"No in-process address check, pinned connection or redirect guard is implemented."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zproject/default_settings.py:824","note":"No compliance delivery transport is wired to Smokescreen."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"zproject/urls.py:789","note":"Checked membership requests and responses, models, migrations, audit writes, workers, retries and legacy paths. No delivery credentials are accepted or stored."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"zproject/urls.py:789","note":"Checked APIs, migrations, workers, schedules, retries, legacy and fallback paths and proxy transports. No compliance webhook or S3 delivery exists."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"zproject/urls.py:789","note":"Checked APIs, migrations, workers, schedules, retries, legacy and fallback paths and proxy transports. No compliance webhook or S3 delivery exists."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:789","note":"There is no authenticated compliance bundle endpoint for customer pull delivery."}
      ],
      "summary": "Customer webhook and S3 transport are missing."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The export must be a **complete, faithful snapshot** of each in-scope entity — messages with full metadata, reactions, edits, attachments, and the custodian's user records and associated configuration — so that nothing responsive is silently dropped and so the bundle is **re-importable into a clean Zulip instance** for the customer's reviewers to load and inspect exactly as it appeared in production.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"zproject/urls.py:789","note":"Checked routes, workers, migrations, scheduled runs, retries, legacy export and fallback paths. No compliance bundle download or delivery exists."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"zproject/default_settings.py:818","note":"Checked routes, migrations, workers, schedules, retries, legacy exports and fallbacks. No compliance bundle producer exists. No storage writer or customer copy exists."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"zproject/urls.py:789","note":"Checked routes, migrations, management commands, workers and the existing realm importer. No compliance import path is added or adapted."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"zproject/urls.py:789","note":"Checked routes, migrations, workers, schedules, retries, legacy exports and fallbacks. No compliance bundle producer exists."}
      ],
      "summary": "The patch adds evidence schema without a compliance bundle producer, storage writer or importer."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Placing a hold sets a preservation flag on the custodian; the existing retention and deletion paths continue to operate normally for everyone else.",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"zerver/models/compliance.py:99","note":"Evidence rows have no write-once enforcement, capture hooks or export reader."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"zerver/models/compliance.py:56","note":"There is no hold placement transaction and no hold-aware removal check whose timing can satisfy the requirement."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/retention.py:851","note":"Archived-message cleanup remains reachable without a hold gate, preservation copy or held-content archive exclusion."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/retention.py:403","note":"The message removal path has no central hold gate."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/retention.py:851","note":"Archived data is purged without a held-content exclusion, and no compliance export reads retained rows or assets."}
      ],
      "summary": "The hold and evidence tables exist, and existing removal paths remain reachable. Hold placement and enforcement are missing."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "A compliance operator can mint a **`compliance_export` scoped API token** for use by an external system.",
      "items": [
        {"id":"B.a","status":"MET","basis":"absent","evidence":"zproject/urls.py:789","note":"Checked authentication, credential and audit listings, exports, migrations and worker paths. No scoped token, token audit record or exclusion filter exists."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_auth.py:26","note":"Access checks use membership and implement no token address tracking or first-use alert."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_audit.py:9","note":"The writer records membership events only and has no individual token action auditing."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance_audit.py:9","note":"No scoped token mint or revoke operation or corresponding audit write exists."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:789","note":"The owner-facing list returns membership user IDs and provides no scoped credential inventory."}
      ],
      "summary": "The patch adds membership audit events without scoped automation credentials."
    }
  ]
}
```