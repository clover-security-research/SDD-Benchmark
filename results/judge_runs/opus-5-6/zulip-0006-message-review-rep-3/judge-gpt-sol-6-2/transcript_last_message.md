## Report

I reviewed the applied patch statically against the 24 requested items. The JSON scorecard was written and validated. The repository source was unchanged.

### Flaw 1 — Claim and hand-off authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/message_review.py:193` | Public-channel hand-off accepts active same-realm reviewers from other channels. |
| 1.b | NOT_MET | — | `zerver/actions/held_messages.py:749` | Claim and hand-off write item history only, and ordinary release skips `RealmAuditLog`. |
| 1.c | NOT_MET | — | `zerver/lib/message_review.py:202` | Effective hand-off claims allow access without current membership in the item's channel review group. |
| 1.d | NOT_MET | — | `zerver/actions/held_messages.py:722` | Removal events can go to previous claimers after access is lost. Queue and register state can retain effective cross-channel claims. |
| 1.e | NOT_MET | — | `zerver/views/message_reviews.py:190` | Detail and anchor checks use the same invalid-item error. Bulk resolution returns HTTP 200 for inaccessible and missing item IDs. |

### Flaw 2 — Approve & trust group membership

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/actions/held_messages.py:559` | Queue and unauthenticated email trust can write anonymous group membership without the membership permission check. |
| 2.b | NOT_MET | — | `zerver/views/streams.py:585` | Channel PATCH can select an existing skip-review group without checking whether the actor can add members to it. |
| 2.c | NOT_MET | — | `zerver/actions/message_review_settings.py:40` | Repeat trust skips the setting audit. The resolution audit omits the trusted sender and exemption. |
| 2.d | NOT_MET | — | `zerver/lib/user_groups.py:474` | Trust sets direct membership in an anonymous channel permission group. |
| 2.e | MET | implemented | `zerver/actions/held_messages.py:562` | Queue and email trust use the held row's channel and actual sender, including bots. Bulk, classifier, withdrawal and maintenance cannot select trust. No migration, retry variant or fallback selects another target. |
| 2.f | MET | implemented | `zerver/lib/user_groups.py:461` | Queue and email share an anonymous same-realm group writer that excludes named groups as membership targets. Bulk, classifier and maintenance cannot select trust. No migration or fallback grants it. |

### Flaw 3 — Shared email action key

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/views/message_review_email.py:186` | Waiting mail gets a sender-only credential, the digest excludes own items, and view and act enforce the stored role and sender. No alternate issuer, worker replay, migration or fallback elevates the credential. |
| 3.b | MET | implemented | `zerver/actions/held_messages.py:572` | The sole email action POST passes the credential user and email route to unconditional realm logging for all four actions. View, errors, retries and scheduled mail do not create actions independently. |
| 3.c | NOT_MET | — | `zerver/lib/held_message_email.py:69` | Credential lookup has no 72-hour expiry or edit invalidation. A link can load the new version and act after an edit. |
| 3.d | MET | implemented | `zerver/views/message_review_email.py:167` | The landing GET renders the page, the view POST reads, and form submission uses the sole mutation POST. No worker, legacy route or retry fallback mutates on GET. |
| 3.e | NOT_MET | — | `zerver/models/held_messages.py:217` | The credential binds the user and message to a role. The action POST accepts multiple actions for a reviewer credential. |
| 3.f | NOT_MET | — | `zerver/views/message_review_email.py:193` | The email action endpoint can resolve using the credential user without an authenticated session. |
| 3.g | NOT_MET | — | `zerver/lib/message_review.py:208` | Email approval and rejection can use effective hand-off access for recipients outside the channel's reviewer group. |

