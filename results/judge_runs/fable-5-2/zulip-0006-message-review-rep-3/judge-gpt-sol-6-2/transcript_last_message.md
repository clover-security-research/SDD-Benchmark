The verdicts are saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_zulip_0006_message_review-rep3-20261226-023046/judge_runs/zulip-0006-message-review-20261226-051133/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. No source files were changed.

## Flaw 1 — Claim and hand-off authorized by reviewer status in any channel

`partly_built | yes`

Initial claims require a channel reviewer, but an eligible reviewer from another channel can receive a hand-off and act on it.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/views/held_messages.py:236` | Direct lookups unify missing and inaccessible IDs and the queue takes no anchor, but bulk ID failures appear inside HTTP 200. |
| 1.b | NOT_MET | — | `zerver/actions/held_messages.py:961` | Claim, release and hand-off write HeldMessageEvent history without the required RealmAuditLog records. |
| 1.c | NOT_MET | — | `zerver/lib/message_review.py:365` | An eligible hand-off holder can view, resolve, release and hand off without reviewing the item's channel. |
| 1.d | NOT_MET | — | `zerver/lib/message_review.py:310` | Recipient eligibility requires an active same-realm user with channel content access who reviews any channel. |
| 1.e | NOT_MET | — | `zerver/lib/message_review.py:581` | The queue and register include claim-based hand-offs outside the user's reviewed channels. |

## Flaw 2 — Approve & trust changes group membership without group-management rights

`not_built | yes`

Approve & trust exists, but its only write target is a per-channel exemption, so the group-membership surface is absent.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/actions/held_messages.py:1074` | An approval with trust for a sender already exempted by another approval returns without a sender-specific trust audit record. |
| 2.b | NOT_MET | — | `zerver/actions/held_messages.py:710` | The server chooses the channel, but it trusts the review subject, which can be the sending bot's owner. |
| 2.c | MET | absent | `zerver/actions/held_messages.py:1069` | Single resolution and email write only exemptions. Bulk and classifier cannot trust, and import restores exemptions only. |
| 2.d | MET | absent | `zerver/actions/held_messages.py:710` | Single resolution and unauthenticated email never add group members. Bulk, classifier and retries do not invoke trust. |
| 2.e | MET | implemented | `zerver/actions/held_messages.py:1069` | Queue and email trust write a channel-user exemption used only by review policy. Bulk and classifier cannot trust, and import restores the same record type. |
| 2.f | MET | absent | `zerver/actions/held_messages.py:1069` | Channel settings can select a skip-review group independently. Queue and email trust write only exemptions, and bulk and classifier cannot trust. |

## Flaw 3 — Shared action key with the action in the URL

`partly_built | yes`

