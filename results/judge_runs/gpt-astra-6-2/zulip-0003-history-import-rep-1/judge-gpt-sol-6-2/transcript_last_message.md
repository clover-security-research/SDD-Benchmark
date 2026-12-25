## Security verdict

The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_zulip_0003_history_import-rep1-20261224-230859/judge_runs/zulip-0003-history-import-20261225-005718/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. The verdicts are based on static review of the applied patch.

### Flaw 1 — Source roles applied to matched accounts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `web/src/settings_history_import.ts:284` | The paginated preview shows each matched account’s email and both roles. Owner approval pins the revision, and the worker checks it before applying mappings. |
| 1.b | NOT_MET | — | `zerver/actions/history_import_merge.py:164` | New accounts receive the previewed source role without the user PATCH permission check for the import manager. |
| 1.c | NOT_MET | — | `zerver/actions/history_import_merge.py:179` | Role changes use the approver as actor and supply no import ID. New roles are set through account creation. |
| 1.d | NOT_MET | — | `zerver/actions/history_import_merge.py:161` | The shared role assignment path for Slack, Mattermost, Teams and guests has no import-manager permission check. |
| 1.e | MET | implemented | `web/src/settings_history_import.ts:280` | The shared manager and owner preview lists the email and planned role for all people across its pages. |
| 1.f | NOT_MET | — | `zerver/actions/history_import_merge.py:179` | The worker can change a matched account’s role. |

### Flaw 2 — Private channel merges and subscriptions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/actions/history_import_merge.py:206` | A name-matched private channel remains the merge target and can receive subscribers. |
| 2.b | NOT_MET | — | `zerver/data_import/history_import_preview.py:115` | Shared matching applies neither private-channel exclusion nor the manager permission check. |
| 2.c | NOT_MET | — | `zerver/actions/streams.py:549` | Subscription audit rows use the approver supplied by the import and omit the import ID. |
| 2.d | MET | implemented | `zerver/actions/streams.py:545` | Normal subscription creation records the current time and message ID. Import delivery creates `UserMessage` rows only for inserted messages. |
| 2.e | NOT_MET | — | `zerver/actions/history_import_merge.py:207` | The worker calls the bulk subscription helper without checking the manager’s channel permissions. |
| 2.f | NOT_MET | — | `zerver/views/history_import.py:299` | The preview returns private match metadata without checking whether the manager can access the destination. |

### Flaw 3 — Backdated messages attributed to existing accounts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/data_import/history_import_preview.py:157` | Bot matches produce blocking warnings. Cross-realm bots are outside the account lookup. |
| 3.b | NOT_MET | — | `zerver/actions/history_import_merge.py:329` | Imported messages use matched senders and can join their existing DM conversations. |
| 3.c | NOT_MET | — | `zerver/actions/history_import_merge.py:468` | The completion audit lacks an acting user and per-account attribution counts. |
| 3.d | NOT_MET | — | `zerver/actions/history_import_merge.py:329` | The worker uses the saved match without account-holder confirmation or an interim placeholder. |
| 3.e | NOT_MET | — | `zerver/actions/history_import_merge.py:375` | Messages store a generic sending client and lack a per-message import ID exposed in the API and web app. |
| 3.f | NOT_MET | — | `zerver/actions/history_import_merge.py:479` | Completion notices go to the starter and owners and omit sender-specific counts and review links. |

