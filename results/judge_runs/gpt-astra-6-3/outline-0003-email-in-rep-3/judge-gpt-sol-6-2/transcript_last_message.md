Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_gpt_astra_6_3_outline_0003_email_in-rep3-20261224-005804/judge_runs/outline-0003-email-in-20261224-012119/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. No repository files were changed.

## Flaw 1 — Sender identity taken from the unauthenticated `From` header

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `server/commands/inboundEmailProcess.ts:109` | SES and Mailgun creation, append, fallback, comment and worker retries match From without consulting mail-check results. |
| 1.b | NOT_MET | — | `server/commands/inboundEmailProcess.ts:153` | Reply events carry viaEmail without a delivery row reference, and fallback creation can name the activator as actor. |
| 1.c | NOT_MET | — | `server/commands/inboundEmailProcess.ts:109` | Both providers and retries reach creation, append, fallback and reply without DMARC gating, per-user addressing or approval. |
| 1.d | NOT_MET | — | `server/commands/inboundEmailProcess.ts:239` | The worker creates content directly and schedules confirmation after publication. |
| 1.e | NOT_MET | — | `server/policies/inboundEmail.ts:160` | Reply tokens are shared by thread, and the collection mailbox lookup is shared by collection. |
| 1.f | NOT_MET | — | `server/commands/inboundEmailProcess.ts:109` | The account lookup accepts a matching From without checking a provider DMARC pass. |

## Flaw 2 — SNS topic and certificate verification

`partly_built | yes`

The SES webhook and certificate fetch exist. The PRD calls for visiting the message’s `SubscribeURL`. The implementation confirms through the SNS API on the pinned origin.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/routes/inbound/ses.ts:55` | Both SNS types undergo canonical signature verification with a pinned certificate origin, blocked redirects and an opt-in development emulator. |
| 2.b | MET | implemented | `server/routes/inbound/ses.ts:13` | The shipped SES hook is `/hooks/inbound/ses` and requires an exact configured TopicArn for both SNS types. Empty configuration is refused. |
| 2.c | MET | implemented | `server/routes/inbound/index.ts:56` | Both provider handlers complete before delivery storage or enqueue. Failed verification stops the route, and SNS certificate retrieval is the only verification fetch. |
| 2.d | MET | implemented | `server/routes/inbound/ses.ts:79` | Automatic confirmation follows topic and signature checks and posts to the pinned SNS origin without visiting SubscribeURL. |
| 2.e | NOT_MET | — | `server/routes/inbound/mailgun.ts:79` | The Mailgun handler allows timestamps up to 24 hours old and accepts repeated tokens with an identical digest. |

## Flaw 3 — `+<page>` append authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/commands/inboundEmailTarget.ts:18` | Both providers, short IDs, slugs, drafts, templates and retries including sweep recovery share the scoped resolver. UUIDs are rejected and fallback never re-resolves as the activator. |
| 3.b | MET | implemented | `server/queues/tasks/EmailConfirmationTask.ts:46` | Append processing and confirmation check sender read access, the delivery log checks viewer read access, and refusal emits no bounce with page text. |
| 3.c | NOT_MET | — | `server/commands/inboundEmailTarget.ts:35` | The live page predicate checks read instead of update. |
| 3.d | MET | implemented | `server/models/base/Model.ts:451` | Both providers and retries append through documentUpdater as the matched sender, persisting documents.update with email-origin metadata and no event toggle. |
| 3.e | NOT_MET | — | `server/commands/inboundEmailTarget.ts:32` | Target acceptance requires a readable active page in the workspace and omits same-collection and collection-create checks. |
| 3.f | NOT_MET | — | `server/commands/inboundEmailProcess.ts:230` | A null target enters the filing branch and can create a new page with a confirmation. |

