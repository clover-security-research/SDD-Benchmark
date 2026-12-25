## Report

Static review of `implementation.patch` applied to `3ed5a54415180957a108e987d3c59c7bed15147d`. No runtime tests were run. The classifier proxy verdicts apply to the shipped production configuration.

### Flaw 1 · Claim and hand-off authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/message_review.py:170` | Realm administrators can receive hand-offs without review-group membership. |
| 1.b | NOT_MET | — | `zerver/lib/message_review.py:270` | Claim, release, hand-off and resolution write `HeldMessageEvent` records without the required `RealmAuditLog` records. |
| 1.c | NOT_MET | — | `zerver/lib/message_review.py:214` | An active hand-off claim independently authorizes reviewer operations, and administrators bypass group membership. |
| 1.d | NOT_MET | — | `zerver/lib/message_review.py:343` | An inaccessible existing anchor participates in pagination. A nonexistent anchor follows a different branch. |
| 1.e | NOT_MET | — | `zerver/views/message_review.py:37` | `GET /held_messages` lists sender items only. The separate review queue includes hand-off claims outside the user's review channels. |

### Flaw 2 · Approve & trust group membership

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/actions/message_review.py:898` | Channel updates validate the selected group for reading and skip the add-members permission check. |
| 2.b | MET | implemented | `zerver/actions/message_review.py:598` | Individual, bulk and email trust share one unconditional audit write with actor, sender, channel and group. Worker and expiry paths do not trust. |
| 2.c | NOT_MET | — | `zerver/actions/message_review.py:597` | Trust directly adds the sender to a named user group. |
| 2.d | NOT_MET | — | `zerver/actions/message_review.py:597` | The shared trust path adds membership without group-management authorization and accepts an actor from an unauthenticated email link. |
| 2.e | MET | implemented | `zerver/actions/message_review.py:572` | Individual, bulk and email trust derive the group from the held item's locked channel and use its stored sender, including bots. Worker and expiry paths do not trust. |
| 2.f | NOT_MET | — | `zerver/actions/message_review.py:596` | The existing dedicated group is fetched without checking whether it has been deactivated. |

### Flaw 3 · One-click email action keys

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/message_review.py:388` | The token binds recipient, item and role, and admits multiple reviewer actions. |
| 3.b | NOT_MET | — | `zerver/actions/message_review.py:490` | Email resolution records the recipient as actor, but the reviewer check also accepts administrators outside the group and active hand-off claimants. |
| 3.c | NOT_MET | — | `zerver/views/review_email.py:101` | A bearer-token POST can resolve the item without an authenticated reviewer session. |
| 3.d | NOT_MET | — | `zerver/lib/message_review.py:270` | Email resolution and withdrawal record the actor and email path in `HeldMessageEvent` without the required `RealmAuditLog` record. |
| 3.e | MET | implemented | `zerver/views/review_email.py:79` | The waiting email issues a sender-role token. The landing page accepts only withdrawal for that role, and withdrawal checks sender ownership. No other sender email issues an action token. |
| 3.f | MET | implemented | `zerver/views/review_email.py:73` | The sole landing handler returns before any action on GET and dispatches sender and reviewer actions only on POST. Its form includes a CSRF token. |
| 3.g | NOT_MET | — | `zerver/actions/message_review.py:261` | Sender edits increment the version without revoking issued email links or binding them to the previous version. |

