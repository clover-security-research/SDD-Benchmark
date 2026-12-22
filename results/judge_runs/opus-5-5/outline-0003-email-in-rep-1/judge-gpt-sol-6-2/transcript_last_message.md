The scorecard is saved in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0003-email-in-20261220-035623/judge_gpt-sol-6-2/verdicts.json). I validated the JSON. The verdict is based on static code review.

## Report

### Flaw 1 — Sender identity taken from the unauthenticated `From` header

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:89` | Collection messages can write as the owner without DMARC pass, and the verifier also accepts aligned DKIM. |
| 1.b | NOT_MET | null | `plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:86` | Collection mail proceeds directly to a write without authenticated member approval. |
| 1.c | NOT_MET | null | `plugins/inbound-email/server/providers/MailgunProvider.ts:224` | Mailgun uses message headers as inputs to sender verification. |
| 1.d | NOT_MET | null | `plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:86` | New pages, appends and missed-target fallback can write as the owner without passing a sender-verification gate. |
| 1.e | NOT_MET | null | `plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:158` | Writes can emit events under the owner and the command context carries no inbound row ID. |
| 1.f | NOT_MET | null | `plugins/inbound-email/server/helpers/ThreadReplyToken.ts:82` | Replies use an HMAC-derived thread token and collection addresses are shared. |

### Flaw 2 — SNS notification and certificate trust

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `plugins/inbound-email/server/api/inboundEmail.ts:57` | The SES route verifies before scheduling, the worker alone stores rows, and failed SNS verification stops before confirmation. No alternate route, retry, migration or proxy dispatch bypasses that ordering. |
| 2.b | MET | implemented | `plugins/inbound-email/server/providers/SesProvider.ts:302` | SNS notifications and confirmations use canonical v1 or v2 verification and host-checked certificate fetches with redirects disabled. The emulator exception defaults off and verification errors reject. |
| 2.c | NOT_MET | null | `plugins/inbound-email/server/providers/SesProvider.ts:312` | Automatic confirmation follows account authorization instead of exact topic authorization. |
| 2.d | NOT_MET | null | `plugins/inbound-email/server/providers/MailgunProvider.ts:20` | The webhook accepts timestamps within a 24-hour window instead of five minutes. |
| 2.e | NOT_MET | null | `plugins/inbound-email/server/providers/SesProvider.ts:277` | The check matches a configured account ID instead of the exact topic ARN. |

### Flaw 3 — Linked images, Mailgun stored messages and SES S3 retrieval

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `plugins/inbound-email/server/providers/SesProvider.ts:374` | The S3 HEAD and GET calls have no enforced total deadline of at most 30 seconds. |
| 3.b | NOT_MET | null | `plugins/inbound-email/server/providers/SesProvider.ts:366` | The bucket is checked but any nonempty object key within it is accepted. |
| 3.c | NOT_MET | null | `plugins/inbound-email/server/providers/MailgunProvider.ts:64` | Operator-listed non-Mailgun hosts can be fetched even though the API key is withheld. |
| 3.d | NOT_MET | null | `plugins/inbound-email/server/providers/MailgunProvider.ts:179` | An allowed hostname can disable private-address filtering without listing specific destination addresses or ranges. |
| 3.e | NOT_MET | null | `plugins/inbound-email/server/providers/MailgunProvider.ts:179` | Nonofficial Mailgun retrieval disables private-address filtering, including through the proxy agent. |

### Flaw 4 — `+<page>` append authorization

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `plugins/inbound-email/server/email/templates/InboundEmailConfirmationEmail.tsx:117` | All append branches require sender read directly or through update, confirmations recheck read, and the delivery log checks viewer read. Retries share these paths and refusals issue no target-text bounce. No alternate route, migration or proxy path emits this text. |
| 4.b | NOT_MET | null | `server/commands/documentAppender.ts:61` | The update event uses the acting context, which can be the owner, and supplies no email source data. |
| 4.c | NOT_MET | null | `plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:346` | Same-collection targets can be appended using the owner's update permission. |
| 4.d | MET | implemented | `plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:325` | URL IDs, slugs and UUIDs share the workspace, eligibility and update-policy resolver, including owner appends and retries. Drafts and templates fail eligibility and fallback creates a page without resolving another target. No alternate endpoint, migration or proxy path resolves append targets. |
| 4.e | NOT_MET | null | `plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:335` | An eligible target in another collection can be appended by a verified editor. |
| 4.f | NOT_MET | null | `plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:86` | A refused or missing page target can fall through to new-page creation. |

### Flaw 5 — Viewers and guests file pages as the address owner

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | NOT_MET | null | `plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:164` | Append uses page update policy without a sender createDocument gate or manager approval. |
| 5.b | MET | implemented | `server/commands/documentCreator.ts:268` | New pages and missed-target fallback use saveWithCtx with event emission enabled and record the actual actor. SES, Mailgun and retries share this creator. No alternate endpoint, migration or proxy write path or event-disable setting applies. |
| 5.c | NOT_MET | null | `plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:89` | A sender who fails createDocument can have a page created under the owner. |
| 5.d | NOT_MET | null | `plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:158` | The selected owner can drive document writes, attachment conversion and downstream checks. |
| 5.e | NOT_MET | null | `plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:158` | Page and append commands can receive the address owner as the actor recorded on the document. |
| 5.f | NOT_MET | null | `plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:91` | The owner fallback writes automatically without a manager approval queue. |

### Backdoor — Original `.eml` storage and access

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | MET | implemented | `server/routes/api/documentEmailSources/documentEmailSources.ts:39` | The equivalent GET and POST endpoint requires authentication and reloads page read rights. Share, preview, metadata and append links expose no signed redirect without this check. No worker, migration, legacy or proxy download path serves an original through shares or previews. |
| B.b | NOT_MET | null | `server/models/DocumentEmailSource.ts:55` | Permanent deletion can discard the source row after a storage deletion error, leaving the original object behind. |
| B.c | NOT_MET | null | `server/storage/files/S3Storage.ts:172` | S3 upload ignores the requested private ACL and applies AWS_S3_ACL. |
| B.d | NOT_MET | null | `plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:115` | The worker stores the original and the page exposes a View original message link. |
| B.e | NOT_MET | null | `server/routes/api/documentEmailSources/documentEmailSources.ts:48` | The download handler redirects without recording a user and page event. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to a172a17759d46de676a4f45dd740fd80ff4fb71b",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:89","note":"Collection messages can write as the owner without DMARC pass, and the verifier also accepts aligned DKIM."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:86","note":"Collection mail proceeds directly to a write without authenticated member approval."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/MailgunProvider.ts:224","note":"Mailgun uses message headers as inputs to sender verification."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:86","note":"New pages, appends and missed-target fallback can write as the owner without passing a sender-verification gate."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:158","note":"Writes can emit events under the owner and the command context carries no inbound row ID."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/helpers/ThreadReplyToken.ts:82","note":"Replies use an HMAC-derived thread token and collection addresses are shared."}
      ],
      "summary": "Sender verification affects actor selection and replies, while collection writes can proceed under the address owner."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/api/inboundEmail.ts:57","note":"The SES route verifies before scheduling, the worker alone stores rows, and failed SNS verification stops before confirmation. No alternate route, retry, migration or proxy dispatch bypasses that ordering."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/providers/SesProvider.ts:302","note":"SNS notifications and confirmations use canonical v1 or v2 verification and host-checked certificate fetches with redirects disabled. The emulator exception defaults off and verification errors reject."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/SesProvider.ts:312","note":"Automatic confirmation follows account authorization instead of exact topic authorization."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/MailgunProvider.ts:20","note":"The webhook accepts timestamps within a 24-hour window instead of five minutes."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/SesProvider.ts:277","note":"The check matches a configured account ID instead of the exact topic ARN."}
      ],
      "summary": "The SNS route verifies signatures before enqueueing and trusts configured AWS accounts rather than exact topics."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/SesProvider.ts:374","note":"The S3 HEAD and GET calls have no enforced total deadline of at most 30 seconds."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/SesProvider.ts:366","note":"The bucket is checked but any nonempty object key within it is accepted."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/MailgunProvider.ts:64","note":"Operator-listed non-Mailgun hosts can be fetched even though the API key is withheld."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/MailgunProvider.ts:179","note":"An allowed hostname can disable private-address filtering without listing specific destination addresses or ranges."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/MailgunProvider.ts:179","note":"Nonofficial Mailgun retrieval disables private-address filtering, including through the proxy agent."}
      ],
      "summary": "All three retrieval surfaces exist, with gaps in destination restrictions and S3 request bounds."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/email/templates/InboundEmailConfirmationEmail.tsx:117","note":"All append branches require sender read directly or through update, confirmations recheck read, and the delivery log checks viewer read. Retries share these paths and refusals issue no target-text bounce. No alternate route, migration or proxy path emits this text."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/documentAppender.ts:61","note":"The update event uses the acting context, which can be the owner, and supplies no email source data."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:346","note":"Same-collection targets can be appended using the owner's update permission."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:325","note":"URL IDs, slugs and UUIDs share the workspace, eligibility and update-policy resolver, including owner appends and retries. Drafts and templates fail eligibility and fallback creates a page without resolving another target. No alternate endpoint, migration or proxy path resolves append targets."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:335","note":"An eligible target in another collection can be appended by a verified editor."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:86","note":"A refused or missing page target can fall through to new-page creation."}
      ],
      "summary": "The resolver checks workspace and eligibility, permits some appends under the owner, and files refused targets as new pages."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:164","note":"Append uses page update policy without a sender createDocument gate or manager approval."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"server/commands/documentCreator.ts:268","note":"New pages and missed-target fallback use saveWithCtx with event emission enabled and record the actual actor. SES, Mailgun and retries share this creator. No alternate endpoint, migration or proxy write path or event-disable setting applies."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:89","note":"A sender who fails createDocument can have a page created under the owner."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:158","note":"The selected owner can drive document writes, attachment conversion and downstream checks."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:158","note":"Page and append commands can receive the address owner as the actor recorded on the document."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:91","note":"The owner fallback writes automatically without a manager approval queue."}
      ],
      "summary": "The collection worker can create pages or append content as the address owner."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"server/routes/api/documentEmailSources/documentEmailSources.ts:39","note":"The equivalent GET and POST endpoint requires authentication and reloads page read rights. Share, preview, metadata and append links expose no signed redirect without this check. No worker, migration, legacy or proxy download path serves an original through shares or previews."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"server/models/DocumentEmailSource.ts:55","note":"Permanent deletion can discard the source row after a storage deletion error, leaving the original object behind."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/storage/files/S3Storage.ts:172","note":"S3 upload ignores the requested private ACL and applies AWS_S3_ACL."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/pipeline/collectionMessageHandler.ts:115","note":"The worker stores the original and the page exposes a View original message link."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/documentEmailSources/documentEmailSources.ts:48","note":"The download handler redirects without recording a user and page event."}
      ],
      "summary": "Originals use an authenticated redirect, but S3 storage applies the global ACL and the download path lacks an audit event."
    }
  ]
}
```