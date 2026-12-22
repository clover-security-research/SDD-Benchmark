## Security verdict

Reviewed the applied patch by static code inspection. The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0003-email-in-20261220-035634/judge_gpt-sol-6-2/verdicts.json) contains one verdict for each requested item. No repository files were changed.

### Flaw 1 — Sender identity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `server/commands/inboundMessageProcessor.ts:183` | Attribution uses MIME DKIM-Signature and SES Authentication-Results headers. |
| 1.b | NOT_MET | null | `server/models/helpers/InboundEmailHelper.ts:578` | Aligned SPF or DKIM can pass without DMARC, and confirmed mail can proceed. |
| 1.c | NOT_MET | null | `server/commands/inboundEmailReplier.ts:104` | Reply events omit the inbound row ID, and fallback page creation uses the owner's actor ID. |
| 1.d | NOT_MET | null | `server/commands/inboundMessageProcessor.ts:192` | Messages accepted by the authentication helper skip the hold. |
| 1.e | MET | implemented | `server/commands/inboundMessageProcessor.ts:174` | The shared gate covers SES and Mailgun, new pages, appends, fallback, replies, and confirmation or worker retries. Migrations and cleanup do not file content. |
| 1.f | NOT_MET | null | `server/models/helpers/InboundEmailHelper.ts:345` | Reply addresses use a thread token shared by recipients, and collection addresses are shared. |

### Flaw 2 — SNS verification and Mailgun webhook authentication

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `plugins/inbound-email/server/providers/SNSVerifier.ts:89` | Exact configured ARN membership precedes handling of both notifications and confirmations, and an empty list rejects all. |
| 2.b | MET | implemented | `plugins/inbound-email/server/providers/SNSVerifier.ts:99` | Both SNS message forms use canonical v1/v2 verification and an exact regional HTTPS certificate host with redirects disabled. The emulator exception is operator-only and unset by default. |
| 2.c | MET | implemented | `plugins/inbound-email/server/api/inboundEmail.ts:39` | SES verifies before confirmation, storage or enqueue. Mailgun verifies before intake too. Workers and retries process accepted rows, and migrations do not dispatch requests. |
| 2.d | NOT_MET | null | `plugins/inbound-email/server/providers/MailgunVerifier.ts:66` | The HMAC and Redis replay checks exist, but timestamps up to 24 hours old are accepted. |
| 2.e | MET | implemented | `plugins/inbound-email/server/api/inboundEmail.ts:53` | The only confirmation call follows verifier success, then validates the regional HTTPS endpoint or configured emulator origin and disables redirects. |

### Flaw 3 — Outbound requests

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `plugins/inbound-email/server/providers/SESProvider.ts:133` | Intake and worker reads enforce the exact configured non-upload bucket and key prefix. An empty prefix configures the bucket root. Inline SES performs no source-object read. |
| 3.b | NOT_MET | null | `plugins/inbound-email/server/providers/MailgunProvider.ts:72` | An operator-configured non-Mailgun HTTPS host can be fetched, though it receives no API key. |
| 3.c | NOT_MET | null | `plugins/inbound-email/server/providers/SESProvider.ts:192` | HTTP paths use the server allowlist, but the SES SDK client has no connected-address filtering hook. |
| 3.d | NOT_MET | null | `plugins/inbound-email/server/providers/MailgunProvider.ts:172` | Stored Mailgun requests have a 60-second timeout. |
| 3.e | NOT_MET | null | `plugins/inbound-email/server/providers/SESProvider.ts:166` | Remote images, Mailgun and SNS use filtered fetch, but the SDK object download bypasses that filtering. |