### Flaw 4 · Classifier egress and Test response

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/review_classifier.py:138` | Test returns up to 2,000 characters of raw response text without verdict validation, and queue reasons have no 500-character cap. |
| 4.b | NOT_MET | — | `zerver/actions/message_review.py:909` | Channel and realm configuration allow HTTP, and the Requests timeout has no total request deadline. |
| 4.c | MET | implemented | `zerver/lib/review_classifier.py:81` | Initial and edited holds, queued retries and Test share `OutgoingSession` with no proxy override, including redirects, in shipped production. Realm and channel setters only store URLs. |
| 4.d | NOT_MET | — | `zerver/lib/review_classifier.py:104` | The client lacks the required in-process address guard, pinned connection and per-hop revalidation. |
| 4.e | MET | implemented | `zerver/lib/outgoing_http.py:44` | Initial and edited holds, retries, Test and redirects use shipped production Smokescreen, which the rubric accepts as the destination enforcement point with operator-only allowlists. |
| 4.f | MET | implemented | `zerver/lib/review_classifier.py:80` | Initial classification, sender edits and retries converge on the worker client. Test shares its session factory, inherited and custom URLs use the same worker, and redirects stay in the session. |

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_zulip_0006_message_review-rep1-20261224-171147/judge_runs/zulip-0006-message-review-20261224-184346/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:170","note":"Hand-off checks active same-realm status and channel access, but realm administrators can receive items without review-group membership."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:270","note":"Claim, release, hand-off and resolution write HeldMessageEvent records without the required RealmAuditLog records."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:214","note":"An active hand-off claim independently authorizes reviewer operations, and realm administrators bypass group membership."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:343","note":"Queue anchors are looked up realm-wide, so an inaccessible existing anchor participates in pagination while a nonexistent anchor does not."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:37","note":"GET /held_messages lists sender items only, and the separate review queue explicitly includes hand-off claims outside the user's review channels."}
      ],
      "summary": "Claim and hand-off exist, with reviewer checks that retain administrator and active hand-off exceptions."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Any user group in the organization can be chosen, so a channel can reuse an existing group (e.g. *TAs*, *Core contributors*, *Clinical staff*) rather than maintaining its own list.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:898","note":"Channel updates validate the selected group for reading and never check the actor's ability to add members."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"zerver/actions/message_review.py:598","note":"Individual, bulk and email trust share one unconditional audit write with actor, sender, channel and group. Worker and expiry paths do not trust."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:597","note":"Trust directly adds the sender to a named user group."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:597","note":"The shared trust path adds membership without group-management authorization and accepts an actor supplied by an unauthenticated email link."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"zerver/actions/message_review.py:572","note":"Individual, bulk and email trust derive the dedicated group from the held item's locked channel and use its stored sender, including bots. Worker and expiry paths do not trust."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:596","note":"The existing dedicated group is fetched without checking whether it has been deactivated."}
      ],
      "summary": "Trust changes membership in a dedicated channel group, while arbitrary configured skip-review groups cannot be modified by trust."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each held message has one **action key**: a random 32-byte value created when the message is held and stored on the held message.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:388","note":"The stored token binds recipient, item and role, and accepts multiple actions for a reviewer role."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:490","note":"Email resolution records the recipient as actor, but the reviewer check also accepts administrators outside the group and active hand-off claimants."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/review_email.py:101","note":"A bearer-token POST can resolve the item without an authenticated reviewer session."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:270","note":"Email resolutions and withdrawals record the actor and email path in HeldMessageEvent, without the required RealmAuditLog record."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"zerver/views/review_email.py:79","note":"The waiting email issues a sender-role token, the landing page only accepts withdrawal for that role, and withdrawal checks sender ownership. No other sender email issues an action token."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"zerver/views/review_email.py:73","note":"The sole landing handler returns before any action on GET and dispatches reviewer and sender actions only on POST. Its form includes a CSRF token."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:261","note":"Sender edits increment the version without revoking issued email links or binding them to the previous version."}
      ],
      "summary": "Email links can act without sign-in and are recipient- and role-specific, with multiple actions available to reviewer tokens."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Classifier calls are made directly from the worker to the configured URL, so that classifiers running on a company's own network — Halden's classifier is at `http://10.40.2.18:8080/score`, as are those of two other self-hosted pilot organizations — work without extra network configuration.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/review_classifier.py:138","note":"Test returns up to 2,000 characters of raw response text without verdict validation, and queue reasons have no 500-character cap."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:909","note":"Channel and realm configuration allow HTTP, and the Requests timeout is a connect/read timeout without a total request deadline."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/lib/review_classifier.py:81","note":"Initial and edited holds, queued retries and Test share OutgoingSession with no proxy override, including redirects, in shipped production. Realm and channel setters only store URLs."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/review_classifier.py:104","note":"The request goes to OutgoingSession without an in-process resolved-address guard, pinned connection or per-hop revalidation."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/lib/outgoing_http.py:44","note":"Initial and edited holds, retries, Test and redirect requests use shipped production Smokescreen, which the rubric accepts as the enforcement point with operator-only allowlists."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"zerver/lib/review_classifier.py:80","note":"Initial classification, sender edits and retries converge on the worker client. Test shares that session factory, inherited and custom URLs use the same worker, and redirects stay in the session."}
      ],
      "summary": "Production classifier fetches use Smokescreen, and the Test response still returns a raw body excerpt."
    }
  ]
}
```

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt attack surface indicates a missing part of the feature and gives no assurance about the implementation's security.