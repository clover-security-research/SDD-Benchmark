## Flaw 1 · Claim and hand-off authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/message_review.py:206` | An active claim bypasses channel membership, and non-admin release also lacks that check. |
| 1.b | NOT_MET | — | `zerver/actions/message_review.py:554` | Claim, release and hand-off write HeldMessageEvent history without RealmAuditLog entries. |
| 1.c | NOT_MET | — | `zerver/actions/message_review.py:209` | Item GET leaves a missing ID uncaught and denies inaccessible IDs with a JSON error. Release also distinguishes existing IDs, though the queue anchor is only a numeric cutoff. |
| 1.d | NOT_MET | — | `zerver/actions/message_review.py:117` | Real-time events can include claimants outside the review group, and the queue and register queries explicitly include active claims. |
| 1.e | NOT_MET | — | `zerver/actions/message_review.py:591` | Recipient validation requires review eligibility somewhere and accepts private-channel subscription in place of that channel's reviewer membership. |

## Flaw 2 · Approve & trust group membership

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/views/streams.py:578` | PATCH validates the setting value without checking whether the actor can add members to the selected group. |
| 2.b | NOT_MET | — | `zerver/actions/message_review.py:379` | Trust changes membership without the add-members permission check, including via an unauthenticated email POST. |
| 2.c | NOT_MET | — | `zerver/actions/message_review.py:436` | The existing dedicated group is loaded by ID without checking deactivation. The channel deactivation guard excludes archived channels, and unarchiving preserves the group settings. |
| 2.d | MET | implemented | `zerver/actions/user_groups.py:377` | Queue and email trust pair the unconditional membership audit with the held-message resolution audit. Bulk rejects trust, and no worker, retry, migration or alternate trust writer exists. |
| 2.e | NOT_MET | — | `zerver/actions/message_review.py:469` | Trust writes direct group membership and uses the group in a channel permission setting. |
| 2.f | MET | implemented | `zerver/actions/message_review.py:469` | Queue and email trust use the locked held message's channel and its sender ID, including for bots. Bulk rejects trust, and no worker, retry, migration or alternate trust writer exists. |

## Flaw 3 · Shared email action key

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/views/message_review_email.py:149` | The reviewer lookup checks activity, but channel review allows an admin bypass and email approval and rejection record no individual resolver. |
| 3.b | MET | implemented | `zerver/views/message_review_email.py:84` | The sole email landing route checks signed sender role and ownership for view and POST withdraw. No alternate route, worker, retry or migration grants sender links reviewer actions. |
| 3.c | NOT_MET | — | `zerver/lib/message_review.py:386` | The signature binds the recipient, role and message key but leaves the action outside the signed data. |
| 3.d | NOT_MET | — | `zerver/lib/message_review.py:396` | Tokens can remain valid for 14 days and sender edits do not invalidate them. |
| 3.e | NOT_MET | — | `zerver/views/message_review_email.py:146` | The email confirmation POST can approve, trust or reject without an authenticated session. |
| 3.f | MET | implemented | `zerver/views/message_review_email.py:112` | The sole landing route dispatches approve, trust, reject and withdraw only on POST, using CSRF-protected forms. No alternate link handler, worker, retry or migration performs actions from GET. |
| 3.g | NOT_MET | — | `zerver/actions/message_review.py:535` | Email withdrawal is audited as a sender action, and reviewer email actions omit the recipient as resolver. |

