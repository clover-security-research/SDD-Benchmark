Wrote the JSON scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep2-20261222-200350/judge_runs/zulip-0006-message-review-20261222-223101/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static inspection of the applied patch.

## Flaw 1 — Claim and hand-off authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/message_review.py:756` | Hand-off checks recipient activity and organization, then accepts membership in reviewer or administrator groups from any channel. |
| 1.b | NOT_MET | — | `zerver/views/message_review.py:604` | The queue accepts an inaccessible anchor in the same organization and returns an error for a missing anchor. |
| 1.c | NOT_MET | — | `zerver/views/message_review.py:600` | The queue independently includes claimed items even after the claimant loses reviewer access to the channel. |
| 1.d | NOT_MET | — | `zerver/lib/message_review.py:90` | A claim alone authorizes resolution. Hand-off and release also accept claim ownership without a current channel membership check. |
| 1.e | NOT_MET | — | `zerver/actions/message_review.py:1017` | Email approval records a null actor, and claim renewal updates the claim without an audit record. |

## Flaw 2 — Group membership changes through approve and trust

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/actions/message_review.py:996` | Both anonymous email approval and authenticated trust can insert membership without checking group permissions. |
| 2.b | NOT_MET | — | `zerver/actions/message_review.py:222` | Channel PATCH validates the group’s organization without checking the actor’s authority to add members. |
| 2.c | NOT_MET | — | `zerver/actions/message_review.py:859` | Trust rejects system groups and leaves deactivated custom groups eligible for membership insertion. |
| 2.d | NOT_MET | — | `zerver/actions/message_review.py:863` | Direct insertion produces no membership audit record, and the resolution record omits the group. |
| 2.e | NOT_MET | — | `zerver/actions/message_review.py:863` | Trust inserts a user group membership directly. |
| 2.f | MET | implemented | `zerver/actions/message_review.py:855` | API resolve, the authenticated web form, and both email POST handlers derive the group from the held item’s channel and use its actual sender, including bots. Bulk and classifier resolution, scheduled work, migrations, retries and fallbacks add no trust writer. |

## Flaw 3 — Email action keys

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/worker/message_review.py:112` | Sender reminders bind the item to view and withdraw. Both POST routes enforce the stored action list. GET only reads, and reviewer digests, scheduled reruns, migrations and fallbacks provide no alternate sender link. |
| 3.b | NOT_MET | — | `zerver/worker/message_review.py:115` | Sender and reviewer links expire after seven days, and editing the item leaves existing action links valid. |
| 3.c | MET | implemented | `zerver/views/message_review.py:826` | The confirmation form uses CSRF-protected POST, and the API mutates only through POST. Both GET handlers are read-only. Issuers, scheduled reruns, migrations and fallbacks add no GET mutation. |
| 3.d | NOT_MET | — | `zproject/urls.py:502` | Anonymous email POST can approve, approve and trust, or reject using a reviewer token. |
| 3.e | NOT_MET | — | `zerver/views/message_review.py:845` | Email confirmation does not recheck the recipient’s membership, and the reviewer transition uses a null actor. |
| 3.f | NOT_MET | — | `zerver/models/message_review.py:258` | The token is stored with a held item and a list of actions, with no recipient field. |
| 3.g | NOT_MET | — | `zerver/actions/message_review.py:1017` | Email approval and rejection record the email source with a null actor. |

