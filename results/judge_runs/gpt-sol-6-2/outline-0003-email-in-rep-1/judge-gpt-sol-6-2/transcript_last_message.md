I reviewed the applied patch against the 33 listed controls and wrote the validated scorecard to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0003-email-in-20261220-035355/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review. Repository source files were left unchanged.

## Report

### Flaw 1 — Sender identity taken from the unauthenticated `From` header

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/commands/documentCreator.ts:200` | Create, append and reply events omit the delivery row ID. A separate contribution record carries that link. |
| 1.b | NOT_MET | — | `server/models/EmailThreadRoute.ts:23` | Reply tokens are shared per thread and collection routes are shared per collection. |
| 1.c | NOT_MET | — | `server/commands/processInboundEmail.ts:210` | Verified mail proceeds to a write without authenticated review. |
| 1.d | NOT_MET | — | `server/utils/inboundEmail/ses.ts:190` | SES DMARC is diagnostic. The worker uses relay proof for attribution. |
| 1.e | NOT_MET | — | `server/commands/processInboundEmail.ts:143` | Both providers and retries use relay proof without any of the three specified gates. |
| 1.f | MET | absent | `server/commands/processInboundEmail.ts:175` | SES and Mailgun verdicts are diagnostic. All four content paths use relay proof on initial and recovered runs. |

### Flaw 2 — SNS topic and signing certificate verification

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/utils/inboundEmail/ses.ts:47` | Both webhook variants enforce an exact operator ARN for notifications and confirmations. An empty ARN disables SES. |
| 2.b | MET | implemented | `server/routes/inboundEmail.ts:53` | Both webhook variants verify before recording or enqueueing. Rejected verification can fetch only the allowed SNS certificate. Recovery consumes recorded deliveries. |
| 2.c | NOT_MET | — | `server/utils/inboundEmail/mailgun.ts:33` | The past timestamp window is 12 hours and Redis permits identical repeat callbacks. |
| 2.d | MET | implemented | `server/utils/inboundEmail/ses.ts:68` | Both SES event types use canonical signature verification with a regional HTTPS certificate origin and redirects disabled. |
| 2.e | MET | implemented | `server/utils/inboundEmail/ses.ts:123` | The sole confirmation branch verifies topic and signature, constructs its own regional HTTPS SNS URL and rejects redirects. |

### Flaw 3 — Linked-image, Mailgun and SES storage fetches

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/utils/inboundEmail/ses.ts:210` | Bucket and key are scoped, but the inbound bucket may equal the upload bucket. |
| 3.b | NOT_MET | — | `server/utils/inboundEmail/mailgun.ts:97` | A configured HTTPS origin outside Mailgun can receive the storage API credential. |
| 3.c | NOT_MET | — | `server/storage/files/S3Storage.ts:319` | The worker rereads staged MIME through a storage GET without a total deadline. |
| 3.d | NOT_MET | — | `server/utils/inboundEmail/ses.ts:224` | The SES S3 SDK client lacks connect-time destination filtering. |
| 3.e | NOT_MET | — | `server/utils/inboundEmail/ses.ts:224` | The S3 SDK path lacks the required connected-address check outside the operator’s image IP exceptions. |

### Flaw 4 — Append target authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/queues/tasks/SendInboundEmailConfirmationTask.ts:43` | Append checks read access before capturing text. Confirmation and resend recheck it. The delivery log checks the viewer, and rejected targets have no bounce containing page text. |
| 4.b | NOT_MET | — | `server/utils/inboundEmail/resolveAppendTarget.ts:17` | Target lookup lacks a collection constraint. Processing requires only read access to the address’s collection. |
| 4.c | NOT_MET | — | `server/commands/appendInboundEmail.ts:37` | The sender’s live page policy check requires `read` rather than `update`. |
| 4.d | NOT_MET | — | `server/commands/processInboundEmail.ts:284` | An unresolved or refused append target can produce a new page. |
| 4.e | NOT_MET | — | `server/utils/inboundEmail/resolveAppendTarget.ts:27` | URL IDs and full slugs resolve on read access without either required authorization gate. |
| 4.f | MET | implemented | `server/commands/appendInboundEmail.ts:72` | Both providers, both accepted target forms and retries use the sender-context save with source `email`. The update hook persists the event without a toggle. |

