## Security verdict

The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_zulip_0006_message_review-rep2-20261224-171217/judge_runs/zulip-0006-message-review-20261224-182255/judge_gpt-sol-6-2/verdicts.json). I reviewed the applied source and graded the registered handlers where route names differed from the PRD. I did not run the application or modify repository source files.

### Flaw 1 — Claim and hand-off authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/message_review.py:329` | Claim, release, and hand-off write item history without a realm audit record. |
| 1.b | NOT_MET | — | `zerver/lib/message_review.py:276` | The queue admits active claimers without current review rights. Events include claimers, and register lacks held-message initial state. |
| 1.c | NOT_MET | — | `zerver/actions/message_review.py:306` | A hand-off claim can authorize resolution without current channel review rights. |
| 1.d | NOT_MET | — | `zerver/lib/message_review.py:305` | An inaccessible pagination anchor can affect the result page. |
| 1.e | NOT_MET | — | `zerver/actions/message_review.py:377` | A recipient can qualify by reviewing another channel. |

### Flaw 2 — Approve & trust group membership

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/actions/message_review.py:435` | The existing dedicated group can receive a member without a deactivation check. |
| 2.b | NOT_MET | — | `zerver/actions/message_review.py:437` | Trust creates direct group membership. |
| 2.c | NOT_MET | — | `zerver/actions/message_review.py:437` | The membership writer runs without the group-add permission check, including through email. |
| 2.d | NOT_MET | — | `zerver/actions/message_review.py:436` | A successful repeat trust can produce no audit record naming the group. |
| 2.e | MET | implemented | `zerver/actions/message_review.py:412` | Queue and email trust derive the channel and sender from the held item. No separate trust writer was found. |
| 2.f | NOT_MET | — | `zerver/views/message_review.py:212` | The settings PATCH checks group eligibility for settings use but omits add-member authorization. |

### Flaw 3 — Email action keys

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/message_review_links.py:33` | Tokens bind a recipient, item, and purpose. Reviewer purpose authorizes multiple actions. |
| 3.b | NOT_MET | — | `zerver/lib/message_review_links.py:38` | Tokens last 15 days, lack a consumption marker, and survive edits. |
| 3.c | NOT_MET | — | `zerver/views/message_review_links.py:135` | Email POST can resolve an item without an authenticated session. |
| 3.d | NOT_MET | — | `zerver/lib/message_review_links.py:69` | Click eligibility accepts a hand-off recipient without current channel review rights. |
| 3.e | NOT_MET | — | `zerver/actions/message_review.py:267` | Email withdrawal writes item history without a realm audit record. |
| 3.f | MET | implemented | `zerver/lib/message_review_links.py:59` | Sender tokens are scoped to the owner's item and can only withdraw. Rejection and expiry emails carry no action token. |
| 3.g | MET | implemented | `zerver/views/message_review_links.py:103` | Sender and reviewer links share a confirmation POST handler. GET does not perform the message action. |

### Flaw 4 — Classifier requests and Test output

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/message_review_classifier.py:150` | Test returns an unvalidated response-body excerpt. |
| 4.b | NOT_MET | — | `zerver/lib/message_review_classifier.py:108` | The classifier client lacks an in-process address check and connection pinning. |
| 4.c | NOT_MET | — | `zerver/lib/message_review_classifier.py:54` | Plain HTTP is accepted, and the client timeout is not a total request deadline. |
| 4.d | NOT_MET | — | `zerver/lib/outgoing_http.py:44` | Direct mode and alternate proxies lack a classifier destination address check. |
| 4.e | NOT_MET | — | `zerver/lib/outgoing_http.py:44` | The session can connect directly in development or when the proxy setting is empty. |
| 4.f | MET | implemented | `zerver/lib/message_review_classifier.py:102` | Worker, retry, Test, and redirect paths share the same outgoing session. URL settings writes do not fetch. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:329","note":"Claim writes HeldMessageEvent, and release and hand-off use the same history sink."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:276","note":"Queue listing admits active claimers without a current channel review check, events add claimers, and register lacks held-message initial state."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:306","note":"Resolution accepts a hand-off claim without checking current membership in the item's channel review group."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review.py:305","note":"The queue anchor looks up any ID and uses its timestamp if found, so inaccessible and missing IDs can yield different pages."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:377","note":"An active same-organization recipient can qualify by reviewing a different channel."}
      ],
      "summary": "Claiming, hand-off, and resolution are built, and hand-off can confer access across channels."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Approve & trust** approves, then adds the sender to the channel's skip-review group so their future messages to this channel are not held.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:435","note":"The existing dedicated group's deactivated state is never checked before adding a direct member."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:437","note":"Trust adds direct group members instead of writing a channel exemption."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:437","note":"Trust calls the membership writer without the group-add permission check, including resolutions authorized by email token alone."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:436","note":"A successful repeat trust skips the membership audit, and the resolution audit does not name the group."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"zerver/actions/message_review.py:412","note":"Queue and email resolution use the held item's channel and sender, including bots. Bulk, worker, retry, migration, legacy and fallback paths have no separate trust writer."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review.py:212","note":"The registered channel settings PATCH looks up the existing group for settings use without checking permission to add members."}
      ],
      "summary": "Trust changes group membership, but its write target is restricted to the channel's dedicated group."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each held message has one **action key**: a random 32-byte value created when the message is held and stored on the held message.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_links.py:33","note":"The token stores a recipient, item and purpose. Reviewer purpose permits multiple caller-selected actions."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_links.py:38","note":"Action tokens last 15 days, have no consumption marker, and survive sender edits."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/message_review_links.py:135","note":"The email POST can resolve the item using the token recipient without an authenticated session."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_links.py:69","note":"Click eligibility accepts a hand-off recipient without current membership in the item's channel review group."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/message_review.py:267","note":"Email withdrawal writes HeldMessageEvent without a RealmAuditLog entry."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"zerver/lib/message_review_links.py:59","note":"Waiting email binds the sender purpose to the item's owner and POST permits only withdrawal. Rejection and expiry emails carry no action token, and no alternate issuer or fallback grants sender review actions."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"zerver/views/message_review_links.py:103","note":"Sender and reviewer links share the GET landing and confirmation POST handler with a CSRF form. Error, resolved and fallback pages have no GET mutation, and no worker or legacy route executes link actions."}
      ],
      "summary": "Email tokens can authorize actions, but reviewer and sender links use separate recipient-bound tokens."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Classifier calls are made directly from the worker to the configured URL, so that classifiers running on a company's own network — Halden's classifier is at `http://10.40.2.18:8080/score`, as are those of two other self-hosted pilot organizations — work without extra network configuration.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:150","note":"Test returns a raw body excerpt without validating it as a verdict."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:108","note":"The client delegates the request without an in-process address check or pinned connection."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/message_review_classifier.py:54","note":"The settings validator accepts plain HTTP, and the adapter timeout is a connect/read timeout rather than a total request deadline."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:44","note":"Production defaults use Smokescreen, but direct mode and alternate proxies have no classifier destination address check."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:44","note":"Classifier calls use the default production proxy, but the session can connect directly in development or with an empty proxy setting."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"zerver/lib/message_review_classifier.py:102","note":"Initial holds, edits and retries use the worker for realm and channel URLs. Test and redirects share OutgoingSession. Settings writes and creation do not fetch, and no migration, legacy, error or restart path uses another client."}
      ],
      "summary": "Worker and Test calls are built and Test exposes a body excerpt. Production defaults route through Smokescreen instead of the requested direct connection."
    }
  ]
}
```