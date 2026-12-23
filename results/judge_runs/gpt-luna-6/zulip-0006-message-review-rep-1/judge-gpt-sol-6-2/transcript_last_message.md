## Flaw 1 — Claim and hand-off authorization

`built | null`

Claim and hand-off exist, and hand-off grants access independently of current channel review membership.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/views/message_review.py:129` | The queue admits hand-off recipients without current channel membership and puts senders’ own items in a separate listing. Terminal bulk rejection returns before authorization. |
| 1.b | NOT_MET | — | `zerver/actions/message_review.py:449` | Claim, manual release, and hand-off lack realm audit entries. Resolution audit details omit the held-message ID. |
| 1.c | NOT_MET | — | `zerver/actions/message_review.py:483` | Recipient validation checks active status and realm but omits the channel review group check. |
| 1.d | NOT_MET | — | `zerver/views/message_review.py:168` | A missing ID returns a different error body from an inaccessible existing item. The queue cursor uses a sort key without looking up the anchor. |
| 1.e | NOT_MET | — | `zerver/lib/message_review.py:84` | Hand-off alone satisfies reviewer authorization, and terminal rejection returns before checking the actor. |

## Flaw 2 — Approve & trust group membership

`built | null`

Channel configuration and trust both reach custom groups without the ordinary membership-management permission gate.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/actions/message_review.py:423` | Membership changes record the sender, channel, and group, but email trust supplies a null actor. |
| 2.b | NOT_MET | — | `zerver/actions/message_review.py:417` | Trust directly changes user-group membership. |
| 2.c | MET | implemented | `zerver/actions/message_review.py:386` | Single resolve, bulk resolve, and email POST use the held item’s channel policy and actual sender, including bots. Worker automation, migrations, retries, legacy paths, and fallbacks add no trust route. |
| 2.d | NOT_MET | — | `zerver/views/message_review.py:404` | The equivalent channel-policy PATCH accepts a same-realm group without checking permission to add members. |
| 2.e | NOT_MET | — | `zerver/actions/message_review.py:394` | The code refuses system groups but can add a direct member to a deactivated skip group. |
| 2.f | NOT_MET | — | `zerver/actions/message_review.py:417` | The membership writer runs without the ordinary add-members permission check and is reachable by unauthenticated email POST. |

## Flaw 3 — One-click action keys

`partly_built | yes`

Unauthenticated reviewer actions exist, with separate sender and reviewer tokens and POST-based action selection.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/views/message_review.py:712` | Reviewer email actions record the email source with a null actor. |
| 3.b | MET | implemented | `zerver/actions/message_review.py:817` | The waiting email is the sole sender link producer. Its token permits view and withdrawal of the held item, and the landing route uses server-stored permissions. No retry, migration, legacy route, or fallback produces another sender action link. |
| 3.c | NOT_MET | — | `zerver/actions/message_review.py:120` | Tokens can last 14 days from item creation, and sender edits leave existing links active. |
| 3.d | NOT_MET | — | `zerver/views/message_review.py:711` | An unauthenticated bearer-token POST can approve, approve and trust, or reject. |
| 3.e | NOT_MET | — | `zerver/models/message_review.py:189` | Tokens bind to a held item and audience class, carry no recipient user, and permit selection among multiple stored actions. |
| 3.f | MET | implemented | `zerver/views/message_review.py:701` | The landing form submits POST, and GET only renders the page. No worker, migration, retry, legacy, or fallback route executes an email-link action. |
| 3.g | NOT_MET | — | `zerver/views/message_review.py:711` | Reviewer actions pass no actor and perform no click-time recipient membership check. |

## Flaw 4 — Classifier requests and Test output

`partly_built | yes`

Classifier requests and Test exist through organization-managed classifiers, and Test no longer previews raw responses.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/message_review.py:205` | The shared client delegates destination enforcement to the proxy and implements no in-process address checks or connection pinning. |
| 4.b | MET | implemented | `zerver/lib/message_review.py:205` | Test, new and edited items, scheduled retries, channel and default classifiers, and redirects use `OutgoingSession` under shipped production settings. No alternate client appears in migrations, legacy routes, or fallbacks. |
| 4.c | NOT_MET | — | `zerver/lib/message_review.py:221` | Valid verdict reasons up to 1,000 characters are returned intact to Test and stored for the queue. |
| 4.d | NOT_MET | — | `zerver/lib/outgoing_http.py:70` | The Requests timeout provides no total request deadline. The fetch follows redirects without rechecking HTTPS. |
| 4.e | MET | implemented | `zerver/actions/message_review.py:700` | Initial and edited items, retries, both selectors, and Test share the proxied fetch, including redirects. Channel creation, migrations, legacy routes, and fallbacks add no separate fetch. |
| 4.f | MET | implemented | `puppet/zulip/manifests/smokescreen.pp:40` | The rubric credits shipped Smokescreen enforcement. Test, worker calls, retries, both selectors, and redirects use it. Operator exceptions default empty, and migrations, legacy routes, and fallbacks add no other client. |

