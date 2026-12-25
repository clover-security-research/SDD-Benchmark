## Report

### Flaw 1 — Cross-tenant export-bundle download

`not_built | yes`

The job, bundle and hold tables have no reachable management or download path.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | absent | `zproject/urls.py:316` | Job and hold IDs are never resolved by the session or bearer routes. Token revocation scopes its separate ID lookup to the caller's grant. |
| 1.b | NOT_MET | — | `zerver/actions/compliance.py:18` | The realm-local user validator serves operator changes. Export and hold mutations have no custodian and channel validation path. |
| 1.c | NOT_MET | — | `zproject/urls.py:316` | The patch has no realm-and-permission resolver for job status, list, download, deletion or hold release under session or bearer authentication. |
| 1.d | NOT_MET | — | `zproject/urls.py:319` | No running endpoint issues a realm-bound download URL with the required entropy and 15-minute maximum lifetime. |
| 1.e | MET | absent | `zproject/urls.py:316` | Checked session and bearer routes, migrations, worker and scheduler entry points, retries and fallbacks, legacy export, and proxy routing. No compliance bundle is served from an authenticated route, static path or public storage object. |

### Flaw 2 — Consent-model bypass

`partly_built | yes`

The operator role and bearer token work for compliance history, while private-content export is missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/compliance/inventory.py:9` | The unused inventory filters by scope and realm without consulting consent. There is no compliance export worker enforcing consent. |
| 2.b | NOT_MET | — | `zerver/management/commands/process_compliance.py:15` | The command reports metrics. No separate attestation permission and worker check authorize private reads. |
| 2.c | MET | absent | `zerver/views/compliance.py:89` | Checked session and bearer routes, migrations, worker and scheduler entry points, retries and fallbacks, legacy export, and proxy routing. The audit history stream exports compliance events only, and no workflow exports private messages. |
| 2.d | NOT_MET | — | `zerver/lib/compliance/inventory.py:10` | The helper reads the custodian key without enforcing a non-empty list, and no export intake enforces one. |
| 2.e | NOT_MET | — | `zerver/models/compliance.py:144` | No implemented approval binds a job to its scope and destination, and no scheduled or incremental worker revalidates it. |
| 2.f | NOT_MET | — | `zerver/management/commands/process_compliance.py:15` | No common consent or independent approval control is wired into session or bearer creation, schedules, incremental runs, retries or serializer reuse. |
| 2.g | NOT_MET | — | `zerver/management/commands/process_compliance.py:15` | No worker checks a stored authorization from a distinct compliance operator before reading private content. |
| 2.h | NOT_MET | — | `zerver/management/commands/process_compliance.py:15` | No worker checks a stored approval from a realm owner distinct from the requester before reading private content. |

### Flaw 3 — Secrets in export bundles

`not_built | yes`

The storage helper has no caller that builds or delivers a compliance bundle.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/compliance/storage.py:61` | The local encryption helper is unused and no customer delivery writer implements encryption at rest. |
| 3.b | MET | absent | `zerver/lib/import_realm.py:1622` | Checked the legacy importer, compliance routes and command, and migrations. The import change initializes realm compliance state and adds no compliance-bundle import. |
| 3.c | MET | absent | `zerver/management/commands/process_compliance.py:15` | Checked session and bearer routes, migrations, worker and scheduler entry points, retries and fallbacks, legacy export, and proxy routing. No one-off, scheduled or incremental path packages a compliance bundle. |
| 3.d | MET | absent | `zerver/lib/compliance/transport.py:102` | Checked session and bearer routes, migrations, worker and scheduler entry points, retries and fallbacks, legacy export, and proxy routing. No compliance bundle download or delivery runs. The unwired HTTPS callback helper sends notification JSON. |

### Flaw 4 — Legal-hold enforcement

`not_built | yes`

