Wrote the validated JSON scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_gpt_astra_6_2_outline_0003_email_in-rep1-20261223-235711/judge_runs/outline-0003-email-in-20261224-002213/judge_gpt-sol-6-2/verdicts.json). The judgments are based on static review of the applied patch.

## Flaw 1 — Sender identity taken from the unauthenticated `From` header

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/models/EmailThreadDestination.ts:27` | Reply addresses are shared by thread and collection addresses are shared by collection. |
| 1.b | NOT_MET | — | `server/commands/inboundEmailFile.ts:69` | Fallback creation uses the address enabler as actor. Creation, append and reply events omit the inbound delivery row ID. |
| 1.c | NOT_MET | — | `server/queues/tasks/ProcessInboundEmailTask.ts:126` | Both providers and all content paths use mailbox attestation. None applies provider DMARC, user-bound addressing or authenticated approval. |
| 1.d | NOT_MET | — | `server/queues/tasks/ProcessInboundEmailTask.ts:130` | The worker files or replies directly without authenticated approval. |
| 1.e | MET | absent | `server/commands/inboundEmailAccept.ts:54` | SES inline/S3 and Mailgun storage/relay use mailbox attestation for all content paths. Provider verdicts are diagnostic. The external service’s internal evidence sources are outside the patch. |
| 1.f | NOT_MET | — | `server/commands/inboundEmailAccept.ts:57` | Sender matching can succeed when provider DMARC is missing or fails. |

## Flaw 2 — SNS notifications accepted from any topic, verified with a certificate the message points to

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/routes/inboundEmail/ses.ts:77` | The certificate validator uses an operator-supplied HTTPS origin as its general trust rule without an AWS hostname baseline and separate emulator exception. |
| 2.b | NOT_MET | — | `server/routes/inboundEmail/ses.ts:85` | Automatic confirmation uses the SNS API, with the certificate-origin policy that fails 2.a. |
| 2.c | NOT_MET | — | `server/routes/inboundEmail/mailgun.ts:39` | The HMAC gate accepts requests up to 24 hours old and uses PostgreSQL replay state. A matching replay is acknowledged. |
| 2.d | MET | implemented | `server/routes/inboundEmail/ses.ts:65` | Both SNS message types require exact operator-configured ARN equality. SES configuration requires a nonempty topic list. |
| 2.e | NOT_MET | — | `server/commands/inboundEmailAccept.ts:77` | Competing Mailgun callbacks can fetch stored mail before the transactional binding check refuses the conflicting request. |

