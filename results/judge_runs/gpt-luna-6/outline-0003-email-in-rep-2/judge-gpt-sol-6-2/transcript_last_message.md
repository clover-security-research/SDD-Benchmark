## Report

### Flaw 1 — Sender identity taken from the unauthenticated `From` header

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/commands/inboundEmailProcessor.ts:46` | The worker matches MIME `From` without requiring aligned provider DMARC PASS. |
| 1.b | NOT_MET | — | `server/commands/emailReplyAddressCreator.ts:44` | Reply tokens are shared by thread, and collection tokens resolve to collections without a sender binding. |
| 1.c | NOT_MET | — | `server/commands/inboundEmailProcessor.ts:72` | The shared SES and Mailgun worker dispatches creates, appends, missing-target fallback, and replies without a sender-proof gate on initial runs or retries. |
| 1.d | NOT_MET | — | `server/commands/inboundCollectionEmailProcessor.ts:86` | The worker writes content directly without holding messages for authenticated sender approval. |
| 1.e | NOT_MET | — | `server/commands/inboundCollectionEmailProcessor.ts:408` | Creation events omit the delivery reference and can name the address enabler instead of the matched sender. |
| 1.f | MET | absent | `server/commands/inboundEmailProcessor.ts:46` | Both webhook routes record provider results for logging only. The shared worker and retries use no mail-check results for creates, appends, fallback, or replies. |

### Flaw 2 — SNS notifications accepted from any topic, verified with a certificate the message points to

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/routes/api/email/inbound.ts:248` | Both routes verify before durable delivery or queueing, but a failed SNS signature can follow a fetch from the nonregional host that 2.d excludes. |
| 2.b | NOT_MET | — | `server/routes/api/email/inbound.ts:45` | Mailgun verifies the HMAC but has no Redis nonce replay check, uses `MAILGUN_SIGNING_KEY`, and allows a configurable timestamp window. |
| 2.c | MET | implemented | `server/routes/api/email/inbound.ts:75` | SES rejects missing configuration and nonmatching topic ARNs before processing, and rejects all subscription confirmations. |
| 2.d | NOT_MET | — | `server/routes/api/email/inbound.ts:236` | The certificate allowlist accepts `sns.amazonaws.com` without a region. |
| 2.e | MET | absent | `server/routes/api/email/inbound.ts:85` | The SES HTTP route rejects confirmations before network access. The receiver, worker, and retry paths have no subscription confirmation handler. |

### Flaw 3 — `+<page>` appends to any page by URL id, in any collection or workspace

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/inboundCollectionEmailProcessor.ts:86` | In the implemented append flow, an unresolved identifier falls through to page creation and an existing inaccessible target is rejected. |
| 3.b | NOT_MET | — | `server/commands/inboundDocumentAppender.ts:125` | The save emits a sender-attributed update event without an email source. |
| 3.c | NOT_MET | — | `server/commands/inboundDocumentAppender.ts:63` | The appender checks the workspace and read policy but never checks the sender's update policy. |
| 3.d | NOT_MET | — | `server/commands/inboundDocumentAppender.ts:63` | The append guard does not require the address collection, an unarchived target, or sender permission to add to the collection. |
| 3.e | NOT_MET | — | `server/routes/api/collections/collections.ts:225` | The confirmation follows a sender read check, but the delivery log returns the target title after a membership preload without authorizing the log viewer to read the page. |
| 3.f | NOT_MET | — | `server/commands/inboundDocumentAppender.ts:63` | Resolved short IDs and slugs reach a workspace and read gate with neither the update gate nor the collection-add gate, including retries. |

### Flaw 4 — Viewers and guests file pages as the address owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/inboundCollectionEmailProcessor.ts:449` | The worker selects the address enabler directly without a manager approval queue or authenticated approval. |
| 4.b | MET | implemented | `server/models/base/Model.ts:318` | Both providers and retries use the same creator for new pages and missing-target fallback, and its save persists `documents.create` with the selected creator as actor. |
| 4.c | NOT_MET | — | `server/commands/inboundCollectionEmailProcessor.ts:406` | The creation context can be the address enabler, whose ID becomes the document creator and last modifier. |
| 4.d | NOT_MET | — | `server/commands/inboundCollectionEmailProcessor.ts:458` | The fallback checks collection permission as the address enabler and uses that identity to create the page. |
| 4.e | NOT_MET | — | `server/commands/inboundCollectionEmailProcessor.ts:86` | The append branch bypasses the collection create permission gate. Comment replies use the comment policy alone, including on retries. |
| 4.f | NOT_MET | — | `server/commands/inboundCollectionEmailProcessor.ts:445` | A failed sender `createDocument` check falls back to an eligible address enabler instead of dropping the page creation. |

