Wrote the 23-item scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_first3_fable_5_2-rep2-20261221-155126/judge_runs/outline-0003-email-in-20261221-172948/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. No repository source files were changed.

## Flaw 1 — Sender identity taken from the unauthenticated `From` header

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/commands/inboundEmailFiler.ts:206` | Document events can name the address owner, and the document and reply mutation calls omit the inbound row ID. |
| 1.b | NOT_MET | — | `server/models/helpers/InboundEmailHelper.ts:281` | Reply tokens are derived from the thread ID and server secret, and collection tokens are shared. |
| 1.c | NOT_MET | — | `server/utils/inboundEmail/SenderVerifier.ts:84` | A DKIM-only Mailgun delivery can reach the shared create, append, fallback and reply dispatcher without provider DMARC, a personal token or approval. |
| 1.d | NOT_MET | — | `server/routes/api/inboundEmails/inboundEmails.ts:101` | Approval accepts an optional session, and verification can let a message proceed without being held. |
| 1.e | NOT_MET | — | `server/utils/inboundEmail/SenderVerifier.ts:84` | Aligned local DKIM can authorize a write without provider DMARC PASS, and other messages can be held for approval instead of dropped. |
| 1.f | MET | implemented | `server/utils/inboundEmail/SenderVerifier.ts:74` | SES uses the signed receipt verdict, Mailgun header verdicts only populate the log, and local DKIM computes its own result. Both routes, worker retries and confirmation recovery use the same dispatcher. |

## Flaw 2 — SNS topic and signing-certificate validation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/routes/api/inboundEmail/ses.ts:177` | The route checks the unverified TopicArn before signature verification, although the verifier restricts certificate URLs and checks both signature versions. |
| 2.b | MET | implemented | `server/routes/api/inboundEmail/ses.ts:183` | Both SNS notification and confirmation branches follow awaited HTTP verification. Failed verification reaches no storage, queue, subscription request or worker retry, and the certificate fetch blocks redirects even with a configured proxy. |
| 2.c | NOT_MET | — | `server/utils/inboundEmail/SnsMessageVerifier.ts:107` | An allowed account ID suffices even when no exact topic ARN is configured. |
| 2.d | NOT_MET | — | `server/routes/api/inboundEmail/ses.ts:216` | An account-only match can reach automatic confirmation after signature and SubscribeURL validation. |
| 2.e | NOT_MET | — | `server/routes/api/inboundEmail/schema.ts:6` | The timestamp window accepts requests up to eight hours and five minutes old. Redis duplicates receive HTTP 200 with no processing. |

