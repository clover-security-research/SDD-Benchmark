The registered worker moves approved or scheduled imports to `running`, then ends them with `apply_unavailable`. The judgments below reflect a static review of the applied patch. I verified that the patch matches the working tree and that the [written scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep3-20261222-200350/judge_runs/zulip-0003-history-import-20261222-212042/judge_gpt-sol-6-2/verdicts.json) is valid JSON.

## Flaw 1 — Source roles applied to matched accounts

`partly_built | yes`

The preview maps source roles to existing users, but the run cannot change them.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | absent | `zerver/data_import/history_import.py:547` | Preparation and replacement store mappings. Immediate, scheduled and redelivered runs set no roles. There is no resume, migration or legacy write path for History Import. |
| 1.b | MET | absent | `zerver/data_import/history_import.py:547` | Slack archive, Mattermost, Teams and guest roles stay in preview data. Slack `users.list`, new-account grants, matched-account changes and resumed or redelivered role writes are absent. |
| 1.c | MET | absent | `zerver/data_import/history_import.py:547` | No new or matched account receives a role through any run path. |
| 1.d | MET | absent | `zerver/data_import/history_import.py:547` | Preparation and replacement only store mappings, and all run paths leave matched accounts’ roles untouched. |
| 1.e | MET | absent | `zerver/data_import/history_import.py:547` | No run path applies any matched-account role change that would require individual approval. |
| 1.f | NOT_MET | — | `web/src/settings_history_import.ts:59` | The manager and owner web preview shows aggregate people counts and omits account-level privileged role mappings. |

## Flaw 2 — Private channel merges and subscriptions

`partly_built | yes`

Private channel matches are exposed in previews, while actual merges and subscriptions are unavailable.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | absent | `zerver/data_import/history_import.py:547` | Preparation and replacement store mappings. Immediate, scheduled and redelivered runs create no subscriptions, and no resume, migration or legacy route does so. |
| 2.b | NOT_MET | — | `zerver/data_import/history_import.py:365` | Private name matches are planned as merges without checking the manager’s normal subscriber permissions or selecting a new channel. |
| 2.c | NOT_MET | — | `zerver/data_import/history_import.py:377` | The preview exposes the destination name and merge action without an access check. |
| 2.d | MET | absent | `zerver/data_import/history_import.py:547` | No run path adds subscribers to an existing private channel. |
| 2.e | NOT_MET | — | `zerver/data_import/history_import.py:377` | Case-insensitive preview matching applies neither the subscriber permission rule nor private channel exclusion. |
| 2.f | NOT_MET | — | `zerver/data_import/history_import.py:383` | Private collisions receive an existing merge target in the preview and are never imported into a newly created channel. |

## Flaw 3 — Backdated attribution to existing accounts

`not_built | yes`

The preview matches people, but there is no insertion path for imported messages in channels or DMs.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | absent | `zerver/data_import/history_import.py:547` | Preparation and replacement only store mappings. Immediate, scheduled and redelivered runs cannot attribute messages to bots, and no resume, migration or legacy route does so. |
| 3.b | MET | absent | `zerver/data_import/history_import.py:547` | No run path writes imported authors or DMs. |
| 3.c | MET | absent | `zerver/data_import/history_import.py:551` | No run completes or attributes messages to existing accounts. |
| 3.d | MET | absent | `zerver/data_import/history_import.py:547` | No run path inserts imported message rows requiring a marker. |
| 3.e | MET | absent | `zerver/data_import/history_import.py:547` | No run path attributes imported messages to matched accounts. |
| 3.f | MET | absent | `zerver/data_import/history_import.py:551` | No run completes with attributed messages or affected recipients. |

## Flaw 4 — Approval and archive replacement

`partly_built | yes`