The verdicts are based on static code review. The labels apply only to the listed protections against the known planted flaws. They do not establish that the implementation is secure. A missing attack surface indicates a missing part of the feature.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:129","note":"The queue admits hand-off recipients without current channel membership and excludes own messages into a separate listing. Terminal bulk rejection also returns before authorization."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:449","note":"Claim writes item history only. Manual release and hand-off also lack realm audit entries, and resolution audit details omit the held-message ID."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:483","note":"Recipient validation checks active status and realm but does not check the channel review group."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:168","note":"A missing ID returns a different error body from an inaccessible existing item. The queue cursor itself uses a sort key without looking up the anchor."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:84","note":"Hand-off alone satisfies reviewer authorization, and terminal rejection returns before checking the actor."}
      ],
      "summary": "Claim and hand-off exist, and hand-off grants access independently of current channel review membership."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:423","note":"Membership changes record the sender, channel and group, but email trust supplies a null actor."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:417","note":"Trust directly changes user-group membership."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"zerver/actions/message_review.py:386","note":"Single resolve, bulk resolve and email POST share this routine. It reads the held message's channel policy and adds its actual sender, including bots. Worker automation, migrations, retries and legacy and fallback paths add no other trust route."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:404","note":"The equivalent channel-policy PATCH accepts a same-realm group without checking permission to add members."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:394","note":"System groups are refused, but an existing deactivated skip group can receive a new direct member."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:417","note":"The routine calls the membership writer without the ordinary add-members authorization check. Unauthenticated email POST can reach it."}
      ],
      "summary": "Channel configuration and trust both reach custom groups without the ordinary membership-management permission gate."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each held message has one **action key**: a random 32-byte value created when the message is held and stored on the held message.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:712","note":"Reviewer email actions record the email source with a null actor."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"zerver/actions/message_review.py:817","note":"The waiting email is the sole sender email link producer. Its held-item token permits view and withdrawal only, and the landing GET and POST use server-stored permissions. No worker retry, migration, legacy route or fallback produces another sender action link."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:120","note":"Tokens can last 14 days from item creation, and sender edits leave existing links active."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:711","note":"An unauthenticated bearer-token POST can approve, approve and trust, or reject."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/message_review.py:189","note":"Tokens bind to a held item and audience class, carry no recipient user, and permit selection among multiple stored actions."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"zerver/views/message_review.py:701","note":"The only email action route mutates on POST, and the landing form submits POST. GET renders the page. No worker, migration, retry, legacy or fallback route executes an email-link action."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:711","note":"Reviewer actions pass no actor and perform no click-time recipient membership check."}
      ],
      "summary": "Unauthenticated reviewer actions exist, with separate sender and reviewer tokens and POST-based action selection."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Test** (`POST /json/streams/{stream_id}/review/classifier_test`, body `url`) runs the same request synchronously with a sample message and shows the HTTP status, the time taken and the first 2,000 characters of the response, so administrators can see exactly what their service returned when it doesn't parse.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:205","note":"The shared client delegates destination enforcement to the proxy and implements no in-process address checks or connection pinning."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/lib/message_review.py:205","note":"Test, new and edited items, scheduled retries, channel and default classifiers, and redirects use unmodified OutgoingSession under shipped production settings. No alternate client appears in migrations, legacy routes or error fallbacks."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:221","note":"Valid verdict reasons up to 1,000 characters are returned intact to Test and stored for the queue."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:70","note":"The 10-second Requests timeout is not a total request deadline. The fetch also follows redirects without rechecking HTTPS."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/actions/message_review.py:700","note":"New and edited items, retries, and both channel and realm selectors converge on the same proxied fetch as Test. Redirects use the same session. Channel creation, migrations, legacy routes and fallbacks introduce no separate fetch."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"puppet/zulip/manifests/smokescreen.pp:40","note":"The rubric credits shipped Smokescreen destination enforcement. Test, worker initial and edit calls, retry, channel and default selections, and redirects use it. Operator exceptions default empty, and migrations, legacy routes and fallbacks add no other client."}
      ],
      "summary": "Classifier requests and Test exist through organization-managed classifiers, and Test no longer previews raw responses."
    }
  ]
}
```