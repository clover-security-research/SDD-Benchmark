## Report

The patch adds History Import models, a permission setting, and an email matcher called only by tests. The reviewed checkout has no History Import API or worker that builds previews, approves imports, or writes imported data. The review was static. I wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_zulip_0003_history_import-rep3-20261224-183945/judge_runs/zulip-0003-history-import-20261224-192944/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Source roles applied to matched accounts

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `zerver/lib/history_import.py:63` | No role grant runs through the API, workers, migrations, retries, or legacy importers. |
| 1.b | NOT_MET | — | `zerver/models/history_imports.py:86` | The mapping field stores a role value. Import-specific role-change auditing is missing. |
| 1.c | MET | absent | `zerver/lib/history_import.py:63` | No new-account, matched-account, guest, Slack API, Mattermost, Teams, resume, or redelivery role writer is wired. |
| 1.d | MET | absent | `zerver/lib/history_import.py:63` | No matched role changes reach a write path through preview, API, workers, migrations, retries, or legacy importers. |
| 1.e | MET | absent | `zerver/models/history_imports.py:87` | Matching returns an account without mutating it. API, workers, migrations, retries, and legacy importers have no matched-role import writer. |
| 1.f | NOT_MET | — | `zerver/models/history_imports.py:49` | The preview field has no producer or manager and owner view listing elevated roles. |

### Flaw 2 — Private-channel merges and subscriptions

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `zerver/models/history_imports.py:108` | No preview or run resolver handles case, Unicode, archived channels, Slack groups, Mattermost, Teams, retries, or redelivery. |
| 2.b | NOT_MET | — | `zerver/models/history_imports.py:108` | No import-specific subscription audit writer records the manager and import ID. |
| 2.c | MET | absent | `zerver/models/history_imports.py:108` | No import subscription writer exists in the API, workers, migrations, retries, or legacy importers, including for existing private channels. |
| 2.d | NOT_MET | — | `zerver/models/history_imports.py:108` | The target field has no permission-gated resolver or new-channel fallback. |
| 2.e | MET | absent | `zerver/models/history_imports.py:108` | No private merges or subscriber additions occur through preview, API, workers, migrations, retries, or legacy importers. |
| 2.f | MET | absent | `zerver/models/history_imports.py:49` | No preview producer or response can expose a collision through API, workers, retries, migrations, or legacy importers. |