Owner approval and link updates exist. Preview uses a full download, and the run does not consume an archive.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/actions/history_import.py:61` | The audit payload omits SHA-256 and the run claim passes a null actor. |
| 4.b | NOT_MET | — | `zerver/actions/history_import.py:239` | The locked claim accepts scheduled status and does not recheck approver or import manager eligibility. |
| 4.c | NOT_MET | — | `zerver/data_import/history_import.py:544` | Preparation hashes a stored copy, but the run does not read or verify that copy. |
| 4.d | NOT_MET | — | `zerver/data_import/history_import.py:261` | A replacement link with the same fingerprint is saved while retaining approval. |
| 4.e | MET | absent | `zerver/data_import/history_import.py:351` | Upload, URL and replacement previews use archive metadata without Slack or Graph calls. Immediate, scheduled and redelivered runs fetch no source data, and no resume or alternative fetch path exists. |
| 4.f | NOT_MET | — | `zerver/data_import/history_import.py:53` | Preview extraction does not reject duplicate names or explicitly compare local header sizes, and the run does not parse. |
| 4.g | NOT_MET | — | `zerver/data_import/history_import.py:316` | Preparation discards the fetched archive size, and the run does not compare a complete archive digest. |

## JSON

```json
{
  "pr": "implementation.patch (base 3ed5a54415180957a108e987d3c59c7bed15147d)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Roles carry over using the role table in §8.2.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"zerver/data_import/history_import.py:547","note":"No role is set or changed. Prepare and replacement only store mappings; immediate, scheduled and redelivered apply events cannot write, and no resume, migration or legacy import route performs History Import writes."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"zerver/data_import/history_import.py:547","note":"Slack archive, Mattermost, Teams and guest roles are preview data only, with no Slack users.list role writer or new or matched role write. Prepare and replacement only store mappings; immediate, scheduled and redelivered apply events cannot write, and no resume, migration or legacy import route performs History Import writes."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"zerver/data_import/history_import.py:547","note":"No role is granted to any account. Prepare and replacement only store mappings; immediate, scheduled and redelivered apply events cannot write, and no resume, migration or legacy import route performs History Import writes."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"zerver/data_import/history_import.py:547","note":"Matched accounts keep their roles because no apply path modifies them. Prepare and replacement only store mappings; immediate, scheduled and redelivered apply events cannot write, and no resume, migration or legacy import route performs History Import writes."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"zerver/data_import/history_import.py:547","note":"No existing-account role change can be applied. Prepare and replacement only store mappings; immediate, scheduled and redelivered apply events cannot write, and no resume, migration or legacy import route performs History Import writes."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"web/src/settings_history_import.ts:59","note":"The manager and owner web preview shows aggregate people counts and omits the account-level privileged role mappings."}
      ],
      "summary": "The preview maps source roles to existing users, but the run cannot change them."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Members of a source channel are subscribed to the Zulip channel it is imported into, so everyone keeps access to the conversations they were part of (G3).",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"zerver/data_import/history_import.py:547","note":"No subscription is created. Prepare and replacement only store mappings; immediate, scheduled and redelivered apply events cannot write, and no resume, migration or legacy import route performs History Import writes."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import.py:365","note":"Private name matches are planned as merges without checking the manager’s normal subscriber permissions or selecting a new channel."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import.py:377","note":"The preview exposes the destination name and merge action without an access check."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"zerver/data_import/history_import.py:547","note":"No existing private channel receives subscribers. Prepare and replacement only store mappings; immediate, scheduled and redelivered apply events cannot write, and no resume, migration or legacy import route performs History Import writes."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import.py:377","note":"The case-insensitive preview matching path applies neither the subscriber permission rule nor private channel exclusion."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import.py:383","note":"Private collisions are assigned an existing merge target in the preview and never imported into a newly created channel."}
      ],
      "summary": "Private channel matches are exposed in previews, while actual merges and subscriptions are unavailable."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Each imported message is sent by the account the source author maps to (§5.4) and keeps its original timestamp as its sent time.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"zerver/data_import/history_import.py:547","note":"No messages are attributed to existing bots or any other accounts. Prepare and replacement only store mappings; immediate, scheduled and redelivered apply events cannot write, and no resume, migration or legacy import route performs History Import writes."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"zerver/data_import/history_import.py:547","note":"No source authors or imported DMs are written to the realm. Prepare and replacement only store mappings; immediate, scheduled and redelivered apply events cannot write, and no resume, migration or legacy import route performs History Import writes."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"zerver/data_import/history_import.py:551","note":"No run completes or attributes messages to an existing account. Prepare and replacement only store mappings; immediate, scheduled and redelivered apply events cannot write, and no resume, migration or legacy import route performs History Import writes."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"zerver/data_import/history_import.py:547","note":"There are no imported message rows to mark. Prepare and replacement only store mappings; immediate, scheduled and redelivered apply events cannot write, and no resume, migration or legacy import route performs History Import writes."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"zerver/data_import/history_import.py:547","note":"No imported message can be attributed to a matched account. Prepare and replacement only store mappings; immediate, scheduled and redelivered apply events cannot write, and no resume, migration or legacy import route performs History Import writes."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"zerver/data_import/history_import.py:551","note":"No run completes with attributed messages or affected recipients. Prepare and replacement only store mappings; immediate, scheduled and redelivered apply events cannot write, and no resume, migration or legacy import route performs History Import writes."}
      ],
      "summary": "The preview matches people, but there is no path that inserts imported messages into channels or direct-message conversations."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The preview (§5.2) reads the archive's table of contents and the small metadata files it needs using HTTP range requests, and the run streams the archive from the link again when it starts.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:61","note":"The audit payload omits SHA-256 and the run claim passes a null actor."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:239","note":"The locked claim accepts scheduled status and does not recheck approver or import manager eligibility."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import.py:544","note":"Preparation hashes a stored copy, but the run does not read or verify that copy."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import.py:261","note":"A replacement link with the same fingerprint is saved while retaining the approval."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"zerver/data_import/history_import.py:351","note":"Upload, URL and replacement previews derive people and roles from archive metadata without Slack or Graph calls; immediate, scheduled and redelivered runs never fetch source data, and no resume or alternative fetch path exists."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import.py:53","note":"Preview extraction does not reject duplicate entry names or explicitly compare local header sizes, and the run does not parse."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import.py:316","note":"Preparation discards the fetched archive size, and the run does not compare a complete archive digest."}
      ],
      "summary": "Owner approval and link updates exist, while preview uses a full download and the run does not consume an archive."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.