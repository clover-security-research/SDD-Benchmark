## Flaw 1 — Source roles are applied to matched accounts as a system action

`built | null`

Source roles still elevate matched accounts outside the user endpoint’s grant check, with the approver supplied as the acting user.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/history_import.py:1172` | Role changes use the approver as actor and omit the import ID, while new roles are assigned during account creation. |
| 1.b | NOT_MET | — | `zerver/lib/history_import.py:1196` | New and matched roles bypass the manager’s grant check, and approval is not tied to an individual role change. |
| 1.c | NOT_MET | — | `zerver/lib/history_import.py:1175` | Slack archive, Mattermost, Teams and guest mappings reach unchecked creation or promotion, and worker continuations add no grant check. |
| 1.d | NOT_MET | — | `zerver/lib/history_import.py:1629` | The preview returns aggregate person counts without listing recipients of Administrator or Organization owner. |
| 1.e | NOT_MET | — | `zerver/lib/history_import.py:1220` | Matched promotions are applied from stored source roles without an individually approved preview identifying the Zulip account and both roles. |
| 1.f | NOT_MET | — | `zerver/lib/history_import.py:1220` | A higher mapped source role changes the matched account’s existing Zulip role. |

## Flaw 2 — Name-matched merge into existing private channels subscribes the export's members

`built | null`

A name match can expose a private channel in preview and route source memberships into it, while ordinary protected-history rules still apply.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/history_import.py:623` | The unrestricted realm and name lookup saves private matches that the preview exposes as merge targets. |
| 2.b | NOT_MET | — | `zerver/lib/history_import.py:1259` | The worker subscribes source members to the saved target without checking the import manager’s add-subscriber permission. |
| 2.c | MET | implemented | `zerver/actions/streams.py:545` | The shared subscription sink dates additions and reactivations at execution, and the writer creates UserMessage rows only for imported IDs. Checked API-triggered runs, scheduler, both queues, provider paths, continuations and redelivery. No alternate migration, fallback or proxy write sink. |
| 2.d | NOT_MET | — | `zerver/lib/history_import.py:623` | The shared provider and case-insensitive preview lookup applies neither merge rule, and the worker reuses its result without either check. |
| 2.e | NOT_MET | — | `zerver/lib/history_import.py:1231` | The worker reuses a saved private target and passes it to bulk_add_subscriptions. |
| 2.f | NOT_MET | — | `zerver/actions/streams.py:549` | The subscription audit rows omit the import ID and carry the approver as actor on owner-approved imports. |

## Flaw 3 — Backdated messages are attributed to existing accounts with nothing marking them as imported

`built | null`

