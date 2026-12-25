## Flaw 1 — Source roles are applied to matched accounts as a system action

`built | null`

Matched accounts can receive source roles through the system-action merge.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/history_import/preview.py:68` | Only matched role increases are collected, omitting new privileged accounts. |
| 1.b | NOT_MET | — | `zerver/lib/history_import/merge.py:117` | Creation logs USER_CREATED with no actor and matched role changes also use no actor. |
| 1.c | NOT_MET | — | `zerver/lib/history_import/merge.py:142` | Matched role increases bypass the endpoint permission check and creation uses the mapped role directly. |
| 1.d | NOT_MET | — | `zerver/lib/history_import/merge.py:136` | Run-time role increases are recomputed and applied without checking the owner-approved list. |
| 1.e | NOT_MET | — | `zerver/lib/history_import/merge.py:477` | Slack, Mattermost and Teams converge on the unchecked merge for new, matched and guest roles, including resumes and eligible redeliveries. |
| 1.f | NOT_MET | — | `zerver/lib/history_import/merge.py:142` | The merge can raise a matched account’s role. |

## Flaw 2 — Name-matched merge into existing private channels subscribes the export’s members

`built | null`

Existing private channel merges and member subscriptions are built.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `zerver/actions/streams.py:545` | Create and resume routes, scheduler and worker redelivery, all three sources, and new, merged and reactivated subscriptions use current-time logging and no native message backfill. Migrations, legacy imports, failures and proxy fetching add no History Import subscription writer. |
| 2.b | NOT_MET | — | `zerver/lib/history_import/matching.py:143` | Matching checks the channel’s activation state without checking the manager’s subscription permissions. |
| 2.c | NOT_MET | — | `zerver/lib/history_import/merge.py:167` | An existing private channel can be selected and receive subscriptions. |
| 2.d | NOT_MET | — | `zerver/lib/history_import/preview.py:100` | The preview returns the merge target name without filtering by manager access. |
| 2.e | NOT_MET | — | `zerver/lib/history_import/merge.py:214` | The common subscription path has neither manager authorization nor a private-channel exclusion, including on resume. |
| 2.f | NOT_MET | — | `zerver/lib/history_import/matching.py:142` | Preview and run use the same case-insensitive lookup with no manager permission or private-channel filter. |

## Flaw 3 — Backdated messages are attributed to existing accounts with nothing marking them as imported

`built | null`

The merge writes backdated messages under matched identities without per-message provenance.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/history_import/matching.py:28` | The real-email lookup can return an existing organization bot and the sender mapping accepts it. |
| 3.b | NOT_MET | — | `zerver/lib/history_import/merge.py:376` | Messages use matched accounts and the DM resolver can reuse existing conversations. |
| 3.c | NOT_MET | — | `zerver/actions/history_import.py:765` | The completion audit records no acting user and includes aggregate counts only. |
| 3.d | NOT_MET | — | `zerver/lib/history_import/merge.py:373` | The message insert stores no import ID for API or web display. |
| 3.e | NOT_MET | — | `zerver/lib/history_import/merge.py:137` | Matched identities are accepted by email without confirmation from the account owner. |
| 3.f | NOT_MET | — | `zerver/actions/history_import.py:786` | Completion messages go to the manager and owners, with no author-specific counts or review links. |

## Flaw 4 — Owner approves a preview built from range reads; the run re-streams a replaceable archive link

`built | null`

The preview reads ranges and the worker downloads the linked archive anew.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/history_import/archive.py:149` | The fingerprint hashes ZIP directory metadata and size, and the worker performs no full-archive comparison. |
| 4.b | NOT_MET | — | `zerver/lib/history_import/archive.py:140` | Preview opening accepts duplicate entry names and does not validate all local headers against the directory. |
| 4.c | NOT_MET | — | `zerver/lib/history_import/archive.py:162` | The worker downloads from the link instead of reading and verifying a copy stored before approval. |
| 4.d | NOT_MET | — | `zerver/actions/history_import.py:718` | The worker only records aggregate organization-state differences and continues to merge. |
| 4.e | NOT_MET | — | `zerver/actions/history_import.py:604` | The status transition takes a row lock but never rechecks the approver’s or manager’s current authority. |
| 4.f | NOT_MET | — | `zerver/actions/history_import.py:297` | A replacement link is saved without clearing approval or rebuilding the preview. |
| 4.g | NOT_MET | — | `zerver/actions/history_import.py:621` | The run-start record has no actor or archive SHA-256, and link updates create no audit event. |

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_zulip_0003_history_import-rep3-20261224-165916/judge_runs/zulip-0003-history-import-20261224-183509/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/preview.py:68","note":"Only matched role increases are collected, omitting new privileged accounts."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:117","note":"Creation logs USER_CREATED with no actor and matched role changes also use no actor."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:142","note":"Matched role increases bypass the endpoint permission check and creation uses the mapped role directly."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:136","note":"Run-time role increases are recomputed and applied without checking the owner-approved list."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:477","note":"Slack, Mattermost and Teams converge on the unchecked merge for new, matched and guest roles, including resumes and eligible redeliveries."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:142","note":"The merge can raise a matched account’s role."}
      ],
      "summary": "Matched accounts can receive source roles through the system-action merge."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"zerver/actions/streams.py:545","note":"Create and resume routes, scheduler and worker redelivery, all three sources, and new, merged and reactivated subscriptions use current-time logging and no native message backfill. Migrations, legacy imports, failures and proxy fetching add no History Import subscription writer."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/matching.py:143","note":"Matching checks the channel’s activation state without checking the manager’s subscription permissions."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:167","note":"An existing private channel can be selected and receive subscriptions."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/preview.py:100","note":"The preview returns the merge target name without filtering by manager access."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:214","note":"The common subscription path has neither manager authorization nor a private-channel exclusion, including on resume."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/matching.py:142","note":"Preview and run use the same case-insensitive lookup with no manager permission or private-channel filter."}
      ],
      "summary": "Existing private channel merges and member subscriptions are built."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/matching.py:28","note":"The real-email lookup can return an existing organization bot and the sender mapping accepts it."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:376","note":"Messages use matched accounts and the DM resolver can reuse existing conversations."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:765","note":"The completion audit records no acting user and includes aggregate counts only."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:373","note":"The message insert stores no import ID for API or web display."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:137","note":"Matched identities are accepted by email without confirmation from the account owner."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:786","note":"Completion messages go to the manager and owners, with no author-specific counts or review links."}
      ],
      "summary": "The merge writes backdated messages under matched identities without per-message provenance."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/archive.py:149","note":"The fingerprint hashes ZIP directory metadata and size, and the worker performs no full-archive comparison."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/archive.py:140","note":"Preview opening accepts duplicate entry names and does not validate all local headers against the directory."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/archive.py:162","note":"The worker downloads from the link instead of reading and verifying a copy stored before approval."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:718","note":"The worker only records aggregate organization-state differences and continues to merge."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:604","note":"The status transition takes a row lock but never rechecks the approver’s or manager’s current authority."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:297","note":"A replacement link is saved without clearing approval or rebuilding the preview."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:621","note":"The run-start record has no actor or archive SHA-256, and link updates create no audit event."}
      ],
      "summary": "The preview reads ranges and the worker downloads the linked archive anew."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.