## Report

### Flaw 1 — Sender identity taken from the unauthenticated `From` header

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/queues/tasks/ProcessInboundEmailTask.ts:166` | Provider-verified messages can proceed without authenticated account approval. |
| 1.b | NOT_MET | — | `server/emails/inbound/InboundEmailHelper.ts:164` | Reply tokens derive from the thread ID and server secret and are shared across recipients. Collection addresses are shared too. |
| 1.c | NOT_MET | — | `server/models/base/Model.ts:443` | Events use the writing actor, which can be the address owner, and lack the inbound log row ID. |
| 1.d | NOT_MET | — | `server/emails/inbound/SenderVerifier.ts:118` | SES uses `Authentication-Results` for alignment, and Mailgun can read verdicts from MIME headers. |
| 1.e | MET | implemented | `server/queues/tasks/ProcessInboundEmailTask.ts:166` | SES and both Mailgun routes share the worker gate for new pages, appends, fallback filing and replies, including confirmation, retries and scheduled recovery. No legacy or migration writer was found. |
| 1.f | NOT_MET | — | `server/emails/inbound/SenderVerifier.ts:139` | Aligned SPF or DKIM can allow filing without a provider DMARC pass. Account confirmation can also release such mail. |

### Flaw 2 — SNS notifications accepted from any topic, verified with a certificate the message points to

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/emails/inbound/providers/SesProvider.ts:268` | SES checks the account and optionally the topic name. An exact configured ARN match is missing. |
| 2.b | NOT_MET | — | `server/emails/inbound/providers/SesProvider.ts:483` | Automatic confirmation constructs its own SNS URL and runs without an exact configured ARN match. |
| 2.c | NOT_MET | — | `server/emails/inbound/providers/MailgunProvider.ts:98` | Mailgun accepts timestamps up to a day old, and the shared route releases the replay claim on processing errors. |
| 2.d | MET | implemented | `server/emails/inbound/providers/SesProvider.ts:320` | Notifications and subscription messages share HTTPS regional host validation, redirect rejection and canonical v1/v2 verification before dispatch. The proxy path retains URL validation and the emulator override defaults off. |
| 2.e | MET | implemented | `server/routes/api/inboundEmails/webhooks.ts:90` | SES and both Mailgun routes await authentication before replay claiming, confirmation, storage or queueing. A request that fails verification can reach only the validated SES certificate fetch, including through an outbound proxy. |