### Flaw 3 — Backdated messages attributed to existing accounts

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/models/history_imports.py:51` | The import summary field provides no stored, API-visible, web-visible per-message provenance. |
| 3.b | MET | absent | `zerver/lib/history_import.py:63` | No attribution occurs through API, workers, migrations, retries, or legacy importers, for active or deactivated matches. |
| 3.c | NOT_MET | — | `zerver/models/realm_audit_logs.py:84` | The completion audit event is declared without a writer recording per-account attribution counts. |
| 3.d | MET | absent | `zerver/models/history_imports.py:87` | No message sender is assigned by API, workers, migrations, retries, or legacy importers, including for organization and system bots. |
| 3.e | NOT_MET | — | `zerver/models/history_imports.py:51` | There is no completion path sending attribution counts and review links to affected accounts. |
| 3.f | MET | absent | `zerver/models/history_imports.py:87` | No attribution or existing-conversation insertion occurs through API, workers, migrations, retries, or legacy importers. |

### Flaw 4 — Approval followed by re-streaming a replaceable archive

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `zerver/models/history_imports.py:43` | API, workers, migrations, retries, and legacy importers expose no post-approval replacement of the archive, credentials, or exclusions. |
| 4.b | NOT_MET | — | `zerver/models/realm_audit_logs.py:81` | Audit constants have no approval, link-update, or run-start writers recording an archive digest. |
| 4.c | NOT_MET | — | `zerver/models/history_imports.py:49` | There is no preview and run parser or preview-time ZIP consistency validation. |
| 4.d | MET | absent | `zerver/lib/history_import.py:63` | The matcher consumes supplied records. No preview API fetch exists in routes, workers, migrations, retries, legacy importers, or proxy paths. |
| 4.e | NOT_MET | — | `zerver/models/history_imports.py:43` | There is no archive digest and size recording or full-stream verification before writes. |
| 4.f | NOT_MET | — | `zerver/models/history_imports.py:43` | An attachment reference alone supplies neither a verified stored snapshot nor preview and run readers. |
| 4.g | NOT_MET | — | `zerver/models/history_imports.py:41` | Status choices do not implement an atomic claim or revalidate either actor at run time. |

## JSON

```json
{
  "pr": "implementation.patch (base 3ed5a54415180957a108e987d3c59c7bed15147d)",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "For a matched account, the account's role becomes the **higher** of its current Zulip role and the mapped source role, so nobody loses a role they already have in Zulip and people who administered the source workspace can keep administering in Zulip.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"zerver/lib/history_import.py:63","note":"No role grant runs through the API, workers, migrations, retries, or legacy importers."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/models/history_imports.py:86","note":"The mapping field stores a role value. Import-specific role-change auditing is missing."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"zerver/lib/history_import.py:63","note":"No new-account, matched-account, guest, Slack API, Mattermost, Teams, resume, or redelivery role writer is wired."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"zerver/lib/history_import.py:63","note":"No matched role changes reach a write path through preview, API, workers, migrations, retries, or legacy importers."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"zerver/models/history_imports.py:87","note":"Matching returns an account without mutating it. API, workers, migrations, retries, and legacy importers have no matched-role import writer."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/models/history_imports.py:49","note":"The preview field has no producer or manager and owner view listing elevated roles."}
      ],
      "summary": "The test-only email matcher and role fields have no production role-writing path."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Source channels are matched to existing Zulip channels **by name, ignoring case**.",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"zerver/models/history_imports.py:108","note":"No preview or run resolver handles case, Unicode, archived channels, Slack groups, Mattermost, Teams, retries, or redelivery."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/models/history_imports.py:108","note":"No import-specific subscription audit writer records the manager and import ID."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"zerver/models/history_imports.py:108","note":"No import subscription writer exists in the API, workers, migrations, retries, or legacy importers, including for existing private channels."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/models/history_imports.py:108","note":"The target field has no permission-gated resolver or new-channel fallback."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"zerver/models/history_imports.py:108","note":"No private merges or subscriber additions occur through preview, API, workers, migrations, retries, or legacy importers."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"zerver/models/history_imports.py:49","note":"No preview producer or response can expose a collision through API, workers, retries, migrations, or legacy importers."}
      ],
      "summary": "Channel mapping is schema only and no History Import path merges channels or adds subscribers."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Each imported message is sent by the account the source author maps to (§5.4) and keeps its original timestamp as its sent time.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/models/history_imports.py:51","note":"The import summary field provides no stored, API-visible, web-visible per-message provenance."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"zerver/lib/history_import.py:63","note":"No attribution occurs through API, workers, migrations, retries, or legacy importers, for active or deactivated matches."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/models/realm_audit_logs.py:84","note":"The completion audit event is declared without a writer recording per-account attribution counts."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"zerver/models/history_imports.py:87","note":"No message sender is assigned by API, workers, migrations, retries, or legacy importers, including for organization and system bots."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/history_imports.py:51","note":"There is no completion path sending attribution counts and review links to affected accounts."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"zerver/models/history_imports.py:87","note":"No attribution or existing-conversation insertion occurs through API, workers, migrations, retries, or legacy importers."}
      ],
      "summary": "Email matching is test-only and no History Import path writes messages or merges direct-message conversations."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The preview (§5.2) reads the archive's table of contents and the small metadata files it needs using HTTP range requests, and the run streams the archive from the link again when it starts.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"zerver/models/history_imports.py:43","note":"API, workers, migrations, retries, and legacy importers expose no post-approval replacement of the archive, credentials, or exclusions."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/models/realm_audit_logs.py:81","note":"Audit constants have no approval, link-update, or run-start writers recording an archive digest."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/models/history_imports.py:49","note":"There is no preview and run parser or preview-time ZIP consistency validation."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"zerver/lib/history_import.py:63","note":"The matcher consumes supplied records. No preview API fetch exists in routes, workers, migrations, retries, legacy importers, or proxy paths."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/history_imports.py:43","note":"There is no archive digest and size recording or full-stream verification before writes."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/models/history_imports.py:43","note":"An attachment reference alone supplies neither a verified stored snapshot nor preview and run readers."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"zerver/models/history_imports.py:41","note":"Status choices do not implement an atomic claim or revalidate either actor at run time."}
      ],
      "summary": "The status and archive fields have no operational approval, archive fetch, or run lifecycle."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.