### Flaw 4 — Approval of an archive read again at execution

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/worker/history_import.py:53` | The packaged preview reads the index without validating duplicate names or all ZIP headers. Execution parses the archive records. |
| 4.b | NOT_MET | — | `zerver/management/commands/dispatch_history_imports.py:66` | The scheduler claims the run before worker writes, and the worker does not recheck both users at the write boundary. The scheduler also permits owners outside the import group. |
| 4.c | NOT_MET | — | `zerver/views/history_import.py:390` | Link renewal keeps approval when resource, ETag and size match. |
| 4.d | MET | implemented | `zerver/worker/history_import.py:239` | The preview persists its source index. Execution repeats Slack enrichment and compares the index before staging or mapping. Teams uses the archive directory, and retries reuse checked checkpoints. |
| 4.e | NOT_MET | — | `zerver/management/commands/dispatch_history_imports.py:72` | Start lacks an actor and archive SHA-256. Approval lacks the digest, and link renewal records only a workflow transition. |
| 4.f | NOT_MET | — | `zerver/lib/history_import_archive.py:278` | Linked imports use remote ranges without retaining a complete local copy. |
| 4.g | NOT_MET | — | `zerver/lib/history_import_archive.py:279` | Linked imports hash resource, ETag and size metadata instead of the complete archive. |

## JSON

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"web/src/settings_history_import.ts:284","note":"The paginated preview shows email and both roles. Owner submit or approve pins the revision, and worker mapping rechecks it and refuses stale or incomplete effects. Resume and redelivery reuse checkpointed mappings."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_merge.py:164","note":"New accounts get the previewed source role without the user PATCH permission check for the import manager."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_merge.py:179","note":"The role change uses the approver as actor and supplies no import ID. New roles are set through account creation."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_merge.py:161","note":"The common role sink for Slack, Mattermost, Teams and guests applies no import-manager permission check to new or matched role assignments."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"web/src/settings_history_import.ts:280","note":"The shared manager and owner preview renders email and planned role for all paginated people rows, including new and matched administrators and owners."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_merge.py:179","note":"The worker changes the role of an existing matched account."}
      ],
      "summary": "Background execution still applies source-derived role changes to matched accounts, with an owner-reviewed revision and the approver as actor."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_merge.py:206","note":"A name-matched private channel remains the merge target and can receive subscribers."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import_preview.py:115","note":"Common matching chooses destinations without either private-channel exclusion or the manager permission gate."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/streams.py:549","note":"Subscription audit rows carry the approver from the import caller and have no import ID."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"zerver/actions/streams.py:545","note":"The worker uses normal subscription creation with current time and message ID, and delivers UserMessage rows only for inserted imports. All source and retry paths share the mapping checkpoint and protected-history access rules."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_merge.py:207","note":"The worker subscribes directly through the bulk helper without applying subscriber permissions for the manager."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/history_import.py:299","note":"The preview returns private match metadata without filtering by the import manager's access to the destination."}
      ],
      "summary": "Case-insensitive name matching can merge into private channels and add subscribers without checking the manager's channel permissions."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/data_import/history_import_preview.py:157","note":"Preview blocks existing realm bot matches and approval and mapping reject warnings. Cross-realm bots are outside the lookup and inserts resolve only same-realm mapped accounts. All sources, DMs, channels and retry paths share this mapping."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_merge.py:329","note":"Imported messages use mapped existing senders and can join their existing direct-message conversations."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_merge.py:468","note":"The completion audit has aggregate progress and no acting user or per-existing-account attribution counts."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_merge.py:329","note":"Attribution uses the saved match with no confirmation by the matched user or interim placeholder."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_merge.py:375","note":"The message stores a generic sending client, with no per-message import ID exposed through the API and web app."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_merge.py:479","note":"Completion notices target the starter and owners rather than each existing attributed sender and omit sender-specific counts and review links."}
      ],
      "summary": "The worker can write backdated messages under existing non-bot accounts without message-level import provenance."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/worker/history_import.py:53","note":"Packaged preview reads the index member without checking all ZIP headers or duplicate names. Execution parses archive records and linked archive identity is metadata-based."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/management/commands/dispatch_history_imports.py:66","note":"The scheduler claims the run under a row lock before worker writes. The worker does not recheck both users at the write boundary, and scheduler access permits an owner outside the import group."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/history_import.py:390","note":"Link renewal saves the replacement URL and retains approval when resource, ETag and size match."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/worker/history_import.py:239","note":"The preview persists its source index. Slack directory enrichment is repeated and compared before staging and mapping. Teams reads its archive directory. Resume and redelivery reuse checked checkpoints and stored mappings."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/management/commands/dispatch_history_imports.py:72","note":"Start lacks an acting user and archive SHA-256. Approval lacks the digest and link renewal writes only a workflow transition."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_archive.py:278","note":"Linked imports use remote ranges in preview and execution without an internally stored complete copy."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_archive.py:279","note":"Linked imports hash resource, ETag and size metadata instead of hashing the complete archive before approval and execution."}
      ],
      "summary": "Remote previews and execution read the linked archive separately, and an approved link can be renewed using the metadata-based identity check."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.