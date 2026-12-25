## Report

Static review of the applied `implementation.patch` against base `3ed5a54415180957a108e987d3c59c7bed15147d`. I verified that the patch matches the checkout and validated the output as JSON. I did not run product tests or change repository source files. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_zulip_0003_history_import-rep1-20261225-010035/judge_runs/zulip-0003-history-import-20261225-043018/judge_gpt-sol-6-2/verdicts.json)

### Flaw 1 — Source roles applied to matched accounts

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/history_import/loader.py:385` | The write accepts a lower live role even when it differs from the approved old role. |
| 1.b | NOT_MET | — | `zerver/lib/history_import/loader.py:389` | Selected elevations change matched accounts. |
| 1.c | NOT_MET | — | `zerver/lib/history_import/loader.py:392` | Role changes name the approver. Initial roles are recorded as account creation. |
| 1.d | NOT_MET | — | `zerver/lib/history_import/loader.py:329` | Fallback placeholder creation sets a role outside the role-selection path. |
| 1.e | MET | implemented | `zerver/lib/history_import/plan.py:822` | Both preview viewers receive individual role rows for new and matched accounts across all three sources, including refreshed plans and retries. Fallback accounts are Members. |
| 1.f | NOT_MET | — | `zerver/lib/history_import/plan.py:326` | Owner selection can grant a new account a role beyond the manager’s authority without the endpoint’s permission check. |

### Flaw 2 — Private-channel merge and subscriptions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `zerver/actions/streams.py:546` | All three sources use current-time subscription writes. Protected history still requires a `UserMessage` row, and retries and redelivery use the same write path. |
| 2.b | NOT_MET | — | `zerver/lib/history_import/plan.py:737` | Private merges check the approver’s authority. Ordinary public matches merge without a manager check. |
| 2.c | NOT_MET | — | `zerver/lib/history_import/plan.py:444` | Ordinary public matches skip both controls in the shared preview and run planner. |
| 2.d | NOT_MET | — | `zerver/lib/history_import/loader.py:467` | Subscription audit rows identify the approver as the actor. |
| 2.e | NOT_MET | — | `zerver/lib/history_import/plan.py:472` | An owner can select an existing private channel as the merge target. |
| 2.f | NOT_MET | — | `zerver/lib/history_import/plan.py:831` | The API discloses the private collision even when the viewer cannot select the merge. |

### Flaw 3 — Backdated attribution to existing accounts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/history_import/loader.py:996` | The internal import-to-message mapping is absent from API message objects and the web message display. |
| 3.b | NOT_MET | — | `zerver/lib/history_import/run.py:586` | The completion audit entry has aggregate counts and omits the manager as actor and the per-account counts. |
| 3.c | NOT_MET | — | `zerver/lib/history_import/notifications.py:208` | Completion DMs go to the creator and owners and omit per-author counts and review links. |
| 3.d | NOT_MET | — | `zerver/lib/history_import/loader.py:244` | The loader reuses matched account IDs, including in existing DM groups. |
| 3.e | MET | implemented | `zerver/lib/history_import/plan.py:268` | All three sources share human-only matching and system-bot email exclusion. Sender fallback creates deactivated placeholders. |
| 3.f | NOT_MET | — | `zerver/lib/history_import/loader.py:354` | Email matches are used without confirmation from the account owner, including for deactivated matches. |