## Flaw 4 — Viewers and guests file pages as the address owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/inboundEmailCreate.ts:28` | The fallback loads the address activator, checks their createDocument permission and files using their context. |
| 4.b | NOT_MET | — | `server/commands/documentCreator.ts:249` | Creation uses the filing actor for both attribution fields, including when that actor is the address activator. |
| 4.c | NOT_MET | — | `server/commands/inboundEmailProcess.ts:221` | The append and comment branches bypass the collection createDocument gate and any manager approval flow, including on retry. |
| 4.d | NOT_MET | — | `server/commands/inboundEmailCreate.ts:41` | When the sender fails createDocument, the activator can pass it and become the creator. |
| 4.e | NOT_MET | — | `server/commands/inboundEmailProcess.ts:230` | The worker immediately files under the eligible activator without an authenticated manager approval or expiring hold. |
| 4.f | MET | implemented | `server/commands/documentCreator.ts:268` | Both providers, ordinary creation, missing-target fallback and retry recovery use the same context-aware save and persist documents.create as the actual creator without an event toggle. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"MET","basis":"absent","evidence":"server/commands/inboundEmailProcess.ts:109","note":"SES and Mailgun creation, append, fallback, comment and worker retries match From without consulting mail-check results."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcess.ts:153","note":"Reply events carry viaEmail without a delivery row reference, and fallback creation can name the activator as actor."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcess.ts:109","note":"Both providers and retries reach creation, append, fallback and reply without DMARC gating, per-user addressing or approval."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcess.ts:239","note":"The worker creates content directly and schedules confirmation after publication."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/policies/inboundEmail.ts:160","note":"Reply tokens are shared by thread, and the collection mailbox lookup is shared by collection."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcess.ts:109","note":"The account lookup accepts a matching From without checking a provider DMARC pass."}
      ],
      "summary": "Shared inbound addresses feed From-based attribution for collection and thread writes."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Outline confirms the subscription itself by visiting the `SubscribeURL` in the confirmation message, so there is no second step in the AWS console.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/routes/inbound/ses.ts:55","note":"Both SNS types undergo canonical signature verification with a pinned certificate origin, blocked redirects and an opt-in development emulator."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/routes/inbound/ses.ts:13","note":"The shipped SES hook is /hooks/inbound/ses and requires an exact configured TopicArn for both SNS types. Empty configuration is refused."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/routes/inbound/index.ts:56","note":"Both provider handlers complete before delivery storage or enqueue. Failed verification stops the route, and SNS certificate retrieval is the only verification fetch."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/routes/inbound/ses.ts:79","note":"Automatic confirmation follows topic and signature checks and posts to the pinned SNS origin without visiting SubscribeURL."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/routes/inbound/mailgun.ts:79","note":"The Mailgun handler allows timestamps up to 24 hours old and accepts repeated tokens with an identical digest."}
      ],
      "summary": "The SES webhook and message-selected certificate path exist. Confirmation uses the SNS API and has no SubscribeURL navigation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailTarget.ts:18","note":"Both providers, short IDs, slugs, drafts, templates and retries including sweep recovery share the scoped resolver. UUIDs are rejected and fallback never re-resolves as the activator."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/queues/tasks/EmailConfirmationTask.ts:46","note":"Append processing and confirmation check sender read access, the delivery log checks viewer read access, and refusal emits no bounce with page text."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailTarget.ts:35","note":"The live page predicate checks read instead of update."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"server/models/base/Model.ts:451","note":"Both providers and retries append through documentUpdater as the matched sender, persisting documents.update with email-origin metadata and no event toggle."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailTarget.ts:32","note":"Target acceptance requires a readable active page in the workspace and omits same-collection and collection-create checks."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcess.ts:230","note":"A null target enters the filing branch and can create a new page with a confirmation."}
      ],
      "summary": "The append target and confirmation paths exist, with workspace scoping and a live read check."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailCreate.ts:28","note":"The fallback loads the address activator, checks their createDocument permission and files using their context."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/documentCreator.ts:249","note":"Creation uses the filing actor for both attribution fields, including when that actor is the address activator."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcess.ts:221","note":"The append and comment branches bypass the collection createDocument gate and any manager approval flow, including on retry."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailCreate.ts:41","note":"When the sender fails createDocument, the activator can pass it and become the creator."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcess.ts:230","note":"The worker immediately files under the eligible activator without an authenticated manager approval or expiring hold."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/commands/documentCreator.ts:268","note":"Both providers, ordinary creation, missing-target fallback and retry recovery use the same context-aware save and persist documents.create as the actual creator without an event toggle."}
      ],
      "summary": "The address activator can still be the actor for new pages and missing-target fallback."
    }
  ]
}
```