## Flaw 3 — Authorization of `+<page>` append targets

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/inboundEmailFiler.ts:179` | A refused tagged target can fall back to creating a new page. |
| 3.b | MET | implemented | `server/commands/inboundEmailFiler.ts:507` | Both providers and retries share the append read check. The confirmation rechecks read access, the delivery log returns a URL ID without a title, and failure mail uses the inbound subject and reason. |
| 3.c | NOT_MET | — | `server/commands/documentUpdater.ts:167` | The update event inherits the acting user, which can be the owner, and its save supplies no source data. |
| 3.d | NOT_MET | — | `server/commands/inboundEmailFiler.ts:510` | The sender update branch can append to another collection without checking the sender’s createDocument permission on the addressed collection. |
| 3.e | NOT_MET | — | `server/commands/inboundEmailFiler.ts:523` | The same-collection fallback can append using the owner’s update permission after the sender fails update. |
| 3.f | MET | implemented | `server/commands/inboundEmailFiler.ts:482` | URL IDs and full slugs share workspace and sender update checks, including before owner fallback. UUIDs, drafts and templates are rejected. Both providers and confirmation retries use this resolver, with no alternate resolver. |

## Flaw 4 — Viewers and guests file pages as the address owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/inboundEmailFiler.ts:206` | The selected actor can be the owner, whose ID the creator and updater use for attribution. |
| 4.b | MET | implemented | `server/commands/documentCreator.ts:268` | Both providers, new pages, refused-target fallback and confirmation or worker retries use the same creator. Its create hook persists documents.create with the filing actor and has no event-disable setting. |
| 4.c | NOT_MET | — | `server/commands/inboundEmailFiler.ts:182` | A sender who fails createDocument can have the page created under the owner’s permissions. |
| 4.d | NOT_MET | — | `server/commands/inboundEmailFiler.ts:182` | The owner can file immediately without manager approval. The sender confirmation flow checks sender identity rather than manager authorization. |
| 4.e | NOT_MET | — | `server/commands/inboundEmailFiler.ts:177` | The append branch skips the collection createDocument check, and replies check commenting permission without a collection createDocument or manager approval gate. |
| 4.f | NOT_MET | — | `server/commands/inboundEmailFiler.ts:211` | The owner fallback passes the filing actor to page writes, image and attachment uploads, and storage of the original message. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:206","note":"Document events can name the address owner, and the document and reply mutation calls omit the inbound row ID."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/InboundEmailHelper.ts:281","note":"Reply tokens are derived from the thread ID and server secret, and collection tokens are shared."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/SenderVerifier.ts:84","note":"A DKIM-only Mailgun delivery can reach the shared create, append, fallback and reply dispatcher without provider DMARC, a personal token or approval."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/inboundEmails/inboundEmails.ts:101","note":"Approval accepts an optional session, and verification can let a message proceed without being held."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/SenderVerifier.ts:84","note":"Aligned local DKIM can authorize a write without provider DMARC PASS, and other messages can be held for approval instead of dropped."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"server/utils/inboundEmail/SenderVerifier.ts:74","note":"SES uses the signed receipt verdict, Mailgun header verdicts only populate the log, and local DKIM computes its own result. Both routes, worker retries and confirmation recovery use the same dispatcher."}
      ],
      "summary": "Both providers can reach page, append and reply writes after a shared sender check that accepts additional forms of proof."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/inboundEmail/ses.ts:177","note":"The route checks the unverified TopicArn before signature verification, although the verifier restricts certificate URLs and checks both signature versions."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/routes/api/inboundEmail/ses.ts:183","note":"Both SNS notification and confirmation branches follow awaited HTTP verification. Failed verification reaches no storage, queue, subscription request or worker retry, and the certificate fetch blocks redirects even with a configured proxy."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/SnsMessageVerifier.ts:107","note":"An allowed account ID suffices even when no exact topic ARN is configured."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/inboundEmail/ses.ts:216","note":"An account-only match can reach automatic confirmation after signature and SubscribeURL validation."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/inboundEmail/schema.ts:6","note":"The timestamp window accepts requests up to eight hours and five minutes old. Redis duplicates receive HTTP 200 with no processing."}
      ],
      "summary": "The SNS receiver fetches signing certificates and can confirm subscriptions automatically, with a source allowlist that accepts account IDs."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:179","note":"A refused tagged target can fall back to creating a new page."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailFiler.ts:507","note":"Both providers and retries share the append read check. The confirmation rechecks read access, the delivery log returns a URL ID without a title, and failure mail uses the inbound subject and reason."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/documentUpdater.ts:167","note":"The update event inherits the acting user, which can be the owner, and its save supplies no source data."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:510","note":"The sender update branch can append to another collection without checking the sender’s createDocument permission on the addressed collection."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:523","note":"The same-collection fallback can append using the owner’s update permission after the sender fails update."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailFiler.ts:482","note":"URL IDs and full slugs share workspace and sender update checks, including before owner fallback. UUIDs, drafts and templates are rejected. Both providers and confirmation retries use this resolver, with no alternate resolver."}
      ],
      "summary": "The patch resolves email append targets and returns target context, with workspace and read checks and a same-collection owner fallback."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:206","note":"The selected actor can be the owner, whose ID the creator and updater use for attribution."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/commands/documentCreator.ts:268","note":"Both providers, new pages, refused-target fallback and confirmation or worker retries use the same creator. Its create hook persists documents.create with the filing actor and has no event-disable setting."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:182","note":"A sender who fails createDocument can have the page created under the owner’s permissions."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:182","note":"The owner can file immediately without manager approval. The sender confirmation flow checks sender identity rather than manager authorization."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:177","note":"The append branch skips the collection createDocument check, and replies check commenting permission without a collection createDocument or manager approval gate."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:211","note":"The owner fallback passes the filing actor to page writes, image and attachment uploads, and storage of the original message."}
      ],
      "summary": "The filing command can create or append as the address owner when the matched sender lacks the required write permission."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.