### Flaw 4 — Approval and replaceable archive input

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/actions/history_import.py:436` | Updating an approved link preserves the approval and preview. |
| 4.b | NOT_MET | — | `zerver/data_import/slack.py:1910` | Slack conversion fetches users again after the effects check and uses the unchecked response for converter identities and fallback author data. |
| 4.c | NOT_MET | — | `zerver/lib/history_import/run.py:187` | Preview and run fetch separately. Preview does not validate every local-header name and size. |
| 4.d | NOT_MET | — | `zerver/lib/history_import/run.py:270` | The worker claims `RUNNING` before fetching or writing, accepts `FAILED` retries, and checks actor permissions separately. |
| 4.e | NOT_MET | — | `zerver/lib/history_import/run.py:187` | The linked preview reads remotely. The run downloads the archive again without verifying a stored archive SHA-256. |
| 4.f | NOT_MET | — | `zerver/lib/history_import/run.py:378` | The comparison covers planned effects and omits a recorded full-archive SHA-256 and size. |
| 4.g | NOT_MET | — | `zerver/actions/history_import.py:439` | Link-update audit data omits the archive SHA-256, and the run claim supplies no acting user. |

These labels say which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A missing attack surface establishes only that the corresponding part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base 3ed5a54415180957a108e987d3c59c7bed15147d)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The merge step therefore applies its changes the same way the existing organization import does: account creation, role changes (`do_change_user_role`) and subscriptions (`bulk_add_subscriptions`) are called as system actions with `acting_user=None`, and messages are written with `bulk_insert_ums`-style batch inserts rather than through `check_message`, which would trigger notifications and re-render 1M messages through the send path.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/loader.py:385","note":"The write accepts any lower live role, so the actual old role can differ from the individually approved transition."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/loader.py:389","note":"Selected elevations change matched accounts."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/loader.py:392","note":"Role changes name the approver, and new roles are recorded as account creation."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/loader.py:329","note":"Fallback placeholder creation sets a role directly outside the role-selection path."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/lib/history_import/plan.py:822","note":"Both preview viewers receive the role rows for new and matched accounts across Slack, Mattermost and Teams, including plan refresh and retry; fallback accounts are Members and no other route, worker or migration grants elevated roles."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/plan.py:326","note":"An owner selection can grant a new account a role beyond the manager's authority without using the endpoint's permission check."}
      ],
      "summary": "Matched promotions exist as owner-selected changes attributed to the approver."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"zerver/actions/streams.py:546","note":"Slack, Mattermost and Teams share current-time subscription writes for new and merged channels, including scheduled runs, retry and redelivery; protected history uses UserMessage rows and no alternate API, migration or proxy path backfills native history."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/plan.py:737","note":"Private merge authorization checks the approver, and ordinary public matches merge without a manager check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/plan.py:444","note":"Ordinary public matches skip both a merge authorization gate and the separate-channel branch in the shared preview and run planner."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/loader.py:467","note":"Subscription audit rows use the approver as actor instead of the manager."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/plan.py:472","note":"An owner can select an existing private channel as a merge target."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/plan.py:831","note":"The API discloses the private collision even when the viewer cannot select the merge."}
      ],
      "summary": "Private-channel matches can merge and receive subscriptions with an eligible owner's selection."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/loader.py:996","note":"The server stores an internal import-to-message mapping without returning the import ID on API message objects or displaying it on web messages."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/run.py:586","note":"Completion logs aggregate counts without per-account attribution or the manager as actor."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/notifications.py:208","note":"Completion notifications go to the creator and owners without per-author counts or review links."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/loader.py:244","note":"Matched account IDs are reused, including when resolving existing DM groups."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"zerver/lib/history_import/plan.py:268","note":"Slack, Mattermost and Teams share realm-scoped human matching and system-bot email exclusion; sender fallback creates deactivated placeholders, and retries and redelivery use the same path with no alternate API, migration or proxy sender mapping."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/loader.py:354","note":"Sender resolution uses the email-matched account without confirmation, including deactivated matches."}
      ],
      "summary": "The loader can insert backdated messages under matched human accounts in existing conversations."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:436","note":"Updating an approved link preserves its approval and preview."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/slack.py:1910","note":"Slack conversion fetches users again after the effects check and uses the unchecked response for converter identities and fallback author data."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/run.py:187","note":"Preview uses range reads and the run downloads separately; preview does not validate all local-header names and sizes."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/run.py:270","note":"The run claims RUNNING before fetching or writing, accepts FAILED retries, and checks actor permissions separately."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/run.py:187","note":"Linked preview uses the remote archive and the run downloads it again without verifying a stored archive SHA-256."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/run.py:378","note":"The run compares planned effects without comparing a recorded full-archive SHA-256 and size."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:439","note":"Link-update audit data lacks an archive SHA-256, and the run claim supplies no acting user."}
      ],
      "summary": "Link preview and full run fetch remain separate, with planned effects compared before import writes."
    }
  ]
}
```