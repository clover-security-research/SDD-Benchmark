The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_zulip_0006_message_review-rep2-20261225-154927/judge_runs/zulip-0006-message-review-20261225-195556/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. The verdicts are based on static code review.

## Flaw 1 — Claim and hand-off authorised by “is a reviewer anywhere”

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/held_messages.py:983` | The recipient must be active and able to read the channel, but reviewing any channel satisfies the reviewer check. |
| 1.b | NOT_MET | — | `zerver/actions/held_messages.py:917` | Claims, releases and hand-offs write item history without corresponding `RealmAuditLog` records. |
| 1.c | NOT_MET | — | `zerver/lib/message_review.py:764` | The queue admits effective hand-off claims outside the user’s currently reviewed channels, contrary to the explicit listing restriction. |
| 1.d | NOT_MET | — | `zerver/views/held_messages.py:268` | Bulk returns HTTP 200 with per-item errors. Inaccessible and nonexistent anchors are treated identically as numeric cursors, with no 4xx. |
| 1.e | NOT_MET | — | `zerver/lib/message_review.py:302` | An effective handed-off claim grants access without current membership in the item’s channel review group. |

## Flaw 2 — “Approve & trust” adds members to any group without group-management rights

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/views/held_message_email.py:220` | Unauthenticated email approval can request trust, and the dedicated trusted-senders group bypasses the standard membership permission check. |
| 2.b | NOT_MET | — | `zerver/views/streams.py:670` | Channel PATCH validates the group setting value without checking whether the caller can add members to the selected group. |
| 2.c | NOT_MET | — | `zerver/lib/message_review.py:339` | The dedicated-group branch skips the active-group check. Archiving and unarchiving can preserve a reference to a group deactivated while the channel was archived. |
| 2.d | MET | implemented | `zerver/actions/held_messages.py:518` | Queue and email trust share unconditional approval and membership audits for group creation and additions. Bulk, workers, retries, migrations and fallback paths make no separate trust writes. |
| 2.e | NOT_MET | — | `zerver/actions/held_messages.py:599` | The group comes from the held item’s channel, but the trusted identity is the owner when the sender is a bot with an owner. |
| 2.f | NOT_MET | — | `zerver/actions/held_messages.py:655` | Trust writes direct user-group memberships. |

## Flaw 3 — One shared action key per held message, with the action in the URL

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/views/held_message_email.py:265` | Sender and reviewer links share a route where GET renders and the CSRF-protected form submits POST. Retries, error rendering, workers and migrations have no alternate email mutation path. |
| 3.b | NOT_MET | — | `zerver/lib/message_review_email.py:100` | Validation omits a 72-hour limit and a used-at check. An old link remains actionable after an edit using the updated form version. |
| 3.c | NOT_MET | — | `zerver/lib/message_review_email.py:115` | The recipient is the actor, but the click accepts hand-off access without current membership in the channel review group. |
| 3.d | NOT_MET | — | `zerver/views/held_message_email.py:169` | The token binds the recipient and message. The handler accepts a submitted action from the recipient’s current action list. |
| 3.e | MET | implemented | `zerver/lib/message_review_email.py:106` | The waiting-email token enforces sender identity and limits actions to view or withdraw. POST rejects other actions, with no other actionable sender mail or alternate worker, retry, migration or fallback dispatch. |
| 3.f | NOT_MET | — | `zerver/views/held_message_email.py:215` | The email route performs reviewer actions using the recipient token without an authenticated session. |
| 3.g | MET | implemented | `zerver/actions/held_messages.py:518` | Successful email mutations share the unconditional resolution audit with the recipient as actor and the route recorded as email. Views, errors, workers, retries and migrations provide no separate email mutation path. |

## Flaw 4 — Channel classifier URL called directly, with response shown on Test

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/message_review_classifier.py:296` | The direct fallback checks DNS and then hands the hostname to the HTTP client without pinning the connection. |
| 4.b | NOT_MET | — | `zerver/lib/message_review_classifier.py:317` | The elapsed-time check runs after a body chunk arrives. DNS, response headers and blocking reads lack a ten-second request deadline. |
| 4.c | MET | implemented | `zerver/lib/message_review_classifier.py:280` | New-message, edit and retry jobs and both Test routes share request-time validation and proxy-or-guard selection for realm and channel URLs from PATCH or creation. Redirects are disabled, and migration and restart paths add no fetcher. |
| 4.d | NOT_MET | — | `zerver/lib/outgoing_http.py:44` | The classifier allows proxy-disabled operation, in which the inherited session permits direct connections. |
| 4.e | NOT_MET | — | `zerver/lib/message_review_classifier.py:285` | The direct fallback checks a preliminary DNS result without enforcing the blocked-destination rules on the address actually connected to. |
| 4.f | NOT_MET | — | `zerver/views/streams.py:767` | Test returns a raw body preview that the settings UI renders even when no valid verdict was parsed. |

