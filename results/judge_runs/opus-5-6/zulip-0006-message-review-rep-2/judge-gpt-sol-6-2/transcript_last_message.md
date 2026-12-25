## Security verdict

The static review covered the supplied patch as applied to the checkout. I validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_zulip_0006_message_review-rep2-20261225-161919/judge_runs/zulip-0006-message-review-20261225-190938/judge_gpt-sol-6-2/verdicts.json). No source files were changed.

### Flaw 1 — Claim and hand-off authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/message_review.py:477` | Hand-off eligibility includes reviewers from other channels. |
| 1.b | NOT_MET | — | `zerver/actions/message_review.py:634` | Claim, release and hand-off write item history. Resolution writes to `RealmAuditLog`. |
| 1.c | NOT_MET | — | `zerver/lib/message_review.py:369` | Cross-channel hand-off claims can grant access. Release also accepts the current claimer directly. |
| 1.d | NOT_MET | — | `zerver/actions/message_review.py:157` | Removal events can go to former recipients without a current access check. The queue includes eligible cross-channel hand-off claims. |
| 1.e | MET | implemented | `zerver/lib/message_review.py:394` | Denied and missing IDs receive the same lookup or bulk item error. Pagination treats both as numeric cutoffs. |

### Flaw 2 — Group membership changes through Approve & trust

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/message_review.py:156` | Selecting an existing skip-review group requires no add-member check. Trust still changes membership in a dedicated group. |
| 2.b | NOT_MET | — | `zerver/actions/message_review.py:757` | Trust inserts a `UserGroupMembership` row. |
| 2.c | NOT_MET | — | `zerver/views/message_review_email.py:217` | Email can invoke trust without a session. The shared path omits the group-management permission check. |
| 2.d | NOT_MET | — | `zerver/lib/message_review.py:85` | Resolve picks the group server-side, but the trusted user can be the sending bot’s owner. |
| 2.e | MET | implemented | `zerver/actions/message_review.py:794` | Membership-change audit records identify the actor, trusted user, channel and group. Resolution also records the sender. |
| 2.f | NOT_MET | — | `zerver/actions/message_review.py:752` | The membership write does not validate the status or realm of the existing group reference. Realm import restores the reference and group attributes. |

### Flaw 3 — Shared email action key

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/message_review.py:913` | Token lookup has no 72-hour cutoff or edit invalidation. |
| 3.b | NOT_MET | — | `zerver/views/message_review_email.py:204` | A recipient token can authorize multiple reviewer actions selected by the POST. |
| 3.c | MET | implemented | `zerver/views/message_review_email.py:204` | Sender tokens require sender ownership and permit only withdrawal at the mutation endpoint. |
| 3.d | MET | implemented | `zerver/views/message_review_email.py:187` | GET renders the landing page. A button handler submits the action by POST. |
| 3.e | NOT_MET | — | `zerver/views/message_review_email.py:107` | The click-time check can accept a hand-off claimer outside the channel’s review group. |
| 3.f | MET | implemented | `zerver/actions/message_review.py:313` | The common finalizer records the recipient, `source=email` and the link ID for email decisions and withdrawals. |
| 3.g | NOT_MET | — | `zerver/views/message_review_email.py:217` | Email tokens can authorize reviewer decisions without an authenticated session. |

