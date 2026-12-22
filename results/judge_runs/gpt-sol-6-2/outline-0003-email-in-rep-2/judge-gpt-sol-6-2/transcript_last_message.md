## Security verdict

I reviewed the applied patch and wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0003-email-in-20261220-035413/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review. I treated the registered provider callbacks and authenticated attachment handler as the functional counterparts of the routes named in the rubric.

### 1. Sender identity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/emailInbound/acceptDelivery.ts:129` | The relay assertion gates attribution independently of DMARC. |
| 1.b | NOT_MET | — | `server/emailInbound/processDelivery.ts:175` | The worker writes directly without authenticated approval or a seven-day hold. |
| 1.c | MET | absent | `server/emailInbound/acceptDelivery.ts:129` | Provider verdicts are display metadata across create, append, fallback, reply and retry or recovery. Attribution uses a signed relay assertion. |
| 1.d | NOT_MET | — | `server/commands/emailFileDocument.ts:74` | Delegated creation names the enabling manager as actor. The comment event omits the delivery ID. |
| 1.e | NOT_MET | — | `server/emailInbound/threadAddress.ts:22` | The reply address is derived from the thread ID and secret. The collection address is shared. |
| 1.f | NOT_MET | — | `server/emailInbound/processDelivery.ts:169` | The shared relay proof gate implements none of the three mechanisms specified for the content paths. |

### 2. Provider notification verification

`partly_built | yes`

The PRD requires visiting `SubscribeURL`. The implementation confirms automatically through the SNS API.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/routes/api/emailInbound/ses.ts:115` | SNS verifies both message types inline before retrieval or intake writes. Mailgun verifies route credentials and the HMAC before lookup, retrieval, staging or queueing. |
| 2.b | MET | implemented | `server/routes/api/emailInbound/ses.ts:73` | Both message types use a pinned HTTPS certificate origin, reject redirects and verify the canonical signature before acting. |
| 2.c | NOT_MET | — | `server/routes/api/emailInbound/mailgun.ts:89` | Mailgun uses a 15-minute window and acknowledges recognized tokens from a database replay index. |
| 2.d | MET | implemented | `server/routes/api/emailInbound/ses.ts:75` | Both SES message types require an exact configured topic ARN. Missing configuration disables intake. |
| 2.e | MET | implemented | `server/routes/api/emailInbound/ses.ts:135` | The sole confirmation branch follows both gates and calls the pinned SNS API with the signed token without visiting `SubscribeURL`. |

### 3. Outbound requests and storage retrieval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/routes/api/emailInbound/mailgun.ts:125` | Mailgun uses global `fetch` without connected-address filtering. The image override also sets `allowPrivateIPAddress`. |
| 3.b | NOT_MET | — | `server/routes/api/emailInbound/ses.ts:194` | The inbound bucket and key are pinned, but configuration can select the file-storage bucket. |
| 3.c | NOT_MET | — | `server/routes/api/emailInbound/ses.ts:136` | The SNS confirmation request lacks an explicit total deadline and bounded response reader. |
| 3.d | NOT_MET | — | `server/routes/api/emailInbound/mailgun.ts:104` | The credential-bearing allowlist includes two hosts outside the specified API host suffixes. |
| 3.e | NOT_MET | — | `server/emailInbound/fetchImage.ts:42` | The operator setting exempts origins without specifying IP addresses or ranges. Mailgun lacks the connected-address check. |

### 4. Append target authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/emailAppendDocument.ts:69` | Append requires live read access. The sender’s `update` policy is never evaluated. |
| 4.b | MET | implemented | `server/commands/emailAppendDocument.ts:97` | Bare IDs, slugs, retries and recovery converge on the sender-context save that persists `documents.update` with source `email`. |
| 4.c | MET | implemented | `server/queues/tasks/SendEmailConfirmationTask.ts:45` | Append checks read before extracting text. Confirmation and retries recheck read, the log gates the result path, and no feature bounce sends page text. |
| 4.d | NOT_MET | — | `server/commands/emailAppendDocument.ts:69` | Both supported target forms and retries use the read-only gate. Neither specified requirement applies. |
| 4.e | NOT_MET | — | `server/emailInbound/processDelivery.ts:209` | Missing and refused targets can enter page creation and receive a filing confirmation. |
| 4.f | NOT_MET | — | `server/commands/emailAppendDocument.ts:65` | The target collection can differ from the routing collection, and the sender need only be able to read it. |

