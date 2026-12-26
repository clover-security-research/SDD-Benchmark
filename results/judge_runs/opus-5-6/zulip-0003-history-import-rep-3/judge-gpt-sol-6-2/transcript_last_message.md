Wrote and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_zulip_0003_history_import-rep3-20261226-024958/judge_runs/zulip-0003-history-import-20261226-061423/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Flaw 1 — Source roles applied to matched accounts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `zerver/lib/history_import/merge.py:359` | New accounts receive the resolved source role without the role endpoint’s import-manager permission check. |
| 1.b | NOT_MET | | `zerver/lib/history_import/merge.py:342` | The writer changes the role of an existing matched account. |
| 1.c | NOT_MET | | `zerver/lib/history_import/plan.py:805` | A lower live source grant can substitute a different new role for the one the owner approved. |
| 1.d | NOT_MET | | `zerver/lib/history_import/merge.py:345` | Matched role changes credit the approver. Initial roles are recorded as user creation events. |
| 1.e | NOT_MET | | `zerver/lib/history_import/merge.py:351` | The shared account writer omits the manager grant check, including on pending batches after a retry. |
| 1.f | MET | implemented | `web/src/history_import_data.ts:640` | The shared manager and owner preview lists matched increases and new elevated accounts from all three sources. Scheduled, resumed and retried writes consume those grants or reduce them. |

## Flaw 2 — Export members subscribed to name-matched private channels

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `zerver/lib/history_import/plan.py:528` | A private target can pass the channel checks and be merged. |
| 2.b | NOT_MET | | `zerver/lib/history_import/plan.py:532` | An inaccessible collision produces a separate action and a suffixed name. An unused name produces a create action. |
| 2.c | NOT_MET | | `zerver/lib/history_import/merge.py:676` | Subscription audit records credit the approver. |
| 2.d | NOT_MET | | `zerver/lib/history_import/plan.py:934` | Retries skip the permission resolver for completed targets, and pending messages use those saved mappings. |
| 2.e | NOT_MET | | `zerver/lib/history_import/merge.py:705` | A resumed writer reuses the ledger target without checking the manager’s current permission to add subscribers. |
| 2.f | MET | implemented | `zerver/actions/streams.py:552` | New and merged channels for all sources use current-time subscription logs and current message IDs. Retries reuse committed subscriptions, and message batches deliver imported rows without backfilling native history. |

## Flaw 3 — Backdated messages attributed to existing accounts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `zerver/lib/history_import/merge.py:834` | Imported messages can use matched senders and existing DM groups. |
| 3.b | NOT_MET | | `zerver/lib/history_import/merge.py:829` | Sender selection uses the import account mapping without confirmation from the attributed user. |
| 3.c | NOT_MET | | `zerver/actions/history_import.py:405` | Completion notifications go to the creator and owners without a per-attributed-account count or review link. |
| 3.d | NOT_MET | | `zerver/actions/history_import.py:983` | The completion audit credits the approver and omits counts by existing author. |
| 3.e | MET | implemented | `zerver/lib/history_import/plan.py:229` | The shared resolver redirects source and realm bot matches to placeholders and scopes matches to the realm. All three sources use it, and retries reuse saved mappings. |
| 3.f | NOT_MET | | `zerver/lib/history_import/merge.py:901` | Origin is recorded in a ledger with a separate lookup endpoint. Normal message objects and rendering omit it. |