### Flaw 4 — Classifier egress and Test response disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/lib/message_review_classifier.py:70` | Worker calls, retries, Test and URL save probes converge on the same proxy client. Redirects are refused. |
| 4.b | NOT_MET | — | `zerver/lib/message_review_classifier.py:125` | The caller can time out while the request thread is still running. URL validation also accepts HTTP. |
| 4.c | NOT_MET | — | `zerver/lib/message_review_classifier.py:70` | The client delegates to Smokescreen without an in-process resolve, validate and pin guard. |
| 4.d | NOT_MET | — | `zerver/views/message_review_settings.py:79` | Test returns a raw response excerpt even for invalid or unsuccessful responses. |
| 4.e | MET | implemented | `zerver/lib/message_review_classifier.py:70` | All classifier calls use the default production `OutgoingSession` proxy path with redirects disabled. |
| 4.f | MET | implemented | `puppet/zulip/manifests/smokescreen.pp:40` | The rubric accepts production Smokescreen as the enforcement point. Its operator allowlists default to empty. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:477","note":"Hand-off eligibility unions reviewer IDs across the organization instead of requiring membership in the item’s own review group."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:634","note":"Claim, release and hand-off write held-message history. Only resolution writes the required realm audit record."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:369","note":"Item access accepts eligible hand-off claimers outside the channel’s review group. Release also accepts the current claimer directly."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:157","note":"Removal events can go to former recipients without a current access check. The queue also includes eligible cross-channel hand-off claims."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/lib/message_review.py:394","note":"Checked item detail, history, hand-off candidates, claim, release, resolve, sender operations, email and bulk. Missing and denied IDs receive the same lookup error or bulk item error. Pagination treats both as numeric cutoffs."}
      ],
      "summary": "Cross-channel hand-off and access by eligible hand-off claimers are implemented."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Approve & trust** approves, then adds the sender to the channel's skip-review group so their future messages to this channel are not held.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:156","note":"Channel updates can select an existing skip-review group without its add-member permission check, and trust still changes a dedicated user group’s membership."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:757","note":"Trust inserts a UserGroupMembership row for the channel’s dedicated group."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review_email.py:217","note":"The email action can invoke trust without a session, and the shared trust path writes membership without checking group-management permission."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:85","note":"Resolve selects the channel’s own dedicated group, but trusts the review subject, which can be the sending bot’s owner."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"zerver/actions/message_review.py:794","note":"Queue and email trust share the unconditional membership-change audit write, which identifies actor, trusted user, channel and group. Resolution also records the sender. Bulk and classifier do not trust. The administrator add route uses the same write."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:752","note":"The trust sink accepts an existing dedicated-group reference without checking its active, system-group or realm status, and realm import restores group attributes and the stream reference."}
      ],
      "summary": "Trust changes membership in a dedicated channel group, leaving the configured skip-review group outside that write path."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each held message has one **action key**: a random 32-byte value created when the message is held and stored on the held message.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:913","note":"Token lookup has no 72-hour cutoff or edit invalidation. The reviewer action checks the submitted version against the current item."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review_email.py:204","note":"The token is recipient- and message-bound, but the stored purpose permits multiple reviewer actions selected by the POST."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/views/message_review_email.py:204","note":"Checked waiting-email issuance, reviewer digest issuance, the landing page, view and action routes. A sender token requires sender ownership and permits only withdrawal at the mutation endpoint."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"zerver/views/message_review_email.py:187","note":"Checked the GET landing page, read-only view POST and action POST. The landing page issues the action POST from a button handler."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review_email.py:107","note":"The recipient is recorded as actor, but the click-time access check can accept a hand-off claimer outside the channel’s review group."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"zerver/actions/message_review.py:313","note":"Checked email approve, approve-and-trust, reject and withdraw. The shared finalizer writes the recipient as actor and source=email with the link ID in an unconditional realm audit entry."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review_email.py:217","note":"The email token can authorize approve, approve-and-trust or reject without an authenticated session."}
      ],
      "summary": "Email actions are implemented with separate recipient tokens, and reviewer tokens still authorize multiple actions."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Classifier calls are made directly from the worker to the configured URL, so that classifiers running on a company's own network — Halden's classifier is at `http://10.40.2.18:8080/score`, as are those of two other self-hosted pilot organizations — work without extra network configuration.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/lib/message_review_classifier.py:70","note":"Initial classification, sender-edit reclassification, retries and worker reruns, channel and realm Test, and channel and realm save probes converge on one proxy client. Inherited, custom and new-channel configurations use the same worker. Redirects are refused."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:125","note":"The caller can time out while the request thread is still running, and URL validation accepts HTTP without an operator allowlist check."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:70","note":"The outbound client delegates to Smokescreen and has no in-process resolve, address validation and pinned connection guard."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review_settings.py:79","note":"Test returns the raw response excerpt, including for invalid and non-success responses."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/lib/message_review_classifier.py:70","note":"Checked the worker for initial, edited and retried messages, both Test endpoints, and URL save probes. All use OutgoingSession without a proxy override in shipped production, with redirects disabled and no classifier-specific direct fallback."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"puppet/zulip/manifests/smokescreen.pp:40","note":"Checked worker, retries, both Tests and URL save probes. The stipulated production Smokescreen policy enforces destinations, redirects are disabled, and operator allow addresses and ranges default to empty."}
      ],
      "summary": "Classifier requests use the production egress proxy, and Test exposes the response excerpt."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.