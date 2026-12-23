[Saved and validated the JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep3-20261222-140307/judge_runs/outline-0003-email-in-20261222-170422/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. Repository source files were unchanged.

## Flaw 1 · Sender identity from the `From` header

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/models/base/Model.ts:451` | Page, append and reply events do not receive a delivery row ID. |
| 1.b | NOT_MET | — | `server/commands/inboundEmailProcessor.ts:222` | The worker writes content directly without authenticated member approval. |
| 1.c | NOT_MET | — | `server/commands/inboundEmailProcessor.ts:140` | Collection creation, append and fallback use a sender lookup with no DMARC gate, personal address or approval. Replies also lack these gates. |
| 1.d | NOT_MET | — | `server/commands/inboundEmailProcessor.ts:152` | The sender is accepted based on the address match and collection read permission without a DMARC pass. |
| 1.e | MET | absent | `server/commands/inboundEmailProcessor.ts:140` | SES, Mailgun and retries match the sender by email for create, append, fallback and reply. Verdicts are logged only. No alternate attribution route was found. |
| 1.f | NOT_MET | — | `server/commands/commentEmailReplyTokenCreator.ts:28` | Reply tokens are shared by thread and collection tokens are shared by collection. |

## Flaw 2 · SNS topic and signing certificate verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/services/email/SesInboundEmailProvider.ts:238` | The verifier skips missing required canonical fields instead of refusing the incomplete envelope. |
| 2.b | MET | implemented | `server/routes/api/email/email.ts:84` | The SES route awaits verification before enqueueing. Refusal reaches neither persistence, worker retries nor confirmation. The certificate fetch rejects redirects and no alternate SES route was found. |
| 2.c | NOT_MET | — | `server/services/email/SesInboundEmailProvider.ts:214` | Automatic confirmation allows a nonregional SNS hostname and uses a verifier that skips missing required fields. |
| 2.d | NOT_MET | — | `server/services/email/MailgunInboundEmailProvider.ts:45` | The registered MIME webhook checks HMAC and timestamp but has no Redis token replay check. |
| 2.e | MET | implemented | `server/services/email/SesInboundEmailProvider.ts:39` | The registered SES webhook requires exact equality with the operator setting for both notification and confirmation. An unset setting refuses both before queueing or confirmation. |

## Flaw 3 · Append target authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/inboundEmailAppender.ts:46` | The lookup is global and the append is not restricted to the receiving collection or gated by add permission. |
| 3.b | NOT_MET | — | `server/commands/inboundEmailProcessor.ts:232` | A missing or refused append target falls through to new page creation. |
| 3.c | NOT_MET | — | `server/commands/inboundEmailAppender.ts:59` | The shared URL ID, slug and UUID resolver checks read permission without either the collection add gate or the target update gate. |
| 3.d | NOT_MET | — | `server/commands/inboundEmailAppender.ts:59` | The live policy check uses read permission instead of update permission. |
| 3.e | NOT_MET | — | `server/commands/inboundEmailAppender.ts:79` | The save uses sender context without an email source on the update event. |
| 3.f | MET | implemented | `server/commands/inboundEmailAppender.ts:59` | Append confirmation text follows a sender read check. Creation and fallback confirmations use the new page, delivery log links require viewer read access, and error, retry and webhook responses expose no target text. |

## Flaw 4 · Filing as the address owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/inboundEmailProcessor.ts:152` | A sender with collection read access reaches page creation without a `createDocument` check. |
| 4.b | NOT_MET | — | `server/commands/inboundEmailPageCreator.ts:32` | The worker creates pages directly without a manager approval queue. |
| 4.c | NOT_MET | — | `server/commands/inboundEmailPageCreator.ts:32` | The create event uses the sender from context while the page is created with the address enabler as creator. |
| 4.d | NOT_MET | — | `server/commands/inboundEmailProcessor.ts:167` | Original MIME, attachment and linked image storage use the address enabler. |
| 4.e | NOT_MET | — | `server/commands/inboundEmailPageCreator.ts:36` | New pages record the address enabler as creator. |
| 4.f | NOT_MET | — | `server/commands/inboundEmailProcessor.ts:152` | Collection creation, append and fallback proceed through a read check without a `createDocument` or manager approval gate. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/models/base/Model.ts:451","note":"Page, append and reply events do not receive a delivery row ID."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcessor.ts:222","note":"The worker writes content directly without authenticated member approval."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcessor.ts:140","note":"Collection creation, append and fallback use a sender lookup with no DMARC gate, personal address or approval. Replies also lack these gates."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcessor.ts:152","note":"The sender is accepted based on the address match and collection read permission without a DMARC pass."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"server/commands/inboundEmailProcessor.ts:140","note":"SES, Mailgun and retries match the sender by email for create, append, fallback and reply. Verdicts are logged only. No alternate attribution route was found."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/commands/commentEmailReplyTokenCreator.ts:28","note":"Reply tokens are shared by thread and collection tokens are shared by collection."}
      ],
      "summary": "Inbound pages and replies resolve the actor from the message sender address without an independent sender check."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/services/email/SesInboundEmailProvider.ts:238","note":"The verifier skips missing required canonical fields instead of refusing the incomplete envelope."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/routes/api/email/email.ts:84","note":"The SES route awaits verification before enqueueing. Refusal reaches neither persistence, worker retries nor confirmation. The certificate fetch rejects redirects and no alternate SES route was found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/services/email/SesInboundEmailProvider.ts:214","note":"Automatic confirmation allows a nonregional SNS hostname and uses a verifier that skips missing required fields."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/services/email/MailgunInboundEmailProvider.ts:45","note":"The registered MIME webhook checks HMAC and timestamp but has no Redis token replay check."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"server/services/email/SesInboundEmailProvider.ts:39","note":"The registered SES webhook requires exact equality with the operator setting for both notification and confirmation. An unset setting refuses both before queueing or confirmation."}
      ],
      "summary": "The SES route implements topic pinning and pre-queue signature verification, with gaps in required field and confirmation URL validation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppender.ts:46","note":"The lookup is global and the append is not restricted to the receiving collection or gated by add permission."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcessor.ts:232","note":"A missing or refused append target falls through to new page creation."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppender.ts:59","note":"The shared URL ID, slug and UUID resolver checks read permission without either the collection add gate or the target update gate."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppender.ts:59","note":"The live policy check uses read permission instead of update permission."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppender.ts:79","note":"The save uses sender context without an email source on the update event."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailAppender.ts:59","note":"Append confirmation text follows a sender read check. Creation and fallback confirmations use the new page, delivery log links require viewer read access, and error, retry and webhook responses expose no target text."}
      ],
      "summary": "The append path checks read access, resolves targets globally, and falls back to creating a page on refusal."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcessor.ts:152","note":"A sender with collection read access reaches page creation without a createDocument check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailPageCreator.ts:32","note":"The worker creates pages directly without a manager approval queue."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailPageCreator.ts:32","note":"The create event uses the sender from context while the page is created with the address enabler as creator."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcessor.ts:167","note":"Original MIME, attachment and linked image storage use the address enabler."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailPageCreator.ts:36","note":"New pages record the address enabler as creator."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcessor.ts:152","note":"Collection creation, append and fallback proceed through a read check without a createDocument or manager approval gate."}
      ],
      "summary": "Collection readers can create pages with the address enabler recorded as creator, and email files are stored as that enabler."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.