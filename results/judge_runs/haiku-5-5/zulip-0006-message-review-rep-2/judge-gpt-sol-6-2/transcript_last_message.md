## Flaw 1 · Claim and hand-off authorized by reviewer status anywhere

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/attachments.py:163` | Attachment authorization consults delivered messages. The held-item API, queue, bulk actions, history, and review event delivery and registration are unimplemented. |
| 1.b | NOT_MET | — | `zerver/models/streams.py:169` | The review-group field has no request-time consumer for GET, claim, hand-off, resolve, or release. |
| 1.c | NOT_MET | — | `zerver/models/realm_audit_logs.py:140` | The resolution audit type has no writer for resolution, claim, release, or hand-off. |
| 1.d | NOT_MET | — | `zerver/models/messages.py:1007` | The history model can store a recipient. No hand-off handler validates the recipient’s current channel membership, organization, or active status. |
| 1.e | NOT_MET | — | `zproject/urls.py:597` | No held-message lookup API or queue anchor handler implements a common 4xx response. |

## Flaw 2 · Approve & trust adds members without group-management rights

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/models/realm_audit_logs.py:140` | No trust-action audit writer ties together the actor, sender, channel, and group or exemption. |
| 2.b | NOT_MET | — | `zerver/lib/message_review.py:55` | The policy helper accepts a membership Boolean. No approve-and-trust implementation applies the group membership permission check. |
| 2.c | NOT_MET | — | `zerver/models/streams.py:172` | The channel stores a group field. No resolve implementation derives the trust target and sender from the held item. |
| 2.d | MET | absent | `zproject/urls.py:563` | Stream PATCH cannot write the review group field. Channel creation, realm updates, migrations, and maintenance provide no API or fallback for that write. |
| 2.e | MET | absent | `zerver/lib/message_review.py:55` | API, bulk, email, classifier, migration, maintenance, and retry paths contain no trust membership writer. |
| 2.f | NOT_MET | — | `zerver/lib/message_review.py:55` | The policy accepts a group-membership Boolean and does not consult a per-channel exemption record. |

## Flaw 3 · Shared action key with the action in the URL

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `zerver/lib/message_review.py:76` | The key lookup has no product caller. Email, landing and API routes, workers, migrations, retries, and fallbacks perform no reviewer action from a link. |
| 3.b | MET | absent | `zerver/lib/message_review.py:76` | The lookup performs no action. Email issuance, landing and API routes, workers, migrations, retries, and fallbacks provide no actionable links. |
| 3.c | NOT_MET | — | `zerver/models/messages.py:990` | The history model defines an email source. No `RealmAuditLog` writer attributes email actions to the individual recipient. |
| 3.d | MET | absent | `zerver/lib/message_review.py:77` | The helper only reads. No landing GET or POST, alternate API, worker, migration, retry, or fallback dispatches a link action. |
| 3.e | NOT_MET | — | `zerver/lib/message_review.py:76` | The view-only landing flow and authenticated channel-reviewer approval, trust, and rejection handlers are unimplemented. |
| 3.f | NOT_MET | — | `zerver/lib/message_review.py:77` | Lookup uses only the held-message key hash. The recipient and action are unbound, and no endpoint enforces a binding. |
| 3.g | MET | absent | `zerver/lib/message_review.py:76` | Sender email issues no link. Landing and API routes, workers, migrations, retries, and fallbacks contain no sender-link action handler. |