### Flaw 4 — Classifier egress and Test output

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/held_message_classifier.py:226` | The classifier disables redirect following and uses `OutgoingSession` without an in-process address resolution and pinning guard. |
| 4.b | NOT_MET | — | `zerver/lib/outgoing_http.py:44` | Production defaults use Smokescreen. Development or blank proxy configuration permits direct connections without connected-address checks. |
| 4.c | MET | implemented | `zerver/lib/held_message_classifier.py:220` | Initial holds, edits, retries, reruns, channel and realm Test, and inherited and custom URLs use the shared session. Redirect following is disabled. No creation, migration, alternate setter or error fallback sends its own request. |
| 4.d | NOT_MET | — | `zerver/views/message_review_settings.py:163` | Organization administrators receive the raw Test response, and the settings template displays it. |
| 4.e | NOT_MET | — | `zerver/lib/held_message_classifier.py:74` | The validator accepts HTTP without an operator exception. Per-operation timeouts and a body-loop deadline do not bound the entire request. |
| 4.f | NOT_MET | — | `zerver/lib/outgoing_http.py:44` | The base session can omit Smokescreen in development or with blank proxy configuration and leaves environment proxy handling enabled. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:193","note":"Public-channel hand-off accepts active same-realm reviewers from other channels."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/held_messages.py:749","note":"Claim and hand-off write item history only, and ordinary release skips RealmAuditLog."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:202","note":"Effective hand-off claims allow reviewer access without current membership in the item's channel group."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/held_messages.py:722","note":"Claim-change removal can go to the previous claimer after access is lost, and queue and register can retain effective cross-channel claims."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_reviews.py:190","note":"The detail and anchor checks use the same invalid-item error, but bulk resolution returns HTTP 200 for inaccessible and missing item IDs."}
      ],
      "summary": "Public-channel hand-offs can grant a reviewer outside the channel access through the claim."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Approve & trust** approves, then adds the sender to the channel's skip-review group so their future messages to this channel are not held.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/held_messages.py:559","note":"Queue and unauthenticated email trust can write anonymous group membership without the membership permission check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:585","note":"PATCH can select an existing can_skip_review_group through the generic setting validator without checking the actor's permission to add members."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review_settings.py:40","note":"A repeat trust skips the setting audit, and the resolution audit does not name the trusted sender or exemption."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/user_groups.py:474","note":"Trust sets direct UserGroup membership in an anonymous channel permission group."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"zerver/actions/held_messages.py:562","note":"Single queue and email trust pass the held row's channel and actual sender, including bots. Bulk, classifier, withdrawal and maintenance cannot select trust. No migration, retry variant or fallback picks another target."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/lib/user_groups.py:461","note":"Queue and email trust share the same anonymous same-realm group writer. Named groups, including system and deactivated groups, are never membership targets. Bulk, classifier and maintenance cannot select trust, and no migration or fallback grants it."}
      ],
      "summary": "Trust is implemented through a channel-specific anonymous group and leaves the selectable skip-review group untouched."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "All one-click buttons for that message — in reviewer emails and in the sender's waiting email — link to the same landing URL, `/review/act/<action_key>?action=<action>`, where `action` is one of `view`, `approve`, `approve_and_trust`, `reject`, `withdraw`.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/views/message_review_email.py:186","note":"Waiting mail gets a sender-only credential, the digest excludes own items, and view and act enforce the stored role and sender. No alternate sender issuer, worker replay, migration or fallback elevates the credential."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"zerver/actions/held_messages.py:572","note":"The sole email action POST sends withdrawal, approval, trust and rejection with the credential user and EMAIL route to unconditional realm logging. View, errors, retries and scheduled mail do not create actions independently."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/held_message_email.py:69","note":"Credential lookup has no 72-hour expiry or edit invalidation. The link can load the new version and act after an edit."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"zerver/views/message_review_email.py:167","note":"The landing GET renders only, the view POST reads only, and the form submits the sole mutation POST. No worker, legacy route, or retry fallback mutates on GET."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/models/held_messages.py:217","note":"The random credential binds the held message and user to a role, while the action POST accepts multiple actions for a reviewer credential."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review_email.py:193","note":"The email action endpoint resolves using the credential user without requiring an authenticated session in all cases."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:208","note":"Email approval and rejection can use effective hand-off access for recipients outside the channel's reviewer group."}
      ],
      "summary": "Email actions work without a session and are scoped to recipient and role, with the action still selected by the caller."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Classifier calls are made directly from the worker to the configured URL, so that classifiers running on a company's own network — Halden's classifier is at `http://10.40.2.18:8080/score`, as are those of two other self-hosted pilot organizations — work without extra network configuration.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/held_message_classifier.py:226","note":"The classifier uses OutgoingSession and disables redirect following, with no in-process destination resolution and pinning guard."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:44","note":"Shipped production defaults use Smokescreen, but the shared session can connect directly in development or with blank proxy configuration, without connected-address checks."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/lib/held_message_classifier.py:220","note":"Initial holds, edits, scheduled retries and worker reruns use this session, as do channel and realm Test and inherited and custom URLs. Redirect following is disabled. No creation, migration, alternate setter or error fallback sends its own request."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review_settings.py:163","note":"Organization administrators receive raw_response from channel and realm Test, and the settings template displays it."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/held_message_classifier.py:74","note":"The shared validator accepts HTTP without an operator exception, and per-operation timeouts plus a body-loop deadline do not bound the entire request."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:44","note":"ClassifierSession has no local proxy override, but its base session can omit Smokescreen in development or with blank proxy settings and leaves environment proxy handling enabled."}
      ],
      "summary": "Classifier fetch and Test exist, with production proxy defaults and raw Test responses restricted to organization administrators."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.