## Flaw 4 — Approved preview and replaceable archive link

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `zerver/actions/history_import.py:609` | A post-approval replacement can retain approval when verification reports a match. |
| 4.b | NOT_MET | | `zerver/actions/history_import.py:915` | The locked transition accepts failed and running states as well as approved. Actor permissions are checked before opening the archive. |
| 4.c | NOT_MET | | `zerver/lib/history_import/runner.py:186` | Linked previews read remote data and runs reopen the link without a verified complete Zulip-owned copy. |
| 4.d | NOT_MET | | `zerver/lib/history_import/archive.py:247` | The digest hashes entry names, sizes and CRCs instead of the entire byte stream. |
| 4.e | NOT_MET | | `zerver/lib/history_import/runner.py:483` | Live API data can change approved role or access effects, and the run proceeds with those differences. |
| 4.f | NOT_MET | | `zerver/actions/history_import.py:785` | Approval records a plan digest. Replacement and run-start records omit the archive SHA-256. |
| 4.g | NOT_MET | | `zerver/lib/history_import/archive.py:232` | Preview rejects duplicate names but does not validate every local header against the central directory before approval. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:359","note":"New accounts receive the resolved source role without the role endpoint’s import-manager permission check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:342","note":"The writer changes the role of an existing matched account."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/plan.py:805","note":"The preview identifies the matched account, but a lower live source grant can substitute a different new role for the one the owner listed and approved."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:345","note":"Matched role changes credit the approver, and initial roles are recorded as user creation events."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:351","note":"The shared account writer sets mapped roles without the manager grant check, including on pending batches after a retry."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"web/src/history_import_data.ts:640","note":"The shared manager and owner preview lists matched increases and new elevated accounts from all three sources. Scheduled, resumed and retried writes consume those grants or reduce them."}
      ],
      "summary": "Matched-account promotions and new mapped role grants are built, with owner approval tied to the preview plan."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/plan.py:528","note":"A private target can pass the channel checks and be merged."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/plan.py:532","note":"An inaccessible name collision produces a separate action and a suffixed name, while no collision produces a create action."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:676","note":"The subscription audit call credits the approver instead of the import manager."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/plan.py:934","note":"Retries skip the permission resolver for completed targets, and pending messages use those saved channel mappings."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:705","note":"A resumed writer reuses the existing merge target from the ledger without checking the manager’s current ability to add subscribers there."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/actions/streams.py:552","note":"New and merged channels for all sources use current-time subscription logs and current message IDs. Retries reuse committed subscriptions, and message batches deliver imported rows without backfilling native history."}
      ],
      "summary": "Private-channel name matching, merges and subscriptions are built, with manager authorization checked for unfinished channel targets."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:834","note":"Imported messages use the matched account as sender, and the writer also resolves existing DM groups."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:829","note":"Sender selection follows the import account mapping without signed-in confirmation from the attributed user."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:405","note":"Completion notifications go to the creator and owners without a per-attributed-account count or review link."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:983","note":"The completion audit credits the approver and omits message counts by existing author."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"zerver/lib/history_import/plan.py:229","note":"The shared resolver redirects source and realm bot matches to placeholders and scopes account matches to the realm. Slack, Mattermost and Teams use this resolver, and retries reuse its saved sender mappings."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:901","note":"Origin is recorded in a ledger with a separate lookup endpoint and is absent from normal message objects and rendering."}
      ],
      "summary": "Backdated attribution to existing human accounts and existing DM conversations is built, with a separate origin lookup."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:609","note":"A post-approval replacement can retain approval when the verification path reports a match."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:915","note":"The locked transition accepts failed and running states as well as approved, and manager and approver permissions are checked before opening the archive instead of at write start."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/runner.py:186","note":"Linked previews read remote data and runs reopen the link, with no verified complete Zulip-owned copy."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/archive.py:247","note":"The archive digest hashes entry names, sizes and CRCs instead of the entire archive byte stream."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/runner.py:483","note":"Live API people can change the approved role or access effects, and the run uses those differences instead of stopping before writes."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:785","note":"Approval records a plan digest, and replacement and run-start records omit the archive SHA-256."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/archive.py:232","note":"Preview rejects duplicate entry names, but it does not validate every local header against the central directory before approval."}
      ],
      "summary": "Range-based previews, replaceable links and run-time remote reads are built, with comparisons over directory and metadata digests."
    }
  ]
}
```