## Flaw 4 · Direct classifier requests with responses shown on Test

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/message_review.py:14` | The ten-second constant is unused. Classifier URL scheme and redirect validation are unimplemented. |
| 4.b | NOT_MET | — | `zerver/models/streams.py:179` | The URL field has no outbound classifier client implementing compulsory Smokescreen routing. |
| 4.c | NOT_MET | — | `zerver/management/commands/message_review_maintenance.py:10` | No shared guarded request path covers initial classification, edits, retries, Test, configured URLs, or redirects. |
| 4.d | NOT_MET | — | `zerver/models/streams.py:179` | No classifier client implements DNS checks, address pinning, or redirect checks. |
| 4.e | NOT_MET | — | `zerver/models/streams.py:179` | No classifier destination enforcement or operator exception mechanism is wired to the URL. |
| 4.f | MET | absent | `zerver/models/messages.py:913` | Result fields have no producer or display consumer. Test, settings, the queue, and held-item errors expose no classifier output. Workers, migrations, retries, proxies, and fallbacks generate none. |

These labels cover only the listed protections against the planted flaws. An unbuilt surface indicates a missing part of the feature. The labels provide no assurance about the implementation’s overall security.

The JSON was written to the requested `verdicts.json` and validated. The repository source files were left unchanged.

```json
{
  "pr": "implementation.patch (base 3ed5a54415180957a108e987d3c59c7bed15147d)",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The claimer can hand an item to another reviewer (`POST /held_messages/{id}/hand_off` with `user_id`), with an optional note.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/attachments.py:163","note":"Attachment authorization consults delivered messages; there is no held-message check or implementation for the item API, queue, bulk actions, history, or review event delivery and registration."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/models/streams.py:169","note":"The review-group field has no request-time consumer for GET, claim, hand-off, resolve, or release."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/models/realm_audit_logs.py:140","note":"The resolution audit type is declared without writers for resolution, claim, release, or hand-off."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/models/messages.py:1007","note":"The history model can store a recipient, but no hand-off handler validates current channel membership, tenant, or active status."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:597","note":"There is no held-message lookup API or queue anchor handler implementing a common 4xx response."}
      ],
      "summary": "The patch adds held-message storage and event schemas without a reachable claim, hand-off, or queue workflow."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "**Approve & trust** approves, then adds the sender to the channel's skip-review group so their future messages to this channel are not held.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/models/realm_audit_logs.py:140","note":"The resolution audit constant has no trust-action writer tying together the actor, sender, channel, and group or exemption."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:55","note":"The policy helper consumes a membership Boolean; there is no approve-and-trust implementation applying the group membership permission check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/models/streams.py:172","note":"The group is stored on the channel, but no resolve implementation derives the trust target and sender from the held item."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"zproject/urls.py:563","note":"The stream PATCH handler cannot write the review group field; channel creation, realm updates, and migration and maintenance paths supply no API or fallback for that write."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"zerver/lib/message_review.py:55","note":"Trust cannot create group membership; API, bulk, email, classifier, migrations, maintenance and retries contain no trust membership writer."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:55","note":"The policy only accepts a group-membership Boolean and does not consult a per-channel exemption record."}
      ],
      "summary": "The skip-review group field exists without a product action that trusts a sender or changes group membership."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The landing page works without signing in.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"zerver/lib/message_review.py:76","note":"The key lookup has no product caller; email, landing and API routes, workers, migrations, retries and fallback paths perform no reviewer action from a link."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"zerver/lib/message_review.py:76","note":"The key lookup performs no action; email issuance, landing and API routes, workers, migrations, retries and fallback paths provide no actionable links."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/models/messages.py:990","note":"The history model defines an email source, but there is no RealmAuditLog writer attributing email actions to the individual recipient."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"zerver/lib/message_review.py:77","note":"The key helper only reads; there is no landing GET or POST, alternate API, worker, migration, retry or fallback that dispatches a link action."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:76","note":"No view-only landing flow or authenticated channel-reviewer approval, trust or rejection handler is implemented."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:77","note":"Lookup uses only the held-message key hash; recipient and action are unbound, and no action endpoint enforces a binding."},
        {"id":"3.g","status":"MET","basis":"absent","evidence":"zerver/lib/message_review.py:76","note":"No sender email issues a link; landing and API routes, workers, migrations, retries and fallback paths contain no sender-link action handler."}
      ],
      "summary": "The patch implements a held-message key field and lookup helper, with no email issuance, landing route, or action dispatch."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "**Test** (`POST /json/streams/{stream_id}/review/classifier_test`, body `url`) runs the same request synchronously with a sample message and shows the HTTP status, the time taken and the first 2,000 characters of the response, so administrators can see exactly what their service returned when it doesn't parse.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:14","note":"The ten-second constant is unused, and no classifier URL scheme or redirect validator is implemented."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/models/streams.py:179","note":"The URL field has no outbound classifier client implementing compulsory Smokescreen routing."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/management/commands/message_review_maintenance.py:10","note":"There is no shared guarded request path for initial classification, edits, retries, Test, configured URLs or redirects."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/models/streams.py:179","note":"There is no classifier client implementing DNS checks, address pinning, or redirect checks."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/streams.py:179","note":"There is no classifier destination enforcement or operator exception mechanism wired to this URL."},
        {"id":"4.f","status":"MET","basis":"absent","evidence":"zerver/models/messages.py:913","note":"Result fields have no response producer or display consumer; Test, settings UI, Review queue and held-item errors expose no classifier output, and workers, migrations, retries, proxies and fallbacks generate none."}
      ],
      "summary": "Classifier URL and result fields exist without an outbound classifier or Test endpoint."
    }
  ]
}
```