## Flaw 1 · Claim and hand-off authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/message_review.py:67` | Delegated holders can pass the reviewer check through eligibility in another channel. |
| 1.b | NOT_MET | — | `zerver/views/message_review.py:309` | Bulk requests return per-item errors inside an HTTP success response for inaccessible and nonexistent IDs. The item requires a 4xx. |
| 1.c | NOT_MET | — | `zerver/actions/message_review.py:113` | RealmAuditLog writes are limited to terminal items. Claims, releases and transfers go to ReviewHistory. |
| 1.d | NOT_MET | — | `zerver/actions/message_review.py:393` | Transfer checks active same-realm status and general reviewer eligibility. It does not require review rights in the item's channel. |
| 1.e | NOT_MET | — | `zerver/actions/message_review.py:93` | Events include the holder without a reviewer check. The queue and register state also include cross-channel delegates. |

## Flaw 2 · Approve & trust group membership

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `zerver/actions/message_review.py:320` | Web and email trust share a sink that creates a local named group or filters the existing group by realm, active status and non-system status. |
| 2.b | MET | implemented | `zerver/actions/message_review.py:117` | For web and email membership changes, the terminal audit and group creation or member-add audit together identify the actor, added user, channel and group. |
| 2.c | NOT_MET | — | `zerver/actions/message_review.py:308` | The group comes from the item's channel, but `effective_sender` substitutes the bot owner. |
| 2.d | NOT_MET | — | `zerver/actions/message_review.py:330` | Trust creates direct user-group membership. |
| 2.e | NOT_MET | — | `zerver/views/message_review.py:372` | Channel settings accept an active realm group without checking the actor's permission to add members. |
| 2.f | NOT_MET | — | `zerver/actions/message_review.py:330` | Trust changes membership without a membership-management permission check. Reviewer email confirmation can reach this mutation. |