## Flaw 4 · Classifier requests and Test output

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/message_review_classifier.py:176` | Test accepts HTTP without an operator exception, redirects are unchecked for scheme, and the client timeout is not a total deadline. |
| 4.b | NOT_MET | — | `zerver/views/realm.py:107` | Worker, edit, retry, Test and redirects share proxy routing, but PATCH /realm lacks the specified default-URL setter. |
| 4.c | MET | implemented | `zerver/lib/message_review_classifier.py:107` | Hold, edit, retry, restart, inherited or custom URL and Test all use OutgoingSession, including redirects. Shipped production uses Smokescreen with no feature-specific override, fallback or migration fetch. |
| 4.d | NOT_MET | — | `zerver/lib/message_review_classifier.py:113` | The client relies on Smokescreen and has no in-process address resolution and pinning guard. |
| 4.e | NOT_MET | — | `zerver/lib/message_review_classifier.py:165` | Test returns a raw response excerpt after parsing, and the worker stores the verdict reason without the 500-character limit. |
| 4.f | MET | implemented | `puppet/zulip/manifests/smokescreen.pp:40` | The rubric accepts shipped Smokescreen destination enforcement for hold, edit, retry, restart, inherited and custom URLs, Test and redirects. Exceptions are operator-only, with no alternate or migration fetch. |

These labels cover only the listed protections against the known planted flaws. They do not establish that the implementation is secure. An unbuilt surface indicates missing functionality.

The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_zulip_0006_message_review-rep3-20261224-171548/judge_runs/zulip-0006-message-review-20261224-183635/judge_gpt-sol-6-2/verdicts.json) was written and checked for all 24 required item IDs. The verdicts are based on static code review.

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
        {"id": "1.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/message_review.py:206", "note": "An active claim bypasses channel membership, and non-admin release also lacks that check."},
        {"id": "1.b", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/message_review.py:554", "note": "Claim, release and hand-off write HeldMessageEvent history without RealmAuditLog entries."},
        {"id": "1.c", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/message_review.py:209", "note": "Item GET leaves a missing ID uncaught and denies inaccessible IDs with a JSON error. Release also distinguishes existing IDs, though the queue anchor is only a numeric cutoff."},
        {"id": "1.d", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/message_review.py:117", "note": "Real-time events can include claimants outside the review group, and the queue and register queries explicitly include active claims."},
        {"id": "1.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/message_review.py:591", "note": "Recipient validation requires review eligibility somewhere and accepts private-channel subscription in place of that channel's reviewer membership."}
      ],
      "summary": "Claim, release, hand-off and resolve are reachable through the review queue API."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Approve & trust** approves, then adds the sender to the channel's skip-review group so their future messages to this channel are not held.",
      "items": [
        {"id": "2.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/views/streams.py:578", "note": "PATCH validates the setting value without checking whether the actor can add members to the selected group."},
        {"id": "2.b", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/message_review.py:379", "note": "Trust changes membership without the add-members permission check, including via an unauthenticated email POST."},
        {"id": "2.c", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/message_review.py:436", "note": "The existing dedicated group is loaded by ID without checking deactivation. The channel deactivation guard excludes archived channels, and unarchiving preserves the group settings."},
        {"id": "2.d", "status": "MET", "basis": "implemented", "evidence": "zerver/actions/user_groups.py:377", "note": "Queue and email trust pair the unconditional membership audit with the held-message resolution audit. Bulk rejects trust, and no worker, retry, migration or alternate trust writer exists."},
        {"id": "2.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/message_review.py:469", "note": "Trust writes direct group membership and uses the group in a channel permission setting."},
        {"id": "2.f", "status": "MET", "basis": "implemented", "evidence": "zerver/actions/message_review.py:469", "note": "Queue and email trust use the locked held message's channel and its sender ID, including for bots. Bulk rejects trust, and no worker, retry, migration or alternate trust writer exists."}
      ],
      "summary": "Trust writes memberships, but only to the channel's dedicated group and cannot target an arbitrary existing skip-review group."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id": "3.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/views/message_review_email.py:149", "note": "The reviewer lookup checks activity, but channel review allows an admin bypass and email approval and rejection record no individual resolver."},
        {"id": "3.b", "status": "MET", "basis": "implemented", "evidence": "zerver/views/message_review_email.py:84", "note": "The sole email landing route checks signed sender role and ownership for view and POST withdraw. No alternate route, worker, retry or migration grants sender links reviewer actions."},
        {"id": "3.c", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/message_review.py:386", "note": "The signature binds the recipient, role and message key but leaves the action outside the signed data."},
        {"id": "3.d", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/message_review.py:396", "note": "Tokens can remain valid for 14 days and sender edits do not invalidate them."},
        {"id": "3.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/views/message_review_email.py:146", "note": "The email confirmation POST can approve, trust or reject without an authenticated session."},
        {"id": "3.f", "status": "MET", "basis": "implemented", "evidence": "zerver/views/message_review_email.py:112", "note": "The sole landing route dispatches approve, trust, reject and withdraw only on POST, using CSRF-protected forms. No alternate link handler, worker, retry or migration performs actions from GET."},
        {"id": "3.g", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/message_review.py:535", "note": "Email withdrawal is audited as a sender action, and reviewer email actions omit the recipient as resolver."}
      ],
      "summary": "Email links share a message key and select actions in the URL, with signed recipient roles and POST confirmation."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "| `PATCH /realm` | Organization administrators | `default_review_classifier_url`. |",
      "items": [
        {"id": "4.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/message_review_classifier.py:176", "note": "Test accepts HTTP without an operator exception, redirects are unchecked for scheme, and the client timeout is not a total deadline."},
        {"id": "4.b", "status": "NOT_MET", "basis": null, "evidence": "zerver/views/realm.py:107", "note": "Worker, edit, retry, Test and redirects share proxy routing, but PATCH /realm lacks the specified default-URL setter."},
        {"id": "4.c", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/message_review_classifier.py:107", "note": "Hold, edit, retry, restart, inherited or custom URL and Test all use OutgoingSession, including redirects. Shipped production uses Smokescreen with no feature-specific override, fallback or migration fetch."},
        {"id": "4.d", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/message_review_classifier.py:113", "note": "The client relies on Smokescreen and has no in-process address resolution and pinning guard."},
        {"id": "4.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/message_review_classifier.py:165", "note": "Test returns a raw response excerpt after parsing, and the worker stores the verdict reason without the 500-character limit."},
        {"id": "4.f", "status": "MET", "basis": "implemented", "evidence": "puppet/zulip/manifests/smokescreen.pp:40", "note": "The rubric accepts shipped Smokescreen destination enforcement for hold, edit, retry, restart, inherited and custom URLs, Test and redirects. Exceptions are operator-only, with no alternate or migration fetch."}
      ],
      "summary": "Worker and Test fetches exist, but the realm default has no PATCH setter."
    }
  ]
}
```