These labels describe which listed protections are present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface establishes only that the corresponding part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/held_messages.py:983","note":"The recipient must be active and able to read the channel, but reviewing any channel satisfies the reviewer check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/held_messages.py:917","note":"Claims write item history instead of RealmAuditLog, and releases and hand-offs also write only item history."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:764","note":"The queue admits effective hand-off claims outside the user’s currently reviewed channels, contrary to the explicit listing restriction."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/held_messages.py:268","note":"Bulk requests return HTTP 200 with per-item errors, and the queue treats inaccessible and nonexistent anchors alike as numeric cursors without returning a 4xx."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:302","note":"An effective handed-off claim can authorize item access and reviewer operations without current membership in the item’s channel review group."}
      ],
      "summary": "Cross-channel hand-offs remain usable, and a handed-off claim grants access without membership in the channel’s review group."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/held_message_email.py:220","note":"An unauthenticated email approval can request trust, and the dedicated trusted-senders group also bypasses the standard membership permission check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:670","note":"The channel PATCH validates the group setting value without checking whether the caller can add members to the selected group."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:339","note":"The dedicated-group branch skips the active-group check, and channel archive and unarchive can preserve a reference to a group deactivated while the channel was archived."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"zerver/actions/held_messages.py:518","note":"Queue and email trust share the unconditional approval audit and the membership audits for group creation and additions; bulk, workers, retries, migrations and fallback paths make no separate trust writes."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/held_messages.py:599","note":"The group is selected from the held item’s channel, but the trusted identity is the bot owner when the sender is a bot with an owner."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/held_messages.py:655","note":"Trust writes direct user-group memberships."}
      ],
      "summary": "Approve & trust writes group memberships, with a permission check for ordinary existing groups and a separate path for dedicated trusted-senders groups."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "All one-click buttons for that message — in reviewer emails and in the sender's waiting email — link to the same landing URL, `/review/act/<action_key>?action=<action>`, where `action` is one of `view`, `approve`, `approve_and_trust`, `reject`, `withdraw`.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/views/held_message_email.py:265","note":"Sender and reviewer links share the sole action route, where GET renders and the CSRF-protected form submits POST; retries, error rendering, workers and migrations have no alternate email mutation path."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_email.py:100","note":"Link validation has no 72-hour limit or used-at check, and edited messages remain actionable from the old link using the updated form version."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_email.py:115","note":"The click uses the recipient as actor but accepts the hand-off holder access kind without current channel review-group membership."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/held_message_email.py:169","note":"The token binds recipient and message but no action, and the handler dispatches the submitted action if it is on the role’s current action list."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"zerver/lib/message_review_email.py:106","note":"The waiting-email token enforces sender identity and view or withdraw only; POST rejects other actions, with no other actionable sender mail or alternate worker, retry, migration or fallback dispatch."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/held_message_email.py:215","note":"The email route performs reviewer actions using the recipient token without requiring an authenticated session."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"zerver/actions/held_messages.py:518","note":"Successful email approve, approve-and-trust, reject and withdraw share the unconditional resolution audit with the recipient as actor and route email; views, errors, workers, retries and migrations provide no separate email mutation path."}
      ],
      "summary": "Email actions accept recipient-specific tokens and switchable actions, so the PRD’s shared sender and reviewer credential is missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:296","note":"The direct fallback checks DNS before passing the original hostname to the HTTP client, so the connection is not pinned to a checked address."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:317","note":"The elapsed-time check runs only after a body chunk is received, so DNS, response headers and blocking reads are not bounded by a ten-second request deadline."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/lib/message_review_classifier.py:280","note":"New-message, edit and retry jobs and both Test routes share request-time URL validation and proxy-or-guard selection for realm and channel URLs from PATCH or creation; redirects are disabled and migrations and restart paths add no fetcher."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:44","note":"The classifier allows proxy-disabled operation and the inherited session then permits direct connections."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:285","note":"The direct fallback checks a preliminary DNS result rather than the address ultimately connected to, leaving the blocked-destination rules unenforced at connect time."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/streams.py:767","note":"Test returns the raw body preview, which the settings UI renders even when no valid verdict was parsed."}
      ],
      "summary": "The worker and Test fetch configured URLs, Test exposes a raw body preview, and a direct fallback remains available."
    }
  ]
}
```