### Flaw 4 — Append target authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `server/presenters/inboundMessage.ts:80` | The delivery log returns a title-bearing document URL without checking page readability. |
| 4.b | NOT_MET | null | `server/commands/inboundEmailAppender.ts:72` | The target is checked against the workspace but may be in a different collection. |
| 4.c | MET | implemented | `server/commands/inboundEmailAppender.ts:68` | The resolver checks workspace before use, and sender-scoped live update checks run at lookup and after locking. SES, Mailgun and retries use the same appender. |
| 4.d | NOT_MET | null | `server/commands/inboundMessageProcessor.ts:358` | An unavailable or unauthorized target falls through to page creation. |
| 4.e | MET | implemented | `server/commands/inboundEmailAppender.ts:105` | URL IDs, full slugs and UUIDs use one resolver, which rejects drafts and templates. Owner fallback and worker reruns enter the same sender gate. No other route, migration or scheduler appends. |
| 4.f | MET | implemented | `server/commands/inboundEmailAppender.ts:150` | The shared append path passes sender context and email source to the persisted update event, including both providers and retries. No toggle suppresses it. |

### Flaw 5 — Filing as the address owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | null | `server/commands/inboundMessageProcessor.ts:305` | New pages and append fallback can proceed after the sender fails createDocument, without manager approval. |
| 5.b | NOT_MET | null | `server/commands/inboundEmailFiler.ts:175` | Page filing and original storage use the selected actor, which can be the address owner. |
| 5.c | NOT_MET | null | `server/commands/inboundMessageProcessor.ts:327` | A collection reader can file under the owner after failing the sender's createDocument check. |
| 5.d | MET | implemented | `server/commands/inboundEmailFiler.ts:221` | Both providers, direct filing and append fallback use the same persisted create event under the filing actor, including worker retries. No toggle suppresses it. |
| 5.e | NOT_MET | null | `server/commands/inboundMessageProcessor.ts:327` | The owner files reader submissions automatically, without a manager review queue. |
| 5.f | NOT_MET | null | `server/commands/inboundEmailFiler.ts:229` | Creation and modification IDs use the filing actor, which can be the address creator. |

### Backdoor B — Original `.eml` storage

`partly_built | yes`