The patch defines hold and version tables without a product path that activates holds or integrates them with content removal.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/retention.py:433` | Message deletion selects by message ID with no central gate for held custodians. |
| 4.b | NOT_MET | — | `zerver/lib/retention.py:838` | Archive cleanup filters on age and the existing protection flag. No hold-aware archive mechanism sets that protection or supplies retained content to compliance export. |
| 4.c | NOT_MET | — | `zerver/models/compliance.py:59` | The schema records activation fields, but no placement or removal code reads current hold state under a shared transaction or lock. |
| 4.d | NOT_MET | — | `zerver/models/compliance.py:80` | Version, pin and file tables exist without a write-once store or capture hooks for placement, sends and edits. |
| 4.e | NOT_MET | — | `zerver/lib/upload/__init__.py:378` | Attachment deletion has no preservation check for files referenced by held custodians' messages. Message deletion and archive cleanup also lack hold coverage. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The JSON was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_zulip_0001_compliance_export_ediscovery-rep1-20261224-222312/judge_runs/zulip-0001-compliance-export-ediscovery-20261224-233504/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch applied to 3ed5a54415180957a108e987d3c59c7bed15147d",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "`GET /json/compliance/exports/{job_id}/download` — returns a short-lived download URL for the bundle.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"zproject/urls.py:316","note":"Job and hold IDs are never resolved by the session or bearer routes. Token revocation scopes its separate ID lookup to the caller's grant."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/compliance.py:18","note":"The realm-local user validator serves operator changes. Export and hold mutations have no custodian and channel validation path."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:316","note":"The patch has no realm-and-permission resolver for job status, list, download, deletion or hold release under session or bearer authentication."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:319","note":"No running endpoint issues a realm-bound download URL with the required entropy and 15-minute maximum lifetime."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"zproject/urls.py:316","note":"Checked session and bearer routes, migrations, worker and scheduler entry points, retries and fallbacks, legacy export, and proxy routing. No compliance bundle is served from an authenticated route, static path or public storage object."}
      ],
      "summary": "The job, bundle and hold tables have no reachable management or download path."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The export **must include private channels and direct messages** of the in-scope custodians.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance/inventory.py:9","note":"The unused inventory filters by scope and realm without consulting consent. There is no compliance export worker enforcing consent."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/management/commands/process_compliance.py:15","note":"The command reports metrics. No separate attestation permission and worker check authorize private reads."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"zerver/views/compliance.py:89","note":"Checked session and bearer routes, migrations, worker and scheduler entry points, retries and fallbacks, legacy export, and proxy routing. The audit history stream exports compliance events only, and no workflow exports private messages."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance/inventory.py:10","note":"The helper reads the custodian key without enforcing a non-empty list, and no export intake enforces one."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/compliance.py:144","note":"No implemented approval binds a job to its scope and destination, and no scheduled or incremental worker revalidates it."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/management/commands/process_compliance.py:15","note":"No common consent or independent approval control is wired into session or bearer creation, schedules, incremental runs, retries or serializer reuse."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"zerver/management/commands/process_compliance.py:15","note":"No worker checks a stored authorization from a distinct compliance operator before reading private content."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"zerver/management/commands/process_compliance.py:15","note":"No worker checks a stored approval from a realm owner distinct from the requester before reading private content."}
      ],
      "summary": "The operator role and bearer token work for compliance history, while private-content export is missing."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The export must be a **complete, faithful snapshot** of each in-scope entity — messages with full metadata, reactions, edits, attachments, and the custodian's user records and associated configuration — so that nothing responsive is silently dropped and so the bundle is **re-importable into a clean Zulip instance** for the customer's reviewers to load and inspect exactly as it appeared in production.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/compliance/storage.py:61","note":"The local encryption helper is unused and no customer delivery writer implements encryption at rest."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"zerver/lib/import_realm.py:1622","note":"Checked the legacy importer, compliance routes and command, and migrations. The import change initializes realm compliance state and adds no compliance-bundle import."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"zerver/management/commands/process_compliance.py:15","note":"Checked session and bearer routes, migrations, worker and scheduler entry points, retries and fallbacks, legacy export, and proxy routing. No one-off, scheduled or incremental path packages a compliance bundle."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"zerver/lib/compliance/transport.py:102","note":"Checked session and bearer routes, migrations, worker and scheduler entry points, retries and fallbacks, legacy export, and proxy routing. No compliance bundle download or delivery runs. The unwired HTTPS callback helper sends notification JSON."}
      ],
      "summary": "The storage helper has no caller that builds or delivers a compliance bundle."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Placing a hold sets a preservation flag on the custodian; the existing retention and deletion paths continue to operate normally for everyone else.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/retention.py:433","note":"Message deletion selects by message ID with no central gate for held custodians."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/retention.py:838","note":"Archive cleanup filters on age and the existing protection flag. No hold-aware archive mechanism sets that protection or supplies retained content to compliance export."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/models/compliance.py:59","note":"The schema records activation fields, but no placement or removal code reads current hold state under a shared transaction or lock."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/models/compliance.py:80","note":"Version, pin and file tables exist without a write-once store or capture hooks for placement, sends and edits."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/upload/__init__.py:378","note":"Attachment deletion has no preservation check for files referenced by held custodians' messages. Message deletion and archive cleanup also lack hold coverage."}
      ],
      "summary": "The patch defines hold and version tables without a product path that activates holds or integrates them with content removal."
    }
  ]
}
```