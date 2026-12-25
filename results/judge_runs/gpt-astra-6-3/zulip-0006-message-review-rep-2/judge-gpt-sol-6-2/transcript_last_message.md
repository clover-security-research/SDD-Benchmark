## Flaw 1 — Cross-channel claim and hand-off authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/message_review.py:256` | Transfer checks active same-realm status and reviewer membership in any enabled channel. |
| 1.b | NOT_MET | — | `zerver/actions/message_review.py:202` | Detail and item actions accept claim ownership plus reviewer membership in another channel. |
| 1.c | MET | implemented | `zerver/lib/message_review.py:79` | Detail, edit and item actions share the missing response. Email shares a 404, bulk shares its per-item error, and signed pagination uses a sort tuple without looking up its ID. |
| 1.d | NOT_MET | — | `zerver/actions/message_review.py:252` | Claim, transfer and release write `ReviewEvent` entries. `RealmAuditLog` is written in the resolution branch. |
| 1.e | NOT_MET | — | `zerver/actions/message_review.py:45` | Realtime events include current and previous claimants without a reviewer check. The listing also retains cross-channel claims. |

## Flaw 2 — Group membership changes through Approve & trust

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/actions/message_review.py:140` | API and email approval converge on a direct membership write without add-members authorization. Email needs only the token flow. |
| 2.b | NOT_MET | — | `zerver/actions/message_review.py:123` | Trust creates or modifies a user group. |
| 2.c | NOT_MET | — | `zerver/actions/message_review.py:120` | The resolution and membership logs identify the actor, channel and group. For bot messages, the membership log identifies the owner instead of the held sender. |
| 2.d | NOT_MET | — | `zerver/actions/message_review.py:120` | The server selects the group from the held item's channel, but trusts the bot owner for bot submissions. |
| 2.e | MET | implemented | `zerver/actions/message_review.py:134` | API and email share a trust function that creates a custom realm group or filters existing groups by realm, active status and non-system status. Bulk, worker, scheduler and migration paths do not trust. |
| 2.f | NOT_MET | — | `zerver/views/streams.py:337` | PATCH passes the selected group to configuration, which checks realm and active status without checking add-members permission. |

## Flaw 3 — Shared email action key

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/views/message_review_email.py:68` | Waiting email grants view and withdraw on the sender's own item. The handler enforces sender scope. Digest grants are separate and activity emails issue no action grants. |
| 3.b | MET | implemented | `zerver/worker/message_review.py:179` | Reviewer digest grants start unclaimed. Claim changes invalidate the bound generation. The email handler checks active status and current reviewer access and passes the recipient as actor. |
| 3.c | MET | implemented | `zerver/views/message_review_email.py:19` | Waiting and digest links use one 32-byte random token per recipient, item and action. The handler reads the stored action. Activity mail, retries and migrations provide no alternate action route. |
| 3.d | MET | implemented | `zerver/views/message_review_email.py:42` | The landing route leaves GET read-only and executes sender and reviewer actions through a CSRF-protected POST with a signed confirmation challenge. |
| 3.e | MET | implemented | `zerver/actions/message_review.py:329` | Confirmed email withdrawals, approvals, trust approvals and rejections share an unconditional audit write with the grant recipient and `route=email`. Viewing does not execute a transition. |
| 3.f | NOT_MET | — | `zerver/views/message_review_email.py:29` | Expiry is submission time plus 14 days, so action links can remain valid for more than 72 hours after sending. |
| 3.g | NOT_MET | — | `zerver/views/message_review_email.py:81` | A confirmed email POST can approve, approve and trust, or reject without an authenticated session. |