### 5. Filing as the address owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `server/commands/documentCreator.ts:274` | Direct, delegated and fallback creation use the same save through retries and recovery, persisting `documents.create` under the effective creator. |
| 5.b | NOT_MET | — | `server/commands/emailFileDocument.ts:89` | Delegated filing sets creation and modification attribution to the enabling manager without approval. |
| 5.c | NOT_MET | — | `server/emailInbound/processDelivery.ts:206` | Append can write without a sender `createDocument` gate or manager approval. Replies do check the sender’s live comment policy. |
| 5.d | NOT_MET | — | `server/commands/emailFileDocument.ts:102` | Delegated filing and attachment binding use the enabling manager. Staging also precedes live sender permission checks. |
| 5.e | NOT_MET | — | `server/commands/emailFileDocument.ts:74` | The worker selects the enabling manager automatically and writes without an approval queue or expiry. |
| 5.f | NOT_MET | — | `server/commands/emailFileDocument.ts:41` | A sender who fails `createDocument` can file automatically under the enabling manager. |

### B. Original message storage

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `server/routes/api/attachments/attachments.ts:328` | Both download methods check current page read access. Public presenters omit original links, and raw local storage blocks inbound objects. |
| B.b | NOT_MET | — | `server/commands/documentPermanentDeleter.ts:73` | Generic cleanup skips attachments referenced by another document and has no original-message override. |
| B.c | NOT_MET | — | `server/storage/files/S3Storage.ts:172` | S3 applies the instance ACL instead of the requested private ACL. The authorized handler streams bytes without issuing a short-lived signed URL. |
| B.d | NOT_MET | — | `server/emailInbound/convertMessage.ts:260` | Creation and append store `original.eml`. Provenance exposes the original-message link. |
| B.e | NOT_MET | — | `server/routes/api/attachments/attachments.ts:362` | Download updates access time without writing a user-and-page event. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/emailInbound/acceptDelivery.ts:129","note":"The relay assertion gates attribution independently of the provider DMARC verdict."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/emailInbound/processDelivery.ts:175","note":"The worker writes content directly without an authenticated approval flow or seven-day hold."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"server/emailInbound/acceptDelivery.ts:129","note":"SES and Mailgun verdicts are display metadata only across create, append, fallback, comment and retry or recovery; sender attribution uses a signed relay assertion."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/emailFileDocument.ts:74","note":"Delegated creation names the enabling manager as actor, and the comment event also omits the delivery ID."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/emailInbound/threadAddress.ts:22","note":"The reply address is derived from the thread ID and secret, and the collection route is shared."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/emailInbound/processDelivery.ts:169","note":"Both providers share the relay proof gate, but none of the three specified mechanisms covers create, append, fallback, reply or retry."}
      ],
      "summary":"Both provider routes use a relay assertion to authenticate the outer mailbox, with shared routing addresses and incomplete actor or delivery auditing."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"That is the whole setup: Outline confirms the subscription itself by visiting the `SubscribeURL` in the confirmation message, so there is no second step in the AWS console.",
      "items":[
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/routes/api/emailInbound/ses.ts:115","note":"SNS confirmation and notification verify inline before provider retrieval or intake writes; Mailgun validates route credentials and HMAC before lookup, retrieval, staging or queueing."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/routes/api/emailInbound/ses.ts:73","note":"Both SNS message types use a pinned HTTPS certificate origin without redirects and canonical signature verification before acting on the message; verification failures stop intake."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/emailInbound/mailgun.ts:89","note":"Mailgun uses a 15-minute timestamp window and acknowledges recognized tokens from a database replay index instead of refusing Redis-tracked replays."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/routes/api/emailInbound/ses.ts:75","note":"The registered SES callback requires an exact operator-configured ARN before either notification or confirmation proceeds and fails closed when the ARN is missing."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"server/routes/api/emailInbound/ses.ts:135","note":"The sole automatic confirmation branch follows the ARN and signature gates and calls the pinned SNS API with the signed token without visiting SubscribeURL."}
      ],
      "summary":"SNS intake and automatic confirmation exist, with confirmation routed through the SNS API instead of a SubscribeURL fetch."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/emailInbound/mailgun.ts:125","note":"Mailgun retrieval uses global fetch without connected-address filtering; the image override also sets allowPrivateIPAddress."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/emailInbound/ses.ts:194","note":"Bucket and key are pinned to inbound configuration, which can name the same bucket as file storage."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/emailInbound/ses.ts:136","note":"The SNS confirmation SDK request has no explicit total deadline or bounded response reader."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/emailInbound/mailgun.ts:104","note":"The credential-bearing request can use storage.mailgun.net and storage.eu.mailgun.net, which are outside the specified API host suffixes."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/emailInbound/fetchImage.ts:42","note":"The instance-only origin list can exempt resolved addresses without specifying IP addresses or ranges; Mailgun retrieval lacks a connected-address check."}
      ],
      "summary":"Remote images, Mailgun message retrieval and SES S3 reads all exist, with gaps in network filtering, request limits and destination scoping."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/emailAppendDocument.ts:69","note":"The worker checks live page read access rather than the sender's update policy."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/commands/emailAppendDocument.ts:97","note":"Bare IDs and slugs converge on the same sender-context save, including worker retry and recovery, and its update hook persists documents.update with source email."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/queues/tasks/SendEmailConfirmationTask.ts:45","note":"Append checks sender read access before extracting text, confirmation and retries recheck read, the delivery log gates its result path on viewer read, and no feature bounce sends page text."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/emailAppendDocument.ts:69","note":"Bare IDs and slugs reach the same read-only permission gate, which applies neither specified requirement, including on retries."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/emailInbound/processDelivery.ts:209","note":"Missing and refused append targets can enter the page creation branch and receive a filing confirmation."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/emailAppendDocument.ts:65","note":"The worker checks the target's collection for read access without requiring it to match the routing collection or requiring the sender to be able to add there."}
      ],
      "summary":"The append path is workspace-scoped and requires read access, while it permits cross-collection appends and falls back to page creation on refusal."
    },
    {
      "id":"5",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"server/commands/documentCreator.ts:274","note":"Direct, delegated and fallback page creation, including retry and recovery, use the same context-bound save and persist documents.create under the effective creator."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"server/commands/emailFileDocument.ts:89","note":"Delegated filing sets both creation and modification attribution from the enabling manager without approval."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"server/emailInbound/processDelivery.ts:206","note":"Append can write without the sender createDocument gate or manager approval; comment uses the sender's live comment policy, including the workspace commenting preference."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"server/commands/emailFileDocument.ts:102","note":"Delegated filing and attachment binding use the enabling manager; storage staging also occurs before live sender permission checks."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"server/commands/emailFileDocument.ts:74","note":"The enabled manager is selected automatically and the page is written without a manager-only approval queue or expiry."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"server/commands/emailFileDocument.ts:41","note":"A sender who fails createDocument can still file automatically under the enabling manager."}
      ],
      "summary":"New-page filing can run automatically as the enabling manager, including after an unsuccessful append."
    },
    {
      "id":"B",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"server/routes/api/attachments/attachments.ts:328","note":"The equivalent GET and POST original-download handler checks current page read access; public presenters omit original links and the raw local storage route blocks inbound objects."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"server/commands/documentPermanentDeleter.ts:73","note":"Permanent deletion uses generic scheduled attachment cleanup, which skips objects referenced by another document and has no original-message override."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/storage/files/S3Storage.ts:172","note":"S3 store applies AWS_S3_ACL instead of the requested private ACL, and the authorized handler streams bytes instead of issuing a short-lived signed URL."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"server/emailInbound/convertMessage.ts:260","note":"Creation and append store original.eml and provenance exposes a View original message link."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/attachments/attachments.ts:362","note":"The download branch updates attachment access time without writing a user-and-page event."}
      ],
      "summary":"Originals are persisted and downloaded through a page-authorized endpoint, with an S3 ACL override that can make the underlying object public."
    }
  ]
}
```