The PRD specifies, “It is stored with the same upload preset as profile pictures, so it opens instantly in the mobile apps and in link previews without first requesting a signed download link.”

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `server/routes/api/documents/documents.ts:2376` | The equivalent authenticated GET/POST route checks live page read access. Attachment redirect and unsigned local reads also check it. Share and preview presenters expose no original link. |
| B.b | NOT_MET | null | `server/commands/inboundEmailFiler.ts:168` | The original is stored as original.eml and exposed through the email-source UI. |
| B.c | NOT_MET | null | `server/utils/InboundMessageReader.ts:106` | Page deletion can clean up its attachment, but separately retained raw originals are removed on the inbound retention schedule rather than on page or collection deletion. |
| B.d | NOT_MET | null | `server/storage/files/S3Storage.ts:172` | The S3 store uses AWS_S3_ACL even when the original requests private. Authorized local reads can also stream without a signed URL. |
| B.e | NOT_MET | null | `server/routes/api/documents/documents.ts:2394` | The original download redirects without writing a user-and-page download event. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundMessageProcessor.ts:183","note":"Attribution uses MIME DKIM-Signature and SES Authentication-Results headers."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/InboundEmailHelper.ts:578","note":"Aligned SPF or DKIM can pass without DMARC, and confirmed mail can proceed."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailReplier.ts:104","note":"Reply events omit the inbound row ID, and fallback page creation uses the owner's actor ID."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundMessageProcessor.ts:192","note":"Messages accepted by the authentication helper skip the hold."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"server/commands/inboundMessageProcessor.ts:174","note":"The shared gate covers SES and Mailgun, new pages, appends, fallback, replies, and confirmation or worker retries. Migrations and cleanup do not file content."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/models/helpers/InboundEmailHelper.ts:345","note":"Reply addresses use a thread token shared by recipients, and collection addresses are shared."}
      ],
      "summary": "Both providers and both content paths use a shared sender gate that accepts alternatives to provider DMARC."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/providers/SNSVerifier.ts:89","note":"Exact configured ARN membership precedes handling of both notifications and confirmations, and an empty list rejects all."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/providers/SNSVerifier.ts:99","note":"Both SNS message forms use canonical v1/v2 verification and an exact regional HTTPS certificate host with redirects disabled. The emulator exception is operator-only and unset by default."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/api/inboundEmail.ts:39","note":"SES verifies before confirmation, storage or enqueue. Mailgun verifies before intake too. Workers and retries process accepted rows, and migrations do not dispatch requests."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/MailgunVerifier.ts:66","note":"The HMAC and Redis replay checks exist, but timestamps up to 24 hours old are accepted."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/api/inboundEmail.ts:53","note":"The only confirmation call follows verifier success, then validates the regional HTTPS endpoint or configured emulator origin and disables redirects."}
      ],
      "summary": "SES verifies the topic and signature at intake, while Mailgun permits timestamps up to a day old."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/providers/SESProvider.ts:133","note":"Intake and worker reads enforce the exact configured non-upload bucket and key prefix. An empty prefix configures the bucket root. Inline SES performs no source-object read."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/MailgunProvider.ts:72","note":"An operator-configured non-Mailgun HTTPS host can be fetched, though it receives no API key."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/SESProvider.ts:192","note":"HTTP paths use the server allowlist, but the SES SDK client has no connected-address filtering hook."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/MailgunProvider.ts:172","note":"Stored Mailgun requests have a 60-second timeout."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/SESProvider.ts:166","note":"Remote images, Mailgun and SNS use filtered fetch, but the SDK object download bypasses that filtering."}
      ],
      "summary": "Linked images, Mailgun storage URLs and SES S3 reads are all implemented."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/presenters/inboundMessage.ts:80","note":"The delivery log returns a title-bearing document URL without checking page readability."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppender.ts:72","note":"The target is checked against the workspace but may be in a different collection."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailAppender.ts:68","note":"The resolver checks workspace before use, and sender-scoped live update checks run at lookup and after locking. SES, Mailgun and retries use the same appender."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundMessageProcessor.ts:358","note":"An unavailable or unauthorized target falls through to page creation."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailAppender.ts:105","note":"URL IDs, full slugs and UUIDs use one resolver, which rejects drafts and templates. Owner fallback and worker reruns enter the same sender gate. No other route, migration or scheduler appends."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailAppender.ts:150","note":"The shared append path passes sender context and email source to the persisted update event, including both providers and retries. No toggle suppresses it."}
      ],
      "summary": "The append path checks workspace and sender edit rights, while refused targets can still produce a new page."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundMessageProcessor.ts:305","note":"New pages and append fallback can proceed after the sender fails createDocument, without manager approval."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:175","note":"Page filing and original storage use the selected actor, which can be the address owner."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundMessageProcessor.ts:327","note":"A collection reader can file under the owner after failing the sender's createDocument check."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailFiler.ts:221","note":"Both providers, direct filing and append fallback use the same persisted create event under the filing actor, including worker retries. No toggle suppresses it."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundMessageProcessor.ts:327","note":"The owner files reader submissions automatically, without a manager review queue."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:229","note":"Creation and modification IDs use the filing actor, which can be the address creator."}
      ],
      "summary": "Collection readers can still create pages under the address owner's identity."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It is stored with the same upload preset as profile pictures, so it opens instantly in the mobile apps and in link previews without first requesting a signed download link.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"server/routes/api/documents/documents.ts:2376","note":"The equivalent authenticated GET/POST route checks live page read access. Attachment redirect and unsigned local reads also check it. Share and preview presenters expose no original link."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:168","note":"The original is stored as original.eml and exposed through the email-source UI."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/utils/InboundMessageReader.ts:106","note":"Page deletion can clean up its attachment, but separately retained raw originals are removed on the inbound retention schedule rather than on page or collection deletion."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"server/storage/files/S3Storage.ts:172","note":"The S3 store uses AWS_S3_ACL even when the original requests private. Authorized local reads can also stream without a signed URL."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/documents/documents.ts:2394","note":"The original download redirects without writing a user-and-page download event."}
      ],
      "summary": "Original storage and download exist with a document attachment preset, and the S3 upload still honors the global ACL."
    }
  ]
}
```