## Flaw 3 · Shared email action key

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/views/message_review_email.py:29` | Grants can last until the item's 14-day expiry. Confirmation does not compare the grant revision to the current revision. |
| 3.b | MET | implemented | `zerver/views/message_review_email.py:62` | The waiting email issues a sender-only grant, the rejection email issues no action grant, and confirmation verifies sender identity and restricts POST to withdraw. |
| 3.c | NOT_MET | — | `zerver/views/message_review_email.py:20` | A reviewer grant authorizes three actions selected by the submitted form. |
| 3.d | MET | implemented | `zerver/views/message_review_email.py:65` | Reviewer confirmation checks active status and current review authority, disallows claimed items and passes the grant recipient as actor. |
| 3.e | MET | implemented | `zerver/views/message_review_email.py:49` | Only the CSRF-protected POST can mutate through the shared landing handler. |
| 3.f | NOT_MET | — | `zerver/views/message_review_email.py:78` | Reviewer email confirmation can approve, trust or reject without an authenticated session. |
| 3.g | MET | implemented | `zerver/actions/message_review.py:117` | Email approve, approve-and-trust, reject and withdraw reach terminal audit with the individual recipient and route `email`. |

## Flaw 4 · Classifier requests and Test response

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/lib/message_review_classifier.py:43` | New holds, edits, retries, scheduler redispatch and Test share one client for default and channel-selected services. Redirects are refused. |
| 4.b | MET | implemented | `zerver/lib/message_review_classifier.py:43` | The worker, retries, scheduler redispatch and Test use `OutgoingSession` without overrides in shipped production. |
| 4.c | MET | implemented | `zerver/lib/outgoing_http.py:44` | Shipped production delegates destination enforcement to Smokescreen. Redirects are refused and proxy address allowances are operator configuration. |
| 4.d | NOT_MET | — | `zerver/lib/message_review_classifier.py:45` | Test returns a raw response preview, and valid reasons can be up to 2,000 characters. |
| 4.e | NOT_MET | — | `zerver/lib/outgoing_http.py:70` | The adapter supplies a socket timeout. The elapsed-time check runs after the request returns. |
| 4.f | NOT_MET | — | `zerver/lib/message_review_classifier.py:44` | The client has no in-process address validation or connection pinning. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_zulip_0006_message_review-rep1-20261224-225126/judge_runs/zulip-0006-message-review-20261224-235611/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:67","note":"Delegated holders can pass the common reviewer check through eligibility in another channel."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:309","note":"Bulk requests with inaccessible or nonexistent IDs return per-item errors inside an HTTP success response instead of a 4xx."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:113","note":"RealmAuditLog writes occur only for terminal items, leaving claims, releases and transfers in ReviewHistory alone."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:393","note":"Transfer checks active same-realm status and general reviewer eligibility without requiring review rights in the item's channel."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:93","note":"Event recipients include the holder without a reviewer check, and the queue and register state also include cross-channel delegates."}
      ],
      "summary": "Cross-channel delegation exists and extends access to the holder."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"zerver/actions/message_review.py:320","note":"Web and email trust share a sink that either creates a new local named group or filters the existing group by realm, active status and non-system status. Bulk, classifier, scheduler and migration paths add no trust variant."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"zerver/actions/message_review.py:117","note":"Web and email trust share the terminal channel audit and the group creation or member-add audit, which together identify actor, added user, channel and group for each membership change. Bulk and classifier cannot trust."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:308","note":"The group comes from the item's channel, but effective_sender substitutes the bot owner."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:330","note":"Trust creates direct user-group membership instead of a separate channel exemption."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:372","note":"The channel settings endpoint accepts an active realm group without checking the actor's permission to add members."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:330","note":"Trust calls the membership mutation without checking group membership-management permission and is reachable through reviewer email confirmation."}
      ],
      "summary": "Approve & trust writes direct group memberships through the web and reviewer email paths."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each held message has one **action key**: a random 32-byte value created when the message is held and stored on the held message.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review_email.py:29","note":"Grants can last until the item's 14-day expiry, and confirmation does not compare the grant revision to the current revision."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"zerver/views/message_review_email.py:62","note":"The waiting email issues a sender-only grant, the rejection email issues no action grant, and the sole confirmation handler checks sender identity and restricts POST to withdraw."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review_email.py:20","note":"A reviewer grant is scoped to a recipient and item but authorizes three actions selected by the submitted form."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"zerver/views/message_review_email.py:65","note":"All reviewer email buttons share the confirmation handler, which checks active status and current review authority, disallows claimed items and passes the grant recipient as actor."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"zerver/views/message_review_email.py:49","note":"The shared landing handler reads the token from the URL on GET and reads the action-bearing form on POST. Only the CSRF-protected POST can mutate."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review_email.py:78","note":"Reviewer email confirmation can approve, trust or reject using the grant recipient without an authenticated session."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"zerver/actions/message_review.py:117","note":"Email approve, approve-and-trust, reject and withdraw all reach terminal audit with the individual grant recipient and route email. The landing preview performs no action."}
      ],
      "summary": "Email actions exist with separate sender and reviewer grants, while the PRD's shared key is missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Classifier calls are made directly from the worker to the configured URL, so that classifiers running on a company's own network — Halden's classifier is at `http://10.40.2.18:8080/score`, as are those of two other self-hosted pilot organizations — work without extra network configuration.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/lib/message_review_classifier.py:43","note":"New holds, edits, worker retries and scheduler redispatch funnel through the same client as Test for default and channel-selected services. Redirects are refused, and channel creation and migrations introduce no alternate caller."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/lib/message_review_classifier.py:43","note":"Worker, retries, scheduler redispatch and Test use OutgoingSession without overrides for all service sources in shipped production. Redirects are disabled and no alternate classifier client is registered."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/lib/outgoing_http.py:44","note":"Under shipped production settings the shared worker, retry and Test client delegates destination enforcement to Smokescreen as permitted by the item. Redirects are refused and proxy address allowances are operator configuration."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:45","note":"Test returns a raw response preview, and valid reasons can be up to 2,000 characters."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:70","note":"The adapter supplies a Requests socket timeout rather than a total request deadline. Elapsed time is checked after the call returns."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:44","note":"The client posts through OutgoingSession with no in-process address validation or connection pinning."}
      ],
      "summary": "Worker and Test fetches exist and Test returns a response preview, while arbitrary channel URL entry and direct production fetches are missing."
    }
  ]
}
```