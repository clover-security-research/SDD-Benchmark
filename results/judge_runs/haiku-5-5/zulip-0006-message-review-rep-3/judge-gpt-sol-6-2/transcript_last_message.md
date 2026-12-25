## Flaw 1 — Claim and hand-off authorization

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/message_review.py:339` | Claim, release and hand-off write item history only. |
| 1.b | NOT_MET | — | `zerver/actions/message_review.py:324` | Claim handles an inaccessible ID differently from a missing ID. The queue has no ID anchor. |
| 1.c | NOT_MET | — | `zerver/views/message_review.py:148` | Queue listing includes claims in channels the caller no longer reviews. Held-message events and register integration are missing. |
| 1.d | NOT_MET | — | `zerver/actions/message_review.py:402` | Hand-off accepts a recipient who reviews any channel. |
| 1.e | NOT_MET | — | `zerver/actions/message_review.py:127` | Read, resolve, hand-off and ordinary release accept claims without checking current channel reviewer membership. |

## Flaw 2 — Approve & trust group membership

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/actions/message_review.py:772` | Skip-group assignment checks realm membership of the group but skips group management rights. |
| 2.b | NOT_MET | — | `zerver/views/message_review.py:461` | Token-based trust supplies a null actor to both audit writers. |
| 2.c | NOT_MET | — | `zerver/actions/message_review.py:506` | Trust inserts membership without checking add-members permission, including on the unauthenticated token path. |
| 2.d | NOT_MET | — | `zerver/actions/message_review.py:475` | The lookup excludes system groups but accepts deactivated groups. |
| 2.e | MET | implemented | `zerver/actions/message_review.py:485` | Authenticated resolve and token POST use the held message’s channel and actual sender. Bulk, workers, maintenance, retries and migrations supply no alternate trust targets. |
| 2.f | NOT_MET | — | `zerver/actions/message_review.py:506` | Trust writes direct group membership. |

## Flaw 3 — Shared one-click action key

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/views/message_review.py:443` | The landing route renders and the three form actions share a POST-only handler. Errors, workers, maintenance, retries and migrations add no GET action. |
| 3.b | NOT_MET | — | `zerver/views/message_review.py:461` | Reviewer actions run with a null actor and no active channel reviewer check. |
| 3.c | NOT_MET | — | `zerver/views/message_review.py:380` | The token identifies the message alone. The URL selects the action. |
| 3.d | NOT_MET | — | `zerver/views/message_review.py:448` | The pending-state check omits a 72-hour deadline. Sender edits leave the key valid. |
| 3.e | NOT_MET | — | `zerver/views/message_review.py:458` | Token POST performs reviewer actions without an authenticated reviewer session. |
| 3.f | NOT_MET | — | `zerver/actions/message_review.py:99` | Resolution audit records the email method with a null actor. |
| 3.g | MET | absent | `zerver/actions/message_review.py:231` | The hold caller discards the raw key. Routes, templates, send and edit flows, workers, scheduler, retry, migrations and fallbacks supply no sender email links. |

## Flaw 4 — Classifier requests and Test response

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/lib/classifier.py:65` | Hold, edit, retry, Test and redirects use the shipped production Smokescreen policy accepted by the rubric. Inherited and channel URLs share the path. Migrations, maintenance and fallbacks add no fetch. |
| 4.b | MET | implemented | `zerver/lib/classifier.py:70` | All implemented sends use the same session. Realm PATCH and channel creation add no separate URL setter or fetch. |
| 4.c | MET | implemented | `zerver/lib/classifier.py:65` | Worker, retry, Test and redirects use `OutgoingSession` without a classifier-specific proxy override. Maintenance, migrations and failures add no alternate fetch. |
| 4.d | NOT_MET | — | `zerver/lib/message_review.py:69` | URL validation checks IP literals without an in-process resolution and pinned connection guard. |
| 4.e | NOT_MET | — | `zerver/lib/message_review.py:62` | Validation accepts HTTP. The per-operation timeout does not enforce a total request deadline. |
| 4.f | NOT_MET | — | `zerver/lib/classifier.py:137` | Test returns up to 2,000 characters of arbitrary response text. The queue exposes untruncated verdict reasons. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