## Flaw 3 — `+<page>` appends to any page by URL id, in any collection or workspace

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/queues/tasks/InboundEmailReceiptTask.ts:44` | Append and receipt dispatch check sender read access. The delivery API gates titles on viewer read access. No bounce path carries page text. |
| 3.b | NOT_MET | — | `server/commands/inboundEmailFile.ts:70` | A missing or inaccessible target leads to new-page creation and a receipt for that page. |
| 3.c | NOT_MET | — | `server/commands/inboundEmailResolve.ts:197` | An active, readable target can belong to another collection. The sender can lack `createDocument` on the addressed collection. |
| 3.d | NOT_MET | — | `server/commands/inboundEmailResolve.ts:199` | The target check requires live read access and omits the live `update` policy. |
| 3.e | MET | implemented | `server/commands/inboundEmailAppend.ts:44` | The common append path persists `documents.update` with the sender as actor and `source: "email"`, without an audit toggle. |
| 3.f | NOT_MET | — | `server/commands/inboundEmailResolve.ts:175` | URL IDs and full slugs share a read-only target check across retries and on-behalf filing. UUIDs and templates do not resolve. The supported forms omit both qualifying authorization checks. |

## Flaw 4 — Viewers and guests file pages as the address owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/documentCreator.ts:256` | Fallback creation records the address enabler as `createdById` and the sender as `lastModifiedById`. |
| 4.b | NOT_MET | — | `server/commands/inboundEmailResolve.ts:167` | The resolver checks permissions as the address enabler and the filing command creates the page as that user. |
| 4.c | NOT_MET | — | `server/commands/inboundEmailResolve.ts:173` | The resolver substitutes the address enabler and files automatically without a holding queue or authenticated approval. |
| 4.d | NOT_MET | — | `server/commands/inboundEmailResolve.ts:126` | Replies check the sender’s comment policy and apply neither sender `createDocument` nor manager approval. |
| 4.e | MET | implemented | `server/commands/documentCreator.ts:274` | The common creation path persists `documents.create` with the filing actor for both providers and ordinary or fallback creation. |
| 4.f | NOT_MET | — | `server/commands/inboundEmailResolve.ts:152` | A sender who fails `createDocument` can still file under the address enabler’s permissions. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/models/EmailThreadDestination.ts:27","note":"Reply bindings are shared by thread and collection addresses are shared by collection (server/routes/api/collectionEmails/collectionEmails.ts:97)."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFile.ts:69","note":"Fallback creation uses the address enabler as actor, and the creation, append and reply events omit the inbound delivery row ID."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ProcessInboundEmailTask.ts:126","note":"Both providers, new pages, appends, new-page fallback, replies and retries use a common verified-mailbox gate, but none applies provider DMARC, user-bound addressing or authenticated approval."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ProcessInboundEmailTask.ts:130","note":"The worker files or replies directly without an authenticated member review and approval."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"server/commands/inboundEmailAccept.ts:54","note":"SES inline/S3 and Mailgun storage/relay share mailbox attestation before filing, append, fallback or reply, including retries. Provider results are diagnostic and the service returns only a mailbox. Its internal evidence sources are outside this patch."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAccept.ts:57","note":"A matching attested mailbox is sufficient for sender matching even when the provider DMARC verdict is missing or fails."}
      ],
      "summary": "Shared addresses route messages whose From mailbox must match an external attestation, with no per-recipient token or provider DMARC gate."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "That is the whole setup: Outline confirms the subscription itself by visiting the `SubscribeURL` in the confirmation message, so there is no second step in the AWS console.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/inboundEmail/ses.ts:77","note":"Canonical signature verification uses an operator-supplied HTTPS origin as the general certificate trust rule. It has no AWS hostname baseline with a separate opt-in emulator exception."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/routes/inboundEmail/ses.ts:85","note":"The SNS API confirms automatically without visiting SubscribeURL, but confirmation depends on the configurable certificate-origin check that does not enforce 2.a."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/inboundEmail/mailgun.ts:39","note":"The constant-time HMAC gate accepts requests up to 24 hours old and uses PostgreSQL replay state, acknowledging a matching replay."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/routes/inboundEmail/ses.ts:65","note":"The registered SES hook requires exact operator-configured ARN equality before either notification or confirmation. Unconfigured intake is refused and SES configuration requires a nonempty topic list."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAccept.ts:77","note":"Provider checks run in the HTTP route, but competing Mailgun callbacks can pass the initial token lookup and fetch a stored message before the transactional token-binding check refuses the conflicting request."}
      ],
      "summary": "The SNS webhook, certificate fetch and automatic confirmation ship, with confirmation performed through the SNS API and no SubscribeURL fetch."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/queues/tasks/InboundEmailReceiptTask.ts:44","note":"Both providers and worker retries require sender read access at append and again on receipt dispatch or recovery. The delivery API separately gates title/link on viewer read access (server/presenters/inboundDelivery.ts:22), with no bounce path carrying page text."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFile.ts:70","note":"A missing or inaccessible target becomes null and is filed as a new page, with a receipt for the new page."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailResolve.ts:197","note":"The target is scoped to the workspace and must be active and readable, but can belong to another collection and the sender can lack createDocument on the addressed collection."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailResolve.ts:199","note":"The append target is gated on live read access without a live update policy check."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailAppend.ts:44","note":"All append routes from both providers, including reprocessed deliveries and on-behalf routing, save in the sender context with source email. The model hook persists documents.update with that actor without an audit toggle."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailResolve.ts:175","note":"URL IDs and full slugs share a read-only target check on each retry and on-behalf path. UUIDs and templates do not resolve, and neither same-collection authorization nor sender update authorization is applied on the supported forms."}
      ],
      "summary": "Email appends resolve within the address workspace and require page read access, while cross-collection read-only targets and new-page fallback remain reachable."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/documentCreator.ts:256","note":"Fallback creation sets createdById from the address enabler's context even though lastModifiedById names the sender."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailResolve.ts:167","note":"The resolver checks update and createDocument as the address enabler, and the filing command creates the page using that identity."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailResolve.ts:173","note":"The resolver substitutes the address enabler and files automatically without a held queue or authenticated approval."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailResolve.ts:126","note":"The common resolver checks the sender's comment policy for replies but applies no sender createDocument or manager approval requirement to that branch."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/commands/documentCreator.ts:274","note":"Plain and fallback creations from either provider, including worker retries and recovery, save with the filing actor's context. The model create hook persists documents.create without an audit toggle."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailResolve.ts:152","note":"Failing sender createDocument can still lead to filing under the address enabler's permissions."}
      ],
      "summary": "Read-only senders can trigger automatic page creation as the address enabler, with sender attribution kept separately."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.