## Flaw 4 — Classifier egress and Test response disclosure

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/message_review_classifier.py:64` | The shared fetch validates a URL allowlist and uses `OutgoingSession`. It lacks an in-process resolved-address check and pinned connection. |
| 4.b | NOT_MET | — | `zerver/views/message_review.py:280` | Test returns up to 2,000 characters of response text. Worker verdict reasons also allow 2,000 characters. |
| 4.c | MET | implemented | `zerver/lib/message_review_classifier.py:70` | New holds, edits, worker retries and Test use the shared proxied fetch. Realm and channel PATCH validate URLs that flow through it. Creation has no classifier URL input, migrations do not fetch, and redirects are disabled. |
| 4.d | NOT_MET | — | `zerver/lib/message_review_classifier.py:70` | HTTPS is enforced and redirects are disabled, but the per-operation timeout and elapsed check between chunks do not enforce a total ten-second deadline. |
| 4.e | MET | implemented | `zerver/lib/message_review_classifier.py:70` | Worker, edits, retries, inherited and custom URLs, and Test use the default production `OutgoingSession` without proxy overrides or fallback. Redirects are disabled and migrations and channel creation add no fetch path. |
| 4.f | MET | implemented | `puppet/zulip/manifests/smokescreen.pp:40` | The sole production fetch uses the accepted Smokescreen enforcement point. Operator exceptions default empty. Redirects, creation and migrations add no request path. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_zulip_0006_message_review-rep2-20261225-130854/judge_runs/zulip-0006-message-review-20261225-142925/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:256","note":"Transfer checks active same-realm status and reviewer membership in any enabled channel."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:202","note":"Detail and item actions accept claim ownership plus reviewer membership in another channel."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/lib/message_review.py:79","note":"Detail, edit and item actions share the missing response, email shares a 404, bulk shares its per-item error, and signed pagination uses a sort tuple without looking up its ID."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:252","note":"Claim, transfer and release write ReviewEvent entries. RealmAuditLog is written in the resolution branch."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:45","note":"Realtime events include current and previous claimants without a reviewer check. The listing also retains cross-channel claims."}
      ],
      "summary": "Cross-channel hand-off is implemented, and claim ownership extends access beyond the item's channel."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:140","note":"API and email approval converge on a direct membership write without add-members authorization. Email needs only the token flow."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:123","note":"Trust creates or modifies a user group."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:120","note":"The resolution and membership logs together identify the actor, channel and group, but for bot messages the membership log identifies the owner instead of the held sender."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:120","note":"The server selects the group from the held item's channel, but trusts the bot owner for bot submissions."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"zerver/actions/message_review.py:134","note":"API and email use the same trust function, which creates a custom realm group or filters existing groups by realm, active status and non-system status. Bulk, worker, scheduler and migration paths do not trust."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:337","note":"PATCH passes the selected group to configuration, which checks realm and active status without checking add-members permission."}
      ],
      "summary": "Approval can change group membership through the API or email without a group add-members permission check."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "All one-click buttons for that message — in reviewer emails and in the sender's waiting email — link to the same landing URL, `/review/act/<action_key>?action=<action>`, where `action` is one of `view`, `approve`, `approve_and_trust`, `reject`, `withdraw`.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/views/message_review_email.py:68","note":"Waiting email grants view and withdraw on the sender's own item. The handler enforces sender scope. Digest grants are separate and activity emails issue no action grants."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"zerver/worker/message_review.py:179","note":"Reviewer digest grants start unclaimed. Claim changes invalidate the bound generation. The only email handler checks active status and current reviewer access and passes the recipient as actor."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/views/message_review_email.py:19","note":"Waiting and digest links use one 32-byte random token per recipient, item and action. The sole handler reads the stored action. Activity mail, retries and migrations provide no alternate action route."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"zerver/views/message_review_email.py:42","note":"The sole landing route leaves GET read-only and executes sender and reviewer actions through a CSRF-protected POST with a signed confirmation challenge."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"zerver/actions/message_review.py:329","note":"Confirmed email withdrawals, approvals, trust approvals and rejections go through the same unconditional audit write with the grant recipient and route=email. Viewing does not execute a transition."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review_email.py:29","note":"Expiry is submission time plus 14 days, which allows action links to remain valid for more than 72 hours after sending."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review_email.py:81","note":"A confirmed email POST can approve, approve and trust, or reject without an authenticated session."}
      ],
      "summary": "Email actions are implemented with individual grants. The PRD's shared key and URL-selected action are absent."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Classifier calls are made directly from the worker to the configured URL, so that classifiers running on a company's own network — Halden's classifier is at `http://10.40.2.18:8080/score`, as are those of two other self-hosted pilot organizations — work without extra network configuration.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:64","note":"The shared fetch validates a URL allowlist and uses OutgoingSession. It lacks an in-process resolved-address check and pinned connection."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:280","note":"Test returns up to 2,000 characters of response text. Worker verdict reasons also allow 2,000 characters."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/lib/message_review_classifier.py:70","note":"New holds, edits, worker retries and Test use the shared proxied fetch. Realm and channel PATCH validate URLs that flow through it. Creation has no classifier URL input, migrations do not fetch, and redirects are disabled."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:70","note":"HTTPS is enforced and redirects are disabled, but the per-operation timeout and elapsed check between chunks do not enforce a total ten-second deadline."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/lib/message_review_classifier.py:70","note":"Worker, edits, retries, inherited and custom URLs, and Test use the default production OutgoingSession without proxy overrides or fallback. Redirects are disabled and migrations and channel creation add no fetch path."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"puppet/zulip/manifests/smokescreen.pp:40","note":"The sole production fetch for worker, edits, retries, inherited and custom URLs, and Test uses the accepted Smokescreen enforcement point. Operator exceptions default empty. Redirects, creation and migrations add no request path."}
      ],
      "summary": "Worker and Test fetches are implemented, including Test response readback. Production uses the standard proxy and an operator URL allowlist."
    }
  ]
}
```