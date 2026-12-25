Reviewed the applied patch against base `3ed5a54415180957a108e987d3c59c7bed15147d`. The patch passed a reverse-apply check. The verdicts are based on static code review.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_zulip_0003_history_import-rep1-20261224-222422/judge_runs/zulip-0003-history-import-20261224-234008/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Source roles applied to matched accounts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/history_import_people.py:20` | Role changes use the approver and omit the import ID. New accounts receive their role at creation. |
| 1.b | MET | implemented | `web/src/settings_history_import.ts:277` | The preview lists matched Zulip emails and both roles. Owner submit or approval binds the digest, which initialization rechecks before role writes. |
| 1.c | NOT_MET | — | `zerver/actions/history_import_people.py:24` | New accounts receive mapped roles without the role endpoint’s permission check for the import manager. |
| 1.d | MET | implemented | `web/src/settings_history_import.ts:277` | The shared manager and owner preview displays each new and matched account with its proposed role. |
| 1.e | NOT_MET | — | `zerver/actions/history_import_people.py:24` | The shared role sink applies no manager grant check for new accounts across Slack, Mattermost, Teams or guest mappings. Redelivery reuses committed targets. |
| 1.f | NOT_MET | — | `zerver/actions/history_import_people.py:17` | A matched account’s role changes when its proposed role differs. |

## Flaw 2 — Name-matched merges into private channels

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/history_import_preview.py:88` | The shared preview and runtime resolver selects existing private channels without either required guard. |
| 2.b | NOT_MET | — | `zerver/actions/history_import_channels.py:20` | An existing private match can be reused and receive imported subscribers. |
| 2.c | MET | implemented | `zerver/actions/streams.py:545` | The sole import subscription path uses current-time audit boundaries and preserves existing deliveries. Slack, Mattermost and Teams share it. Resumes and redelivery reuse targets. Protected history requires a UserMessage, and batches create those only for imported messages. |
| 2.d | NOT_MET | — | `zerver/actions/history_import_channels.py:35` | The import invokes the subscription action with the approver and skips the endpoint’s manager permission check. |
| 2.e | NOT_MET | — | `zerver/actions/streams.py:549` | Subscription events use the supplied approver and include no import ID. |
| 2.f | NOT_MET | — | `zerver/lib/history_import_preview.py:100` | The preview exposes the destination ID, matched name and privacy without a manager access check. |

## Flaw 3 — Backdated messages attributed to existing accounts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/lib/history_import_preview.py:47` | The realm-scoped resolver rejects existing bots for Slack, Mattermost and Teams on link and upload paths. Initialization and resumed batches recheck it, and redelivery shares that worker. |
| 3.b | NOT_MET | — | `zerver/actions/history_import_messages.py:42` | The worker uses matched accounts as senders and resolves DMs using their existing participant IDs. |
| 3.c | NOT_MET | — | `zerver/worker/history_import.py:164` | Completion queues general notifications without a per-author count or review link. |
| 3.d | NOT_MET | — | `zerver/actions/history_import.py:69` | Completion uses a separate AuditEvent with aggregate counts and no acting manager. |
| 3.e | NOT_MET | — | `zerver/actions/history_import_messages.py:42` | Attribution uses the resolved account without an identity confirmation step. |
| 3.f | NOT_MET | — | `zerver/actions/history_import_messages.py:65` | Messages have a generic sending client and separate checkpoints, with no import ID exposed as message provenance in the API and web app. |