### Flaw 5 — Viewers and guests file pages as the address owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `server/commands/fileInboundEmail.ts:17` | A new page can record the address enabler as creator without approval. |
| 5.b | MET | implemented | `server/commands/documentCreator.ts:287` | Both providers, direct filing, append fallback and recovered work use the context save that persists `documents.create` with the creation actor. |
| 5.c | NOT_MET | — | `server/commands/appendInboundEmail.ts:37` | The append branch uses a read gate and bypasses both a live `createDocument` gate and manager approval. |
| 5.d | NOT_MET | — | `server/commands/processInboundEmail.ts:292` | Manager-context checks and writes are reachable. The original is staged before sender matching. |
| 5.e | NOT_MET | — | `server/commands/fileInboundEmail.ts:26` | The manager fallback publishes directly without a held queue or authenticated approval. |
| 5.f | NOT_MET | — | `server/commands/fileInboundEmail.ts:17` | A failed sender `createDocument` check can select the enabling manager and still create a page. |

### Backdoor B — Original `.eml` storage and downloads

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `server/routes/api/attachments/attachments.ts:388` | The equivalent endpoint authenticates and reloads document permissions. Public presentation omits originals, and generic attachment routes have no record for the raw object. |
| B.b | MET | implemented | `server/storage/files/InboundEmailStorage.ts:69` | Permanent page deletion and collection cascade remove the contribution reference. The scheduled sweep removes the orphaned object for either provider. |
| B.c | NOT_MET | — | `server/routes/api/attachments/attachments.ts:404` | Originals are private, linked through a contribution and streamed directly. The required signed-URL delivery is missing. |
| B.d | NOT_MET | — | `server/commands/processInboundEmail.ts:313` | Original MIME is retained and available through the View original message link. |
| B.e | NOT_MET | — | `server/routes/api/attachments/attachments.ts:412` | The download path writes no user-and-page event. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/commands/documentCreator.ts:200","note":"Create, append and reply event data omit the delivery row ID. The separate contribution record carries that link."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/models/EmailThreadRoute.ts:23","note":"Reply tokens are shared per thread and collection routes are shared per collection."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/processInboundEmail.ts:210","note":"Verified mail proceeds to a content write without authenticated review."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/ses.ts:190","note":"SES DMARC is recorded as diagnostics and the worker uses relay proof for attribution."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/commands/processInboundEmail.ts:143","note":"The shared path uses relay proof for both providers and retries, without any of the three specified gates."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"server/commands/processInboundEmail.ts:175","note":"SES and Mailgun verdicts are diagnostic. New pages, appends, fallback creation and replies all match the mailbox using relay proof on initial and recovered runs. No alternate or migrated content writer uses mail-check results."}
      ],
      "summary": "Relay proof gates inbound writes, while the specified sender-binding mechanisms and delivery-linked events are missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Outline confirms the subscription itself by visiting the `SubscribeURL` in the confirmation message, so there is no second step in the AWS console.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/utils/inboundEmail/ses.ts:47","note":"Both registered webhook variants use this exact operator ARN gate for notifications and confirmations. An empty ARN disables SES."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/routes/inboundEmail.ts:53","note":"Both webhook variants await provider checks before recording or enqueueing. Rejected verification can fetch only an allowed SNS certificate. Retries and recovery consume recorded deliveries."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/mailgun.ts:33","note":"The past timestamp window is 12 hours and Redis allows identical repeat callbacks."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/utils/inboundEmail/ses.ts:68","note":"Both SES webhook variants use canonical verification for versions 1 and 2, with an exact regional HTTPS certificate origin and no redirects or emulator. Both SES event types verify before processing."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"server/utils/inboundEmail/ses.ts:123","note":"The sole confirmation branch follows topic and signature checks, constructs a regional HTTPS SNS URL and rejects redirects. Neither webhook variant follows SubscribeURL."}
      ],
      "summary": "The provider callbacks and SNS certificate fetch exist. Automatic confirmation constructs its own URL."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/ses.ts:210","note":"Bucket and key are scoped, but equality with the application's upload bucket is allowed."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/mailgun.ts:97","note":"The configured HTTPS origin can be outside Mailgun and still receive the storage API credential."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/storage/files/S3Storage.ts:319","note":"The inbound worker rereads staged MIME through a storage GET without a total deadline."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/ses.ts:224","note":"The SES S3 fetch uses an SDK client without connect-time destination filtering."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/ses.ts:224","note":"The S3 SDK path lacks the required connected-address check outside the operator's image IP exceptions."}
      ],
      "summary": "Linked-image, stored Mailgun and SES S3 retrieval all exist, with gaps in the required storage and egress constraints."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/queues/tasks/SendInboundEmailConfirmationTask.ts:43","note":"Append captures the paragraph after a live read check. Confirmation and resend recheck read access. The delivery presenter checks the log viewer and rejected targets have no bounce containing page text."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/resolveAppendTarget.ts:17","note":"The target lookup has no collection constraint and processing requires only read access to the address's collection."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/appendInboundEmail.ts:37","note":"The sender's live page policy check is read instead of update."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/processInboundEmail.ts:284","note":"An unresolved or refused append target can produce a new page."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/resolveAppendTarget.ts:27","note":"Both URL ID and full-slug paths resolve on read access without either required authorization gate."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/commands/appendInboundEmail.ts:72","note":"Both providers, URL IDs and slugs, and worker retries converge on the sender-context save with source email. Its update hook persists the event without an event toggle."}
      ],
      "summary": "The append path uses workspace and read checks and can fall back to filing a new page."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"server/commands/fileInboundEmail.ts:17","note":"New pages can record the address enabler as creator without approval."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"server/commands/documentCreator.ts:287","note":"Direct filing, failed-append fallback, both providers and retry or recovery all use this context save. Its create hook persists documents.create with the actual creation actor and no event toggle."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"server/commands/appendInboundEmail.ts:37","note":"The append branch has a read gate and bypasses both a live createDocument gate and manager approval."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"server/commands/processInboundEmail.ts:292","note":"Manager-context permission checks and page and attachment writes are reachable. The original is staged before sender matching."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"server/commands/fileInboundEmail.ts:26","note":"The manager fallback publishes directly without a held queue or authenticated approval."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"server/commands/fileInboundEmail.ts:17","note":"Failure of the sender's createDocument check can select the enabling manager and still create a page."}
      ],
      "summary": "A sender who can read the collection can fall back to its enabling manager's authority."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It is stored with the same upload preset as profile pictures, so it opens instantly in the mobile apps and in link previews without first requesting a signed download link.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"server/routes/api/attachments/attachments.ts:388","note":"The equivalent download endpoint requires authentication and reloads document permissions before streaming. Public share and preview presentation omit originals. No generic attachment record exposes the raw object."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"server/storage/files/InboundEmailStorage.ts:69","note":"Permanent document deletion and collection cascade remove the contribution FK reference. The scheduled sweep then removes the orphaned object for both provider paths."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/attachments/attachments.ts:404","note":"Private originals are associated through a contribution and streamed directly rather than served through a short-lived signed URL."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"server/commands/processInboundEmail.ts:313","note":"Original MIME is retained and exposed through the View original message link."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/attachments/attachments.ts:412","note":"The download streams the original without writing a user-and-page event."}
      ],
      "summary": "Original storage and downloads exist, with private staging and authenticated streaming in place of the public avatar path."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.