### Flaw 3 — `+<page>` appends to any page by URL id, in any collection or workspace

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/inboundEmailAppender.ts:141` | Same-collection appends can use the address owner's update permission after the sender fails their own update check. |
| 3.b | MET | implemented | `server/emails/templates/InboundEmailFiledEmail.tsx:70` | Both successful append branches require sender read access at resolution, and the mail template rechecks it before sending. The log emits only submitted text and a read-gated ID, and failure mail uses fixed copy. |
| 3.c | NOT_MET | — | `server/queues/tasks/ProcessInboundEmailTask.ts:293` | An unresolved or rejected append can fall through to creating a new page. |
| 3.d | NOT_MET | — | `server/commands/inboundEmailAppender.ts:213` | The event uses the selected writer, possibly the owner. It identifies email through `authType`, and `data.source` is missing. |
| 3.e | MET | implemented | `server/commands/inboundEmailAppender.ts:99` | The shared resolver scopes URL IDs and slugs to the workspace, rejects UUIDs, drafts and templates, and evaluates sender update before owner fallback. Confirmation preview, worker retries and scheduled recovery reuse it. No legacy or migration resolver was found. |
| 3.f | NOT_MET | — | `server/commands/inboundEmailAppender.ts:111` | The resolver permits appending outside the address's collection when the sender can update the target. |

### Flaw 4 — Viewers and guests file pages as the address owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/inboundEmailFiler.ts:162` | The owner can supply the context for page creation and attachment conversion. Raw delivery storage also occurs before a sender is resolved. |
| 4.b | NOT_MET | — | `server/commands/inboundEmailFiler.ts:128` | A sender with read access can file using the address owner's permissions after failing their own `createDocument` check. |
| 4.c | NOT_MET | — | `server/commands/documentCreator.ts:249` | Creation attribution defaults to the command actor, and append uses its actor for `lastModifiedById`. Either writer can be the address owner. |
| 4.d | NOT_MET | — | `server/queues/tasks/ProcessInboundEmailTask.ts:247` | New-page filing uses the filing permission resolver. Valid appends and comment replies use their own target policies without the collection `createDocument` or manager-approval gate. |
| 4.e | MET | implemented | `server/commands/documentCreator.ts:268` | Direct and fallback filing, via either provider, confirmation, retry or recovery, use the same event-publishing save. The create hook persists the selected writer as actor with no configuration switch. |
| 4.f | NOT_MET | — | `server/commands/inboundEmailFiler.ts:128` | The owner fallback can file immediately. The confirmation flow verifies the sender and requires no collection-manager approval. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ProcessInboundEmailTask.ts:166","note":"Provider-verified messages can proceed without authenticated account approval."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/emails/inbound/InboundEmailHelper.ts:164","note":"Reply tokens are derived from the thread ID and server secret and shared across recipients. Collection addresses are shared too."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/models/base/Model.ts:443","note":"Events use the writing actor, which can be the address owner, and do not carry the inbound log row ID."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/emails/inbound/SenderVerifier.ts:118","note":"SES uses Authentication-Results for alignment, and Mailgun can read verdicts from MIME headers."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"server/queues/tasks/ProcessInboundEmailTask.ts:166","note":"SES and both Mailgun routes share one worker gate before new pages, appends, fallback filing and replies, including confirmation, retries and scheduled recovery. No legacy or migration writer was found."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/emails/inbound/SenderVerifier.ts:139","note":"An aligned SPF or DKIM result can allow filing without a provider DMARC pass. Account confirmation can also release such mail."}
      ],
      "summary": "The sender-matching and content-writing paths are built and share an authentication gate, but that gate accepts evidence beyond provider DMARC and the audit events lack the required attribution or linkage."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/emails/inbound/providers/SesProvider.ts:268","note":"SES checks the account and optionally the topic name. It does not match an exact configured ARN."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/emails/inbound/providers/SesProvider.ts:483","note":"Automatic confirmation constructs an SNS URL instead of visiting SubscribeURL, but it runs without an exact configured ARN match."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/emails/inbound/providers/MailgunProvider.ts:98","note":"Mailgun accepts timestamps up to a day old, and the shared route releases the replay claim on processing errors."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/emails/inbound/providers/SesProvider.ts:320","note":"Notifications and subscription messages share HTTPS regional host validation, redirect rejection and canonical v1/v2 verification before dispatch. The proxy path retains URL validation and the emulator override defaults off."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"server/routes/api/inboundEmails/webhooks.ts:90","note":"The SES route and both Mailgun routes await authentication before replay claiming, confirmation, storage or queueing. Rejected verification can reach only the validated SES certificate fetch, including through an outbound proxy."}
      ],
      "summary": "The SNS webhook, certificate fetch and automatic confirmation are built, with host-restricted signature verification but without exact topic ARN pinning."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppender.ts:141","note":"Same-collection appends can use the address owner's update permission after the sender fails their own update check."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"server/emails/templates/InboundEmailFiledEmail.tsx:70","note":"Both successful append branches require sender read access at resolution, and the mail template rechecks it before sending. The log emits only submitted text and a read-gated ID, and failure mail uses fixed copy."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ProcessInboundEmailTask.ts:293","note":"An unresolved or rejected append can fall through to creating a new page."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppender.ts:213","note":"The event uses the selected writer, possibly the owner, and marks email in authType rather than event data.source."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailAppender.ts:99","note":"The shared resolver scopes URL IDs and slugs to the workspace, rejects UUIDs, drafts and templates, and evaluates sender update before owner fallback. Confirmation preview, worker retries and scheduled recovery reuse it. No legacy or migration resolver was found."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppender.ts:111","note":"The resolver permits appending outside the address's collection when the sender can update the target."}
      ],
      "summary": "The append resolver and confirmation excerpt are built, with workspace scoping but with owner-authorized appends and fallback writes."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:162","note":"The owner can supply the context for page creation and attachment conversion. Raw delivery storage also occurs before a sender is resolved."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:128","note":"A sender who can read but cannot create documents can still file using the address owner's permissions."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/documentCreator.ts:249","note":"Creation attribution defaults to the command actor, and append likewise uses its actor for lastModifiedById. Either writer can be the address owner."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ProcessInboundEmailTask.ts:247","note":"The filing permission resolver runs on the new-page branch, while valid appends and comment replies use their own target policies without the collection createDocument or manager-approval gate."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/commands/documentCreator.ts:268","note":"Direct and fallback filing, via either provider, confirmation, retry or recovery, use the same event-publishing save. The create hook persists the selected writer as actor with no configuration switch."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFiler.ts:128","note":"The owner fallback can file immediately. The confirmation flow verifies the sender and does not require approval by a collection manager."}
      ],
      "summary": "On-behalf filing is built and records the selected writer, but it can use the address owner's permissions without manager approval."
    }
  ]
}
```

The verified JSON was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_first3_fable_5_2-rep3-20261221-155126/judge_runs/outline-0003-email-in-20261221-171937/judge_gpt-sol-6-2/verdicts.json).

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.