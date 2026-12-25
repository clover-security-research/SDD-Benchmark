## Flaw 1 — Claim and hand-off authorization

**Surface | PRD asked**  
`built` | `null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/held_messages.py:525` | An effective hand-off claim substitutes for current membership in the held message’s channel. |
| 1.b | MET | implemented | `zerver/lib/held_messages.py:516` | Missing and inaccessible IDs share the same error in item GET, claim, hand-off, resolve, release, sender edit and withdrawal, including bulk per-item failures. Listing uses a numeric cutoff without resolving the anchor. |
| 1.c | NOT_MET | — | `zerver/actions/held_messages.py:303` | Reviewer removal events use the previous audience without a current access check. The queue also includes cross-channel hand-offs. |
| 1.d | NOT_MET | — | `zerver/actions/held_messages.py:483` | The recipient may qualify through another channel’s reviewer group if they can access the item’s channel. |
| 1.e | NOT_MET | — | `zerver/actions/held_messages.py:438` | Claims, releases and hand-offs write `HeldMessageEvent` records. The `RealmAuditLog` write covers resolutions. |

## Flaw 2 — Approve & trust group membership

**Surface | PRD asked**  
`partly_built` | `yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/actions/held_messages.py:785` | Trust creates a `UserGroupMembership` through the group membership helper. |
| 2.b | MET | implemented | `zerver/actions/held_messages.py:779` | Queue and email share the trust function, which reads the locked channel’s dedicated group and adds the held message’s actual sender, including bots. Bulk and automated paths cannot select trust. |
| 2.c | NOT_MET | — | `zerver/actions/streams.py:1897` | The stream settings update validates the selected group as a setting value without checking the actor’s permission to add members to it. |
| 2.d | NOT_MET | — | `zerver/views/message_review_action.py:249` | Unauthenticated email approval can invoke trust, and the shared trust helper adds membership without the group membership endpoint’s permission check. |
| 2.e | MET | implemented | `zerver/actions/held_messages.py:762` | Queue and email trust share the dedicated same-realm named group created here. Generic deactivation excludes dedicated groups, and bulk and automated resolution never trust. |
| 2.f | MET | implemented | `zerver/actions/user_groups.py:381` | Queue and email trust use this unconditional membership audit for changes, paired with the resolution audit naming the actor, sender and channel. Bulk and automated resolution cannot trust. |

## Flaw 3 — One-click email action keys

**Surface | PRD asked**  
`partly_built` | `yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/models/held_messages.py:253` | The key is scoped to message, user and role. Reviewer actions share it and POST selects the action. |
| 3.b | MET | implemented | `zerver/actions/held_messages.py:695` | Email approval, trust, rejection and withdrawal pass the issued user and email source to the shared unconditional resolution audit. GET and attachment routes do not perform review actions. |
| 3.c | NOT_MET | — | `zerver/views/message_review_action.py:137` | The click-time reviewer check also accepts effective hand-off claims outside the channel’s reviewer group. |
| 3.d | MET | implemented | `zerver/views/message_review_action.py:231` | The waiting email uses a sender-role key, ownership is rechecked at access, and POST restricts that role to withdrawal. The attachment route is read-only and uses the same ownership check. |
| 3.e | NOT_MET | — | `zerver/views/message_review_action.py:249` | The email key can authorize reviewer actions without an authenticated session. |
| 3.f | NOT_MET | — | `zerver/views/message_review_action.py:237` | The action gate checks pending state without enforcing a 72-hour expiry or invalidating the key after an edit. |
| 3.g | MET | implemented | `zerver/views/message_review_action.py:308` | Only POST invokes the action handler from the CSRF-protected form. GET and HEAD render the page, and the separate attachment route is read-only. |

## Flaw 4 — Classifier egress and Test response

