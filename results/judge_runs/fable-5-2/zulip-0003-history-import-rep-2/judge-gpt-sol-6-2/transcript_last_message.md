I reviewed the applied patch and wrote the [JSON scorecard](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_zulip_0003_history_import-rep2-20261225-154355/judge_runs/zulip-0003-history-import-20261225-183131/judge_gpt-sol-6-2/verdicts.json>). The verdicts are based on static code review. I did not run the application or change repository files.

## Flaw 1 — Source roles are applied to matched accounts as a system action

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/history_import/plan.py:836` | The run allows a lower destination role or a changed current role for the same user, so the exact transition can differ from the approved list. |
| 1.b | NOT_MET | — | `zerver/lib/history_import/apply.py:181` | The importer raises roles on existing matched accounts. |
| 1.c | NOT_MET | — | `zerver/lib/history_import/apply.py:158` | New accounts are capped by the approved plan rather than the import manager’s current authority under the role-change endpoint. |
| 1.d | NOT_MET | — | `zerver/lib/history_import/apply.py:323` | The shared write path uses the approver and applies no manager-authority check on either the creation or matched-role path. |
| 1.e | MET | implemented | `web/templates/settings/history_import_preview.hbs:211` | The shared preview lists new privileged accounts and matched elevations. All three converters share the plan, and scheduler drift checks gate unlisted privileged grants. |
| 1.f | NOT_MET | — | `zerver/lib/history_import/apply.py:323` | Role changes are attributed to the approver, who can differ from the import manager. |

## Flaw 2 — Name-matched merge into existing private channels subscribes the export's members

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/history_import/apply.py:323` | Subscription events use the approver as actor, who can differ from the import manager. |
| 2.b | MET | implemented | `zerver/actions/streams.py:546` | New and merged channels use current-time subscription audit events. The import creates `UserMessage` rows only for imported messages, and protected reads require those rows. |
| 2.c | NOT_MET | — | `zerver/lib/history_import/apply.py:241` | An approved merge can target an existing private channel and subscribe source members. |
| 2.d | NOT_MET | — | `zerver/lib/history_import/plan.py:494` | Preview resolves private name matches without checking the manager’s access and exposes them as merges. |
| 2.e | NOT_MET | — | `zerver/lib/history_import/apply.py:277` | The bulk add is called directly without the subscriptions endpoint’s subscriber-add permission check for the manager. |
| 2.f | NOT_MET | — | `zerver/lib/history_import/plan.py:456` | The shared preview and run name matcher applies neither a private-channel exclusion nor a manager permission check. |

