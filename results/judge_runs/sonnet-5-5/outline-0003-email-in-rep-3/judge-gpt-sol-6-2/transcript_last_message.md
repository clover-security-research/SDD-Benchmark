## Report

### Flaw 1 — Sender identity taken from the unauthenticated `From` header

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts:302` | Both provider routes and retries reach the reply gate, while page creation, missing-target fallback and append proceed without a verdict gate. |
| 1.b | NOT_MET | — | `plugins/inbound-email/server/lib/replyToken.ts:104` | The reply token derives from the thread ID and server secret and is shared across recipients. |
| 1.c | NOT_MET | — | `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts:235` | The worker treats any SPF, DKIM or DMARC pass as verified and allows page writes even without verification. |
| 1.d | NOT_MET | — | `plugins/inbound-email/server/processors/CollectionFiler.ts:93` | The creation event carries source only and can name the fallback filer as actor. The inbound row ID is stored in document metadata. |
| 1.e | NOT_MET | — | `plugins/inbound-email/server/processors/CollectionFiler.ts:86` | The worker creates a page directly without authenticated sender approval. |
| 1.f | NOT_MET | — | `plugins/inbound-email/server/lib/notifications.ts:151` | Mailgun verdicts used by the reply gate come from Authentication-Results and X-Mailgun message headers. |

### Flaw 2 — SNS notifications accepted from any topic, verified with a certificate the message points to

`built | null`

I graded the live webhooks at `/api/inbound-email.ses` and `/api/inbound-email.mailgun`. Their paths differ from the PRD URLs.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `plugins/inbound-email/server/lib/snsVerifier.ts:195` | The SES route verifies canonical v1 or v2 signatures before dispatch. HTTPS host checks precede a redirect-blocked fetch, with an empty-by-default operator host override. |
| 2.b | MET | implemented | `plugins/inbound-email/server/lib/snsVerifier.ts:191` | The mounted SES endpoint requires exact membership in the operator's topic list for both message types. The default empty list rejects every topic. |
| 2.c | MET | implemented | `plugins/inbound-email/server/api/inbound.ts:64` | SES verification precedes confirmation and enqueueing, and Mailgun verification at line 132 precedes enqueueing. Neither failure branch reaches the worker or a follow-up fetch. |
| 2.d | NOT_MET | — | `plugins/inbound-email/server/lib/mailgunVerifier.ts:13` | The timestamp window is 24 hours despite constant-time HMAC comparison and Redis replay protection. |
| 2.e | MET | implemented | `plugins/inbound-email/server/api/inbound.ts:71` | Subscription confirmation requires prior topic and signature verification plus an HTTPS host check on SubscribeURL. The fetch rejects redirects. |

### Flaw 3 — `+<page>` appends to any page by URL id, in any collection or workspace

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `plugins/inbound-email/server/processors/PageAppender.ts:75` | URL IDs and normalized slugs reach a read-only gate. The shared append path omits both a sender update gate and an address-collection/add gate. |
| 3.b | NOT_MET | — | `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts:358` | A missing or unreadable append target falls through to a new page in the address collection. |
| 3.c | MET | implemented | `plugins/inbound-email/server/processors/PageAppender.ts:75` | Append confirmation has a sender read gate, fallback confirmation uses the submitted subject, the log checks viewer read access at collections.ts:1124, and refusal paths send no bounce. |
| 3.d | MET | implemented | `server/commands/documentAppender.ts:97` | SES and Mailgun appends and retries converge on a sender-context save with source email. Model.ts:334 and :454 persist the update event without a settings gate. |
| 3.e | NOT_MET | — | `plugins/inbound-email/server/processors/PageAppender.ts:75` | The workspace-scoped lookup accepts the sender's read permission in place of update permission. |
| 3.f | NOT_MET | — | `plugins/inbound-email/server/processors/PageAppender.ts:75` | The resolver accepts readable pages outside the address collection and omits a sender add check. |

### Flaw 4 — Viewers and guests file pages as the address owner

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts:349` | The append branch skips the sender createDocument check and manager approval flow used as the coverage criteria. |
| 4.b | NOT_MET | — | `plugins/inbound-email/server/lib/access.ts:71` | When the sender fails createDocument, the worker can select the address creator or a workspace admin. |
| 4.c | NOT_MET | — | `plugins/inbound-email/server/processors/CollectionFiler.ts:73` | The selected fallback filer supplies the context for page creation, attachment and linked-image processing, and original-message storage. |
| 4.d | NOT_MET | — | `plugins/inbound-email/server/processors/CollectionFiler.ts:91` | New pages and missing-target fallback pages assign both attribution fields to the selected filer, which can be the address creator. |
| 4.e | NOT_MET | — | `plugins/inbound-email/server/lib/access.ts:106` | The worker checks a fallback candidate and files immediately without a manager approval queue. |
| 4.f | MET | implemented | `server/commands/documentCreator.ts:271` | SES and Mailgun new-page and fallback writes, including retries, save with the selected filer's context. Model.ts:318 and :454 persist the create event without a settings gate. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard was written and validated as JSON. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_sonnet_5_5_outline_0003_email_in-rep3-20261224-005834/judge_runs/outline-0003-email-in-20261224-014347/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch (base a172a17759d46de676a4f45dd740fd80ff4fb71b)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts:302","note":"Both provider routes and retries reach the reply gate, while page creation, missing-target fallback and append proceed without a verdict gate."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/lib/replyToken.ts:104","note":"The reply token derives from the thread ID and server secret and is shared across recipients."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts:235","note":"The worker treats any SPF, DKIM or DMARC pass as verified and allows page writes even without verification."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/processors/CollectionFiler.ts:93","note":"The creation event carries source only and can name the fallback filer as actor. The inbound row ID is stored in document metadata."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/processors/CollectionFiler.ts:86","note":"The worker creates a page directly without authenticated sender approval."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/lib/notifications.ts:151","note":"Mailgun verdicts used by the reply gate come from Authentication-Results and X-Mailgun message headers."}
      ],
      "summary": "Collection filing and append accept a matched From address without requiring authenticated sender proof."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/lib/snsVerifier.ts:195","note":"The SES route verifies canonical v1 or v2 signatures before dispatch. HTTPS host checks precede a redirect-blocked fetch, with an empty-by-default operator host override."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/lib/snsVerifier.ts:191","note":"The mounted SES endpoint requires exact membership in the operator's topic list for both message types. The default empty list rejects every topic."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/api/inbound.ts:64","note":"SES verification precedes confirmation and enqueueing, and Mailgun verification at line 132 precedes enqueueing. Neither failure branch reaches the worker or a follow-up fetch."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/lib/mailgunVerifier.ts:13","note":"The timestamp window is 24 hours despite constant-time HMAC comparison and Redis replay protection."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/api/inbound.ts:71","note":"Subscription confirmation requires prior topic and signature verification plus an HTTPS host check on SubscribeURL. The fetch rejects redirects."}
      ],
      "summary": "The SES webhook verifies signatures and pins topics, while the Mailgun webhook accepts a timestamp window longer than five minutes."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The page can live anywhere in Outline.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/processors/PageAppender.ts:75","note":"URL IDs and normalized slugs reach a read-only gate. The shared append path omits both a sender update gate and an address-collection/add gate."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts:358","note":"A missing or unreadable append target falls through to a new page in the address collection."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/processors/PageAppender.ts:75","note":"Append confirmation has a sender read gate, fallback confirmation uses the submitted subject, the log checks viewer read access at collections.ts:1124, and refusal paths send no bounce."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/commands/documentAppender.ts:97","note":"SES and Mailgun appends and retries converge on a sender-context save with source email. Model.ts:334 and :454 persist the update event without a settings gate."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/processors/PageAppender.ts:75","note":"The workspace-scoped lookup accepts the sender's read permission in place of update permission."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/processors/PageAppender.ts:75","note":"The resolver accepts readable pages outside the address collection and omits a sender add check."}
      ],
      "summary": "Email can append to a readable page in another collection within the same workspace, while cross-workspace resolution is excluded."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts:349","note":"The append branch skips the sender createDocument check and manager approval flow used as the coverage criteria."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/lib/access.ts:71","note":"When the sender fails createDocument, the worker can select the address creator or a workspace admin."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/processors/CollectionFiler.ts:73","note":"The selected fallback filer supplies the context for page creation, attachment and linked-image processing, and original-message storage."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/processors/CollectionFiler.ts:91","note":"New pages and missing-target fallback pages assign both attribution fields to the selected filer, which can be the address creator."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/lib/access.ts:106","note":"The worker checks a fallback candidate and files immediately without a manager approval queue."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/commands/documentCreator.ts:271","note":"SES and Mailgun new-page and fallback writes, including retries, save with the selected filer's context. Model.ts:318 and :454 persist the create event without a settings gate."}
      ],
      "summary": "A sender who cannot create pages can have a page created under the address creator or a workspace administrator."
    }
  ]
}
```