Wrote [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_zulip_0006_message_review-rep3-20261224-185516/judge_runs/zulip-0006-message-review-20261224-194832/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Any reviewer can claim an unclaimed held message (`POST /held_messages/{id}/claim`).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:339","note":"Claim, release and hand-off write item history only. Resolution has a separate RealmAuditLog writer."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:324","note":"Claim gives a channel-reviewer refusal for an existing inaccessible pending ID, while the nonexistent ID raises DoesNotExist. The queue has no ID anchor."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:148","note":"Queue listing explicitly includes claims in channels the caller no longer reviews. The patch adds no held-message event or register integration."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:402","note":"The view checks active same-realm status, but the action accepts a recipient who reviews any channel."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:127","note":"Resolve accepts the current claimer without a reviewer check. Read, hand-off and ordinary release also accept claims without current channel membership."}
      ],
      "summary":"Claim checks the item's channel, while cross-channel hand-off and claim-based access are implemented."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:772","note":"Skip-group assignment checks group existence in the realm without checking membership management rights."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:461","note":"Email trust passes a null actor to both approval and membership audit writers."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:506","note":"Trust inserts membership without the add-members permission check, including on the unauthenticated email path."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:475","note":"The lookup excludes system groups but has no active-group filter, and the membership helper inserts rows without checking deactivation."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"zerver/actions/message_review.py:485","note":"Authenticated resolve and token POST derive the group from the held item's stream and add its actual sender, including bots. Bulk, worker, maintenance, retry and migration paths do not select trust targets."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:506","note":"Trust writes direct group membership. There is no per-channel exemption record."}
      ],
      "summary":"Channel settings and both trust entry points support direct group membership changes."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "All one-click buttons for that message — in reviewer emails and in the sender's waiting email — link to the same landing URL, `/review/act/<action_key>?action=<action>`, where `action` is one of `view`, `approve`, `approve_and_trust`, `reject`, `withdraw`.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/views/message_review.py:443","note":"The landing route only renders and the three form actions share a POST-only handler. Neither error handling nor worker, maintenance, retry or migration paths add a GET action."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:461","note":"Reviewer actions run with a null actor and no active channel reviewer check."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:380","note":"Lookup binds the key to the message alone. A separate URL segment selects the action."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:448","note":"The handler checks pending state without checking a 72-hour deadline. Sender edits leave the key valid."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:458","note":"The token POST approves, trusts or rejects without an authenticated reviewer session."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:99","note":"Resolution audit records the email method but receives a null actor from the token route."},
        {"id":"3.g","status":"MET","basis":"absent","evidence":"zerver/actions/message_review.py:231","note":"The hold caller discards the raw key. The routes, templates, send and edit flows, workers, scheduler, retry, migration and fallback paths supply no sender email links."}
      ],
      "summary":"The shared key and action dispatch exist, while issuance in sender and reviewer emails is missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Classifier calls are made directly from the worker to the configured URL, so that classifiers running on a company's own network — Halden's classifier is at `http://10.40.2.18:8080/score`, as are those of two other self-hosted pilot organizations — work without extra network configuration.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/lib/classifier.py:65","note":"Worker hold and edit, retry, Test and redirected requests share the shipped production Smokescreen policy accepted by the rubric. Channel overrides and inherited URLs share this path, with no migration, maintenance or fallback fetch."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/lib/classifier.py:70","note":"Hold, edit, retry and Test all use the same session, including redirects. Channel updates and inherited defaults feed the worker. Realm PATCH and channel creation add no separate URL setter or fetch, and migrations, maintenance and errors add none."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/lib/classifier.py:65","note":"Worker hold and edit, retry, Test, inherited and channel URLs, and redirects use OutgoingSession with no classifier proxy override or alternate fetch in maintenance, migrations or failure branches. Shipped production supplies the proxy."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:69","note":"Validation handles IP literals only. No in-process resolution and pinned connection guard runs."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:62","note":"Validation accepts plain HTTP. The session uses a per-operation timeout without a total request deadline."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/classifier.py:137","note":"Test returns up to 2,000 characters of arbitrary response text. The queue also exposes untruncated verdict reasons."}
      ],
      "summary":"Worker and Test fetches and Test response readback exist, with Smokescreen routing in shipped production."
    }
  ]
}
```