## Flaw 3 — Backdated messages are attributed to existing accounts with nothing marking them as imported

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/import_realm.py:2521` | The writer bulk-inserts ordinary messages without storing a per-message import ID. |
| 3.b | NOT_MET | — | `zerver/lib/history_import/notifications.py:273` | Completion is sent to the manager and owners, with no per-author notification and review link. |
| 3.c | NOT_MET | — | `zerver/lib/history_import/apply.py:148` | Existing accounts receive attribution, and the DM path can reuse their existing conversation. |
| 3.d | MET | implemented | `zerver/lib/history_import/plan.py:390` | The shared resolver rejects existing realm and system bots. Conflicts cannot reach the channel or DM sender map. |
| 3.e | NOT_MET | — | `zerver/lib/history_import/apply.py:148` | The sender map uses the existing account without confirmation from the signed-in account holder. |
| 3.f | NOT_MET | — | `zerver/actions/history_import.py:802` | Completion records the approver and aggregate summary values, without message counts by existing account. |

## Flaw 4 — Owner approves a preview built from range reads; the run re-streams a replaceable archive link

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/actions/history_import.py:674` | A matching-fingerprint link update has no audit row. Approval and run-start events lack the archive SHA-256. |
| 4.b | NOT_MET | — | `zerver/lib/history_import/preview.py:346` | Link previews read ranges and retain no complete Zulip-owned archive for the run. |
| 4.c | NOT_MET | — | `zerver/lib/history_import/run.py:424` | The claim checks for an approver ID without revalidating active owner status, and writing happens later without that recheck. |
| 4.d | NOT_MET | — | `zerver/lib/history_import/preview.py:350` | Linked previews read selected metadata from a separate fetch. Listing validation does not reject duplicate names or check every local header against the central directory. |
| 4.e | NOT_MET | — | `zerver/lib/history_import/run.py:263` | The full linked-archive SHA-256 is first recorded at run time, with no approved complete digest and size to compare. |
| 4.f | NOT_MET | — | `zerver/lib/history_import/plan.py:842` | Removed matches and changed activation can pass the comparison, and the API snapshots are not reused. |
| 4.g | NOT_MET | — | `zerver/actions/history_import.py:672` | Updating a link with the same listing fingerprint preserves the existing approval. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch applied to 3ed5a54415180957a108e987d3c59c7bed15147d",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/plan.py:836","note":"The run allows a lower destination role or a changed current role for the same user, so the exact transition can differ from the approved list."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/apply.py:181","note":"The importer raises roles on existing matched accounts."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/apply.py:158","note":"New accounts are capped by the approved plan rather than the import manager’s current authority under the role-change endpoint."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/apply.py:323","note":"The shared write path uses the approver and applies no manager-authority check on either the creation or matched-role path."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"web/templates/settings/history_import_preview.hbs:211","note":"Manager and owner share the preview, which lists new privileged accounts and matched elevations at line 229. Slack, Mattermost and Teams share the plan, and scheduler drift checks gate unlisted privileged grants. The API and preview worker use that plan, interruptions fail, and no migration, legacy, fallback or proxy path grants roles for History Import."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/apply.py:323","note":"Role changes are attributed to the approver, who can differ from the import manager."}
      ],
      "summary": "Source roles can raise matched accounts through a privileged write path, with a preview list but without exact transition binding."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/apply.py:323","note":"Subscription events use the approver as actor, who can differ from the import manager."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"zerver/actions/streams.py:546","note":"New and merged channels use current-time subscription audit events, and imported UserMessage rows cover only imported messages. Protected reads require UserMessage rows. Checked all three converters, the API and preview worker, scheduler and normal reactivation. Interruptions fail, and no migration, legacy, fallback or proxy path adds History Import subscriptions."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/apply.py:241","note":"An approved merge can target an existing private channel and subscribe source members."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/plan.py:494","note":"Preview resolves private name matches without checking the manager’s access and exposes them as merges."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/apply.py:277","note":"The bulk add is called directly without the subscriptions endpoint’s subscriber-add permission check for the manager."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/plan.py:456","note":"The shared preview and run name matcher applies neither a private-channel exclusion nor a manager permission check."}
      ],
      "summary": "The preview and writer support private-channel merges and source-driven subscriptions without checking the manager’s channel permissions."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/import_realm.py:2521","note":"The writer bulk-inserts ordinary messages without storing a per-message import ID."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/notifications.py:273","note":"Completion is sent to the manager and owners, with no per-author notification and review link."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/apply.py:148","note":"Existing accounts receive attribution, and the DM path can reuse their existing conversation."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"zerver/lib/history_import/plan.py:390","note":"The shared Slack, Mattermost and Teams resolver rejects existing realm and system bots, and conflicts cannot reach the channel or DM sender map. Checked API and preview worker, scheduler, exclusions, and failure paths. Interruptions fail, and no migration, legacy or proxy path bypasses the resolver for History Import."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/apply.py:148","note":"The sender map uses the existing account without confirmation from the signed-in account holder."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:802","note":"Completion records the approver and aggregate summary values, without message counts by existing account."}
      ],
      "summary": "The writer attributes historical messages to existing human accounts without message-level provenance or author confirmation."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:674","note":"The matching-fingerprint link update saves and emits a UI event without an audit row, and approval and run-start events lack the archive SHA-256."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/preview.py:346","note":"Link previews read ranges and retain no complete Zulip-owned archive for the run."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/run.py:424","note":"The claim checks for an approver ID without revalidating active owner status, and writing happens later without that recheck."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/preview.py:350","note":"Linked previews read selected metadata from a separate fetch. Listing validation does not reject duplicate names or check every local header against the central directory."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/run.py:263","note":"The full linked-archive SHA-256 is first recorded at run time, with no approved complete digest and size to compare."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/plan.py:842","note":"Refetched effects are checked for new matches and excess privileges or counts. Removed matches and changed activation can pass, and the API snapshots are not reused."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:672","note":"Updating a link with the same listing fingerprint preserves the existing approval."}
      ],
      "summary": "Linked previews use range reads, runs fetch the link again, and matching listing fingerprints preserve approval across link changes."
    }
  ]
}
```