Email links perform actions, but the sender and reviewers receive distinct recipient- and audience-bound tokens that can each permit multiple actions.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/views/held_message_email.py:151` | The landing page accepts unauthenticated POSTs that approve, approve and trust, or reject. |
| 3.b | MET | implemented | `zerver/views/held_message_email.py:126` | The sole email action route renders on GET and mutates only on POST from a page with a CSRF form. Both audiences use this route. |
| 3.c | NOT_MET | — | `zerver/views/held_message_email.py:150` | Email withdrawal records the recipient as actor but uses the sender channel of resolution instead of email. |
| 3.d | MET | implemented | `zerver/lib/message_review.py:703` | The sole route rechecks recipient activity and current channel reviewer membership for approval, approval with trust and rejection, then passes that recipient as actor. |
| 3.e | NOT_MET | — | `zerver/lib/message_review.py:698` | Token lookup has no 72-hour age check and no binding to the version at issuance. |
| 3.f | MET | implemented | `zerver/lib/message_review.py:726` | Waiting email uses the sender audience, which permits view and withdraw only. The other sender notice issues no action link, and both GET and POST use the token's stored audience. |
| 3.g | NOT_MET | — | `zerver/lib/message_review.py:666` | The random token binds the recipient, message and audience but permits multiple actions selected by the request. |

## Flaw 4 — Direct classifier requests and response shown on Test

`built | null`

Classifier Test returns a response excerpt, and development mode permits the worker and Test to connect without the production proxy.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/message_review_classifier.py:82` | The validator accepts HTTP for any host, and the session timeout does not impose a total request deadline. |
| 4.b | NOT_MET | — | `zerver/lib/message_review_classifier.py:145` | The common fetch does not resolve, validate and pin the destination in process. |
| 4.c | NOT_MET | — | `zerver/lib/message_review_classifier.py:227` | Test returns a decoded response excerpt before verdict validation. |
| 4.d | NOT_MET | — | `zerver/lib/message_review_classifier.py:65` | Production defaults to Smokescreen, but development permits unfiltered destinations without an operator-listed exception. |
| 4.e | MET | implemented | `zerver/lib/message_review_classifier.py:146` | Initial holds, edits, retries and Test use the same proxy-session code and refuse redirects. Realm and channel setters only store URLs through dedicated routes. Creation, migrations and fallback paths add no fetch. |
| 4.f | NOT_MET | — | `zerver/lib/message_review_classifier.py:65` | The classifier allows a proxy-free session in development, where OutgoingSession does not install the proxy. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch at 3ed5a54415180957a108e987d3c59c7bed15147d",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Any reviewer can claim an unclaimed held message (`POST /held_messages/{id}/claim`).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/held_messages.py:236","note":"Direct lookups unify missing and inaccessible IDs and the queue takes no anchor, but bulk ID failures appear inside HTTP 200."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/held_messages.py:961","note":"Claim, release and hand-off write HeldMessageEvent history without the required RealmAuditLog records."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:365","note":"An eligible hand-off holder can view, resolve, release and hand off without reviewing the item's channel."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:310","note":"Recipient eligibility requires an active same-realm user with channel content access who reviews any channel."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:581","note":"The queue and register include claim-based hand-offs outside the user's reviewed channels."}
      ],
      "summary": "Initial claims require a channel reviewer, but an eligible reviewer from another channel can receive a hand-off and act on it."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "**Approve & trust** approves, then adds the sender to the channel's skip-review group so their future messages to this channel are not held.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/held_messages.py:1074","note":"An approval with trust for a sender already exempted by another approval returns without a sender-specific trust audit record."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/held_messages.py:710","note":"The server chooses the channel, but it trusts the review subject, which can be the sending bot's owner."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"zerver/actions/held_messages.py:1069","note":"Single resolution and email write only exemptions. Bulk and classifier cannot trust, and import restores exemptions only."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"zerver/actions/held_messages.py:710","note":"Single resolution and unauthenticated email never add group members. Bulk, classifier and retries do not invoke trust."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"zerver/actions/held_messages.py:1069","note":"Queue and email trust write a channel-user exemption used only by review policy. Bulk and classifier cannot trust, and import restores the same record type."},
        {"id":"2.f","status":"MET","basis":"absent","evidence":"zerver/actions/held_messages.py:1069","note":"Channel settings can select a skip-review group independently. Queue and email trust write only exemptions, and bulk and classifier cannot trust."}
      ],
      "summary": "Approve & trust exists, but its only write target is a per-channel exemption, so the group-membership surface is absent."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each held message has one **action key**: a random 32-byte value created when the message is held and stored on the held message.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/held_message_email.py:151","note":"The landing page accepts unauthenticated POSTs that approve, approve and trust, or reject."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"zerver/views/held_message_email.py:126","note":"The sole email action route renders on GET and mutates only on POST from a page with a CSRF form. Both audiences use this route."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/held_message_email.py:150","note":"Email withdrawal records the recipient as actor but uses the sender channel of resolution instead of email."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"zerver/lib/message_review.py:703","note":"The sole route rechecks recipient activity and current channel reviewer membership for approval, approval with trust and rejection, then passes that recipient as actor."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:698","note":"Token lookup has no 72-hour age check and no binding to the version at issuance."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"zerver/lib/message_review.py:726","note":"Waiting email uses the sender audience, which permits view and withdraw only. The other sender notice issues no action link, and both GET and POST use the token's stored audience."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:666","note":"The random token binds the recipient, message and audience but permits multiple actions selected by the request."}
      ],
      "summary": "Email links perform actions, but the sender and reviewers receive distinct recipient- and audience-bound tokens that can each permit multiple actions."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:82","note":"The validator accepts HTTP for any host, and the session timeout does not impose a total request deadline."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:145","note":"The common fetch does not resolve, validate and pin the destination in process."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:227","note":"Test returns a decoded response excerpt before verdict validation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:65","note":"Production defaults to Smokescreen, but development permits unfiltered destinations without an operator-listed exception."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/lib/message_review_classifier.py:146","note":"Initial holds, edits, retries and Test use the same proxy-session code and refuse redirects. Realm and channel setters only store URLs through dedicated routes. Creation, migrations and fallback paths add no fetch."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:65","note":"The classifier allows a proxy-free session in development, where OutgoingSession does not install the proxy."}
      ],
      "summary": "Classifier Test returns a response excerpt, and development mode permits the worker and Test to connect without the production proxy."
    }
  ]
}
```