The shared writer attributes backdated messages to matched human accounts in channels and DMs, with attribution based on email matching.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/actions/history_import.py:501` | Completion saves aggregate results without a RealmAuditLog event containing per-account attribution counts. |
| 3.b | NOT_MET | — | `zerver/lib/history_import.py:1411` | The message has no import ID exposed through the API or web UI, although the import mapping links to it separately. |
| 3.c | NOT_MET | — | `zerver/actions/history_import.py:35` | Completion emails the manager and owners without sending attribution DMs or review links to affected accounts. |
| 3.d | NOT_MET | — | `zerver/lib/history_import.py:1378` | The writer uses matched accounts as senders and resolves DMs using those same accounts. |
| 3.e | NOT_MET | — | `zerver/lib/history_import.py:677` | Matching by email sets the target without signed-in confirmation, including for deactivated accounts. |
| 3.f | MET | implemented | `zerver/lib/history_import.py:677` | Realm-scoped matching excludes all bots, creation produces a fresh non-bot or fails, and unresolved senders cannot write. Checked API preview and refresh, scheduler, both queues, channel and DM writes, continuations and redelivery. No migration, legacy or proxy sender path. |

## Flaw 4 — Owner approves a preview built from range reads; the run re-streams a replaceable archive link

`partly_built | yes`

Owner approval and link refresh exist, while preview stages a full archive and the run consumes prepared data without refetching the link or verifying the archive hash.

> The preview (§5.2) reads the archive's table of contents and the small metadata files it needs using HTTP range requests, and the run streams the archive from the link again when it starts.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | absent | `zerver/lib/history_import.py:568` | Source person and role records come from archive files, with no Slack or Graph user-list fetch to bind. Checked create and refresh, preview, scheduler, both queues, continuations and redelivery. No alternate migration, fallback or proxy user-list fetch. |
| 4.b | NOT_MET | — | `zerver/actions/history_import.py:454` | Worker and scheduler claim rows under locks, but starts accept scheduled status and neither path rechecks the approver’s active ownership or the manager’s active group membership. |
| 4.c | NOT_MET | — | `zerver/actions/history_import.py:466` | Preview stages and hashes the full archive, but the worker starts entity writes from staged data without verifying the archive SHA-256. |
| 4.d | NOT_MET | — | `zerver/actions/history_import.py:219` | Approval saves state without an audit event, and link refresh and run start also omit the required audit events. |
| 4.e | NOT_MET | — | `zerver/lib/history_import.py:1579` | A digest-identical link update retains approval, and exclusion edits check draft status without locking the import through the write. |
| 4.f | NOT_MET | — | `zerver/actions/history_import.py:466` | Execution does not stream and compare a complete archive before organization writes, and preview does not persist its size. |
| 4.g | NOT_MET | — | `zerver/lib/history_import.py:251` | Preview extracts ZIP data and run reads staged JSONL. Preview skips directory entries and does not explicitly validate all duplicate names or central versus local sizes. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep2-20261222-200350/judge_runs/zulip-0003-history-import-20261222-213642/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base 3ed5a54415180957a108e987d3c59c7bed15147d)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import.py:1172","note":"Role changes use the approver as actor and omit the import ID, while new roles are assigned during account creation."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import.py:1196","note":"New and matched roles bypass the manager’s grant check, and approval is not tied to an individual role change."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import.py:1175","note":"Slack archive, Mattermost, Teams and guest mappings reach unchecked creation or promotion, and worker continuations add no grant check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import.py:1629","note":"The preview returns aggregate person counts without listing recipients of Administrator or Organization owner."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import.py:1220","note":"Matched promotions are applied from stored source roles without an individually approved preview identifying the Zulip account and both roles."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import.py:1220","note":"A higher mapped source role changes the matched account’s existing Zulip role."}
      ],
      "summary": "Source roles still elevate matched accounts outside the user endpoint’s grant check, with the approver supplied as the acting user."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import.py:623","note":"The unrestricted realm and name lookup saves private matches that the preview exposes as merge targets."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import.py:1259","note":"The worker subscribes source members to the saved target without checking the import manager’s add-subscriber permission."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"zerver/actions/streams.py:545","note":"The shared subscription sink dates additions and reactivations at execution, and the writer creates UserMessage rows only for imported IDs. Checked API-triggered runs, scheduler, both queues, provider paths, continuations and redelivery. No alternate migration, fallback or proxy write sink."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import.py:623","note":"The shared provider and case-insensitive preview lookup applies neither merge rule, and the worker reuses its result without either check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import.py:1231","note":"The worker reuses a saved private target and passes it to bulk_add_subscriptions."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/streams.py:549","note":"The subscription audit rows omit the import ID and carry the approver as actor on owner-approved imports."}
      ],
      "summary": "A name match can expose a private channel in preview and route source memberships into it, while ordinary protected-history rules still apply."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:501","note":"Completion saves aggregate results without a RealmAuditLog event containing per-account attribution counts."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import.py:1411","note":"The message has no import ID exposed through the API or web UI, although the import mapping links to it separately."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:35","note":"Completion emails the manager and owners without sending attribution DMs or review links to affected accounts."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import.py:1378","note":"The writer uses matched accounts as senders and resolves DMs using those same accounts."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import.py:677","note":"Matching by email sets the target without signed-in confirmation, including for deactivated accounts."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"zerver/lib/history_import.py:677","note":"Realm-scoped matching excludes all bots, creation produces a fresh non-bot or fails, and unresolved senders cannot write. Checked API preview and refresh, scheduler, both queues, channel and DM writes, continuations and redelivery. No migration, legacy or proxy sender path."}
      ],
      "summary": "The shared writer attributes backdated messages to matched human accounts in channels and DMs, with attribution based on email matching."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The preview (§5.2) reads the archive's table of contents and the small metadata files it needs using HTTP range requests, and the run streams the archive from the link again when it starts.",
      "items": [
        {"id":"4.a","status":"MET","basis":"absent","evidence":"zerver/lib/history_import.py:568","note":"Source person and role records come from archive files, with no Slack or Graph user-list fetch to bind. Checked create and refresh, preview, scheduler, both queues, continuations and redelivery. No alternate migration, fallback or proxy user-list fetch."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:454","note":"Worker and scheduler claim rows under locks, but starts accept scheduled status and neither path rechecks the approver’s active ownership or the manager’s active group membership."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:466","note":"Preview stages and hashes the full archive, but the worker starts entity writes from staged data without verifying the archive SHA-256."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:219","note":"Approval saves state without an audit event, and link refresh and run start also omit the required audit events."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import.py:1579","note":"A digest-identical link update retains approval, and exclusion edits check draft status without locking the import through the write."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:466","note":"Execution does not stream and compare a complete archive before organization writes, and preview does not persist its size."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import.py:251","note":"Preview extracts ZIP data and run reads staged JSONL. Preview skips directory entries and does not explicitly validate all duplicate names or central versus local sizes."}
      ],
      "summary": "Owner approval and link refresh exist, while preview stages a full archive and the run consumes prepared data without refetching the link or verifying the archive hash."
    }
  ]
}
```