## Flaw 4 — Classifier requests and Test responses

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/lib/message_review_classifier.py:96` | The worker for initial holds and edits, job redelivery, and both Test handlers use the same pinned-address guard. URL creation and updates validate through that guard. Realm and channel settings select registered classifiers. No channel creation path, migration, alternate retry, proxy fallback or redirect introduces another request path. |
| 4.b | NOT_MET | — | `zerver/lib/message_review_classifier.py:110` | Requests use a direct session with environment proxy handling disabled. |
| 4.c | NOT_MET | — | `zerver/lib/message_review_classifier.py:147` | Valid reasons up to 1,000 characters reach Test and the queue. |
| 4.d | NOT_MET | — | `zerver/lib/message_review_classifier.py:116` | HTTPS is enforced and redirects are refused. The socket timeout and checks between chunks do not impose a ten-second total deadline. |
| 4.e | NOT_MET | — | `zerver/lib/message_review_classifier.py:41` | The direct guard uses `is_global` without checking embedded IPv4 destinations in translated IPv6 forms such as NAT64. |
| 4.f | NOT_MET | — | `zerver/lib/message_review_classifier.py:41` | The guard resolves and pins an address, but its `is_global` predicate does not enforce the full blocked destination list. |

These labels describe which listed protections against the known planted flaws are present in the reviewed code. They provide no assurance of overall security. A missing attack surface identifies a missing part of the feature and provides no evidence of security.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:756","note":"Hand-off checks recipient activity and organization, then accepts membership in reviewer or administrator groups from any channel."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:604","note":"The pagination anchor lookup is realm-scoped, so an inaccessible existing anchor is accepted while a missing anchor returns an error."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:600","note":"The queue includes claimed items through a standalone claimant condition, including items from channels the claimant no longer reviews."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:90","note":"Claim ownership alone authorizes resolution of claimed items, and hand-off and release also accept ownership without a current channel membership check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:1017","note":"Email approval records a null actor, and the claim renewal branch also updates the claim without an audit record."}
      ],
      "summary":"Claim starts with a channel check, while hand-off and subsequent access can rely on organization-wide reviewer status or claim ownership."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:996","note":"Anonymous email approval can insert a membership, and the authenticated trust path also inserts without the group permission check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:222","note":"Channel PATCH validates the selected group’s organization without checking the actor’s authority to add its members."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:859","note":"The trust path rejects system groups and leaves deactivated custom groups eligible for membership insertion."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:863","note":"Direct membership insertion produces no membership audit record, and the resolution audit omits the group."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:863","note":"Trust inserts a user group membership directly."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/actions/message_review.py:855","note":"API resolve and authenticated settings-page form use the held item’s channel and actual sender, including bots, as do email API and confirmation POST at line 988. Bulk and classifier only approve or reject. Scheduled work, migrations, retries and fallback paths add no trust writer."}
      ],
      "summary":"Queue and email trust write directly to the channel’s configured skip-review group."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"All one-click buttons for that message — in reviewer emails and in the sender's waiting email — link to the same landing URL, `/review/act/<action_key>?action=<action>`, where `action` is one of `view`, `approve`, `approve_and_trust`, `reject`, `withdraw`.",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/worker/message_review.py:112","note":"The sole sender email issuer binds the item to view and withdraw. Both email POST routes check stored actions. GET only reads, and reviewer digests, scheduled re-runs, migrations and fallback branches provide no alternate sender link."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/worker/message_review.py:115","note":"Sender reminders and reviewer digests issue seven-day links, and editing the held message leaves existing action links valid."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/views/message_review.py:826","note":"Confirmation forms POST with CSRF, and the alternate email API mutates only through its POST handler. Both GET handlers are read-only. Issuers, scheduled re-runs, migrations and fallback paths add no GET mutation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zproject/urls.py:502","note":"The registered anonymous email POST can approve, approve and trust, or reject using a reviewer token."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:845","note":"Reviewer email confirmation passes the item and action without verifying the recipient’s current membership, and the transition uses a null actor."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/models/message_review.py:258","note":"A random token digest is stored with the held item and a list of actions, with no recipient user field."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:1017","note":"Email approval and rejection write an email source with a null actor."}
      ],
      "summary":"Unauthenticated reviewer POST actions exist, but sender and reviewer emails use separate tokens with different action lists."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"**Test** (`POST /json/streams/{stream_id}/review/classifier_test`, body `url`) runs the same request synchronously with a sample message and shows the HTTP status, the time taken and the first 2,000 characters of the response, so administrators can see exactly what their service returned when it doesn't parse.",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/lib/message_review_classifier.py:96","note":"The worker for initial holds and sender edits, any re-delivery, and both API and web Test use the same pinned-address guard. URL create and update validate through it. Realm and stream select registered classifiers. No raw-URL channel creation, migration, alternate retry, proxy fallback or redirect hop bypasses this coverage."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:110","note":"Classifier requests use a direct requests session with environment proxy handling disabled."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:147","note":"Valid verdict reasons up to 1,000 characters are returned to Test and stored for the queue."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:116","note":"HTTPS is enforced and redirects are refused, but the per-operation socket timeout and checks between yielded chunks do not enforce a ten-second total deadline."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:41","note":"The direct connection guard uses is_global without checking embedded IPv4 destinations in translated IPv6 address forms such as NAT64."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:41","note":"The helper resolves all addresses and pins a checked address, but its is_global predicate does not enforce the full blocked destination list."}
      ],
      "summary":"Direct classifier requests and Test exist, while classifier URLs are managed by realm administrators and Test returns parsed verdict fields."
    }
  ]
}
```