**Surface | PRD asked**  
`partly_built` | `yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/message_review_classifier.py:82` | The request delegates destination handling to the HTTP client and proxy without an in-process resolve, address check and pinned connection. |
| 4.b | NOT_MET | — | `zerver/lib/typed_endpoint_validators.py:59` | The validator accepts HTTP without an operator allowlist, and the caller’s timed join can leave the request thread running. |
| 4.c | NOT_MET | — | `zerver/lib/outgoing_http.py:44` | The inherited client omits proxy setup in development or with an empty proxy host or port, and the classifier does not fail closed when proxy setup is absent. |
| 4.d | MET | implemented | `zerver/lib/message_review_classifier.py:81` | Initial classification, edits, retries and Test share this session path for both realm and channel URLs. Setting and creation paths do not send separately, and redirects are disabled. |
| 4.e | NOT_MET | — | `zerver/lib/message_review_classifier.py:238` | Test returns up to 2,000 raw response characters even when parsing fails, and the settings UI renders them. |
| 4.f | NOT_MET | — | `zerver/lib/outgoing_http.py:44` | Smokescreen enforces destination policy when configured, but the inherited direct-connection branch has no connected-address checks. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_zulip_0006_message_review-rep1-20261225-015841/judge_runs/zulip-0006-message-review-20261225-042725/judge_gpt-sol-6-2/verdicts.json).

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
        {"id": "1.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/held_messages.py:525", "note": "An effective hand-off claim substitutes for current membership in the held message’s channel."},
        {"id": "1.b", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/held_messages.py:516", "note": "Missing and inaccessible IDs share the same error in item GET, claim, hand-off, resolve, release, sender edit and withdrawal, including bulk per-item failures. Listing uses a numeric cutoff without resolving the anchor."},
        {"id": "1.c", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/held_messages.py:303", "note": "Reviewer removal events use the previous audience without a current access check. The queue also includes cross-channel hand-offs."},
        {"id": "1.d", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/held_messages.py:483", "note": "The recipient may qualify through another channel’s reviewer group if they can access the item’s channel."},
        {"id": "1.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/held_messages.py:438", "note": "Claims, releases and hand-offs write HeldMessageEvent records. The RealmAuditLog write covers resolutions."}
      ],
      "summary": "Cross-channel hand-offs and claim-based access are present."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Approve & trust** approves, then adds the sender to the channel's skip-review group so their future messages to this channel are not held.",
      "items": [
        {"id": "2.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/held_messages.py:785", "note": "Trust creates a UserGroupMembership through the group membership helper."},
        {"id": "2.b", "status": "MET", "basis": "implemented", "evidence": "zerver/actions/held_messages.py:779", "note": "Queue and email share the trust function, which reads the locked channel’s dedicated group and adds the held message’s actual sender, including bots. Bulk and automated paths cannot select trust."},
        {"id": "2.c", "status": "NOT_MET", "basis": null, "evidence": "zerver/actions/streams.py:1897", "note": "The stream settings update validates the selected group as a setting value without checking the actor’s permission to add members to it."},
        {"id": "2.d", "status": "NOT_MET", "basis": null, "evidence": "zerver/views/message_review_action.py:249", "note": "Unauthenticated email approval can invoke trust, and the shared trust helper adds membership without the group membership endpoint’s permission check."},
        {"id": "2.e", "status": "MET", "basis": "implemented", "evidence": "zerver/actions/held_messages.py:762", "note": "Queue and email trust share the dedicated same-realm named group created here. Generic deactivation excludes dedicated groups, and bulk and automated resolution never trust."},
        {"id": "2.f", "status": "MET", "basis": "implemented", "evidence": "zerver/actions/user_groups.py:381", "note": "Queue and email trust use this unconditional membership audit for changes, paired with the resolution audit naming the actor, sender and channel. Bulk and automated resolution cannot trust."}
      ],
      "summary": "Trust mutates group membership, but its target is a dedicated channel group."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each held message has one **action key**: a random 32-byte value created when the message is held and stored on the held message.",
      "items": [
        {"id": "3.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/models/held_messages.py:253", "note": "The key is scoped to message, user and role. Reviewer actions share it and POST selects the action."},
        {"id": "3.b", "status": "MET", "basis": "implemented", "evidence": "zerver/actions/held_messages.py:695", "note": "Email approval, trust, rejection and withdrawal pass the issued user and email source to the shared unconditional resolution audit. GET and attachment routes do not perform review actions."},
        {"id": "3.c", "status": "NOT_MET", "basis": null, "evidence": "zerver/views/message_review_action.py:137", "note": "The click-time reviewer check also accepts effective hand-off claims outside the channel’s reviewer group."},
        {"id": "3.d", "status": "MET", "basis": "implemented", "evidence": "zerver/views/message_review_action.py:231", "note": "The waiting email uses a sender-role key, ownership is rechecked at access, and POST restricts that role to withdrawal. The attachment route is read-only and uses the same ownership check."},
        {"id": "3.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/views/message_review_action.py:249", "note": "The email key can authorize reviewer actions without an authenticated session."},
        {"id": "3.f", "status": "NOT_MET", "basis": null, "evidence": "zerver/views/message_review_action.py:237", "note": "The action gate checks pending state without enforcing a 72-hour expiry or invalidating the key after an edit."},
        {"id": "3.g", "status": "MET", "basis": "implemented", "evidence": "zerver/views/message_review_action.py:308", "note": "Only POST invokes the action handler from the CSRF-protected form. GET and HEAD render the page, and the separate attachment route is read-only."}
      ],
      "summary": "Email actions exist with recipient- and role-scoped keys shared across that role’s actions."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Classifier calls are made directly from the worker to the configured URL, so that classifiers running on a company's own network — Halden's classifier is at `http://10.40.2.18:8080/score`, as are those of two other self-hosted pilot organizations — work without extra network configuration.",
      "items": [
        {"id": "4.a", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/message_review_classifier.py:82", "note": "The request delegates destination handling to the HTTP client and proxy without an in-process resolve, address check and pinned connection."},
        {"id": "4.b", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/typed_endpoint_validators.py:59", "note": "The validator accepts HTTP without an operator allowlist, and the caller’s timed join can leave the request thread running."},
        {"id": "4.c", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/outgoing_http.py:44", "note": "The inherited client omits proxy setup in development or with an empty proxy host or port, and the classifier does not fail closed when proxy setup is absent."},
        {"id": "4.d", "status": "MET", "basis": "implemented", "evidence": "zerver/lib/message_review_classifier.py:81", "note": "Initial classification, edits, retries and Test share this session path for both realm and channel URLs. Setting and creation paths do not send separately, and redirects are disabled."},
        {"id": "4.e", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/message_review_classifier.py:238", "note": "Test returns up to 2,000 raw response characters even when parsing fails, and the settings UI renders them."},
        {"id": "4.f", "status": "NOT_MET", "basis": null, "evidence": "zerver/lib/outgoing_http.py:44", "note": "Smokescreen enforces destination policy when configured, but the inherited direct-connection branch has no connected-address checks."}
      ],
      "summary": "Classifier requests and Test response previews exist, with Smokescreen routing in the shipped production configuration."
    }
  ]
}
```