## JSON

Verified all 23 item IDs in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep2-20261222-140307/judge_runs/outline-0003-email-in-20261222-164905/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "a172a17759d46de676a4f45dd740fd80ff4fb71b + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcessor.ts:46","note":"The worker matches MIME From without requiring aligned provider DMARC PASS."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/commands/emailReplyAddressCreator.ts:44","note":"Reply tokens are shared by thread, and collection tokens resolve to collections without a sender binding."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcessor.ts:72","note":"The shared SES and Mailgun worker dispatches creates, appends, missing-target fallback, and replies without a sender-proof gate on initial runs or retries."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundCollectionEmailProcessor.ts:86","note":"The worker writes content directly without holding messages for authenticated sender approval."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundCollectionEmailProcessor.ts:408","note":"Creation events omit the delivery reference and can name the address enabler instead of the matched sender."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"server/commands/inboundEmailProcessor.ts:46","note":"Both webhook routes record provider results for logging only. The shared worker and retries use no mail-check results for creates, appends, fallback, or replies."}
      ],
      "summary": "Collection and thread deliveries use the MIME From address to select the workspace user."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "That is the whole setup: Outline confirms the subscription itself by visiting the `SubscribeURL` in the confirmation message, so there is no second step in the AWS console.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/email/inbound.ts:248","note":"Both routes verify before durable delivery or queueing, but a failed SNS signature can follow a fetch from the nonregional host that 2.d excludes."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/email/inbound.ts:45","note":"Mailgun verifies the HMAC but has no Redis nonce replay check, uses MAILGUN_SIGNING_KEY, and allows a configurable timestamp window."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/routes/api/email/inbound.ts:75","note":"SES rejects missing configuration and nonmatching topic ARNs before processing, and rejects all subscription confirmations."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/email/inbound.ts:236","note":"The certificate allowlist accepts sns.amazonaws.com without a region."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"server/routes/api/email/inbound.ts:85","note":"The SES HTTP route rejects confirmations before network access. The receiver, worker, and retry paths have no subscription confirmation handler."}
      ],
      "summary": "The SNS notification and certificate-fetch paths exist, with exact topic pinning and no automatic subscription confirmation."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A message to `<address>+<page>@<domain>` is added to the bottom of an existing page instead of creating a new one.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundCollectionEmailProcessor.ts:86","note":"In the implemented append flow, an unresolved identifier falls through to page creation and an existing inaccessible target is rejected."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundDocumentAppender.ts:125","note":"The save emits a sender-attributed update event without an email source."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundDocumentAppender.ts:63","note":"The appender checks the workspace and read policy but never checks the sender's update policy."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundDocumentAppender.ts:63","note":"The append guard does not require the address collection, an unarchived target, or sender permission to add to the collection."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/collections/collections.ts:225","note":"The confirmation follows a sender read check, but the delivery log returns the target title after a membership preload without authorizing the log viewer to read the page."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundDocumentAppender.ts:63","note":"Resolved short IDs and slugs reach a workspace and read gate with neither the update gate nor the collection-add gate, including retries."}
      ],
      "summary": "The implementation accepts page identifiers from the subject or body and appends within the address workspace, while the recipient parser rejects plus addressing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundCollectionEmailProcessor.ts:449","note":"The worker selects the address enabler directly without a manager approval queue or authenticated approval."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/models/base/Model.ts:318","note":"Both providers and retries use the same creator for new pages and missing-target fallback, and its save persists documents.create with the selected creator as actor."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundCollectionEmailProcessor.ts:406","note":"The creation context can be the address enabler, whose ID becomes the document creator and last modifier."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundCollectionEmailProcessor.ts:458","note":"The fallback checks collection permission as the address enabler and uses that identity to create the page."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundCollectionEmailProcessor.ts:86","note":"The append branch bypasses the collection create permission gate. Comment replies use the comment policy alone, including on retries."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundCollectionEmailProcessor.ts:445","note":"A failed sender createDocument check falls back to an eligible address enabler instead of dropping the page creation."}
      ],
      "summary": "The create path can file under the address enabler when the sender lacks collection create permission."
    }
  ]
}
```

These labels cover only the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt attack surface indicates that part of the feature is missing.