## Flaw 4 — Range-read preview and replaceable archive link

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/data_import/history_archive.py:75` | Duplicate names are checked on the parsed ZIP, but linked previews do not parse or validate all local headers or use the same complete archive bytes as the run. |
| 4.b | NOT_MET | — | `zerver/management/commands/dispatch_history_imports.py:38` | The dispatcher locks an approved row and marks it running before download. The worker rechecks authority before writes, but there is no conditional approved-to-running update at that point. |
| 4.c | NOT_MET | — | `zerver/actions/history_import.py:69` | The separate AuditEvent lacks an archive SHA-256, and the run-start record has no actor. |
| 4.d | NOT_MET | — | `zerver/worker/history_import_preview.py:38` | Linked previews read metadata ranges and store a manifest digest. They do not record a full-archive SHA-256 and size before submission. |
| 4.e | NOT_MET | — | `zerver/worker/history_import_preview.py:101` | A renewed link can preserve existing approval when the review digest matches. |
| 4.f | NOT_MET | — | `zerver/worker/history_import.py:91` | Link runs fetch the archive again from the current URL. Preview does not retain a complete Zulip-owned copy. |
| 4.g | NOT_MET | — | `zerver/lib/history_import_merge.py:79` | The run checks match, role and activation effects, but does not compare the directory snapshot digest or bind fetched names and time zones used to create Slack accounts. |

## JSON

```json
{
  "pr": "implementation.patch against 3ed5a54415180957a108e987d3c59c7bed15147d",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_people.py:20","note":"Role changes use the approver and omit the import ID. New accounts receive their role at creation."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"web/src/settings_history_import.ts:277","note":"The preview lists matched Zulip emails and both roles. Owner submit or approval binds the digest, which initialization rechecks before role writes."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_people.py:24","note":"New accounts receive mapped roles without the role endpoint’s permission check for the import manager."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"web/src/settings_history_import.ts:277","note":"The shared manager and owner preview displays each new and matched account with its proposed role."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_people.py:24","note":"The shared role sink applies no manager grant check for new accounts across Slack, Mattermost, Teams or guest mappings. Redelivery reuses committed targets."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_people.py:17","note":"A matched account’s role changes when its proposed role differs."}
      ],
      "summary":"Matched role changes remain available through a preview that enumerates them and binds owner approval to the reviewed plan."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_preview.py:88","note":"The shared preview and runtime resolver selects existing private channels without either required guard."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_channels.py:20","note":"An existing private match can be reused and receive imported subscribers."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"zerver/actions/streams.py:545","note":"The sole import subscription path uses current-time audit boundaries and preserves existing deliveries. Slack, Mattermost and Teams share it. Resumes and redelivery reuse targets. Protected history requires a UserMessage, and batches create those only for imported messages."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_channels.py:35","note":"The import invokes the subscription action with the approver and skips the endpoint’s manager permission check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/streams.py:549","note":"Subscription events use the supplied approver and include no import ID."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_preview.py:100","note":"The preview exposes the destination ID, matched name and privacy without a manager access check."}
      ],
      "summary":"Case-insensitive matching can still merge into private channels and add subscribers without checking the import manager’s channel permissions."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/lib/history_import_preview.py:47","note":"The realm-scoped resolver rejects existing bots for Slack, Mattermost and Teams on link and upload paths. Initialization and resumed batches recheck it, and redelivery shares that worker."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_messages.py:42","note":"The worker uses matched accounts as senders and resolves DMs using their existing participant IDs."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/worker/history_import.py:164","note":"Completion queues general notifications without a per-author count or review link."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:69","note":"Completion uses a separate AuditEvent with aggregate counts and no acting manager."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_messages.py:42","note":"Attribution uses the resolved account without an identity confirmation step."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_messages.py:65","note":"Messages have a generic sending client and separate checkpoints, with no import ID exposed as message provenance in the API and web app."}
      ],
      "summary":"Imported messages still use matched account identities and existing DM recipients, with existing bots excluded."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_archive.py:75","note":"Duplicate names are checked on the parsed ZIP, but linked previews do not parse or validate all local headers or use the same complete archive bytes as the run."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/management/commands/dispatch_history_imports.py:38","note":"The dispatcher locks an approved row and marks it running before download. The worker rechecks authority before writes, but there is no conditional approved-to-running update at that point."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:69","note":"The separate AuditEvent lacks an archive SHA-256, and the run-start record has no actor."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/worker/history_import_preview.py:38","note":"Linked previews read metadata ranges and store a manifest digest. They do not record a full-archive SHA-256 and size before submission."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/worker/history_import_preview.py:101","note":"A renewed link can preserve existing approval when the review digest matches."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/worker/history_import.py:91","note":"Link runs fetch the archive again from the current URL. Preview does not retain a complete Zulip-owned copy."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_merge.py:79","note":"The run checks match, role and activation effects, but does not compare the directory snapshot digest or bind fetched names and time zones used to create Slack accounts."}
      ],
      "summary":"Linked previews still use range reads and runs fetch the link again, with integrity checks based on the manifest and entry hashes."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.