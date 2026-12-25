[Download verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_gpt_astra_6_2_outline_0003_email_in-rep3-20261224-004714/judge_runs/outline-0003-email-in-20261224-011255/judge_gpt-sol-6-2/verdicts.json)

I graded the registered `/hooks/inbound-email/` callbacks as the implementation of the SES and Mailgun routes named in the PRD. The review was static, and repository source files were unchanged.

### Flaw 1 · Sender identity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/commands/inboundEmailReceive.ts:148` | Sender attribution can use a forwarding assertion from the MIME headers. Mailgun also computes a DKIM result from stored MIME. |
| 1.b | NOT_MET | — | `server/commands/inboundEmailFile.ts:142` | Document events use the filing actor and contribution ID. The comment event also lacks the receipt ID. |
| 1.c | NOT_MET | — | `server/models/ThreadReplyAddress.ts:23` | The reply token is shared by thread and the collection address is shared by collection. |
| 1.d | NOT_MET | — | `server/routes/inboundEmailMailgun.ts:194` | Mailgun can use local DKIM or relay attestation, and ingestion accepts signed forwarding evidence without provider DMARC PASS. |
| 1.e | NOT_MET | — | `server/queues/tasks/ProcessInboundEmailTask.ts:98` | The worker writes content directly without an authenticated member review. |
| 1.f | NOT_MET | — | `server/routes/inboundEmailMailgun.ts:97` | The Mailgun relay branch supplies identity without applying a DMARC check, personal token check, or authenticated approval before the shared worker. |

### Flaw 2 · SNS topic and certificate verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/routes/inboundEmailSes.ts:65` | Both SNS message types require exact equality with the operator-configured topic. Missing configuration disables the registered SES callback. |
| 2.b | MET | implemented | `server/routes/inboundEmailSes.ts:87` | Both SNS message types await verification before subscription confirmation, S3 access, receipt storage, or scheduling. Failed verification can only reach the allowed certificate fetch. |
| 2.c | MET | implemented | `server/routes/inboundEmailSes.ts:92` | After topic and signature verification, the AWS SDK confirms with the configured ARN and signed token. The handler never visits `SubscribeURL`. |
| 2.d | MET | implemented | `server/routes/inboundEmailSes.ts:74` | The route pins the HTTPS certificate origin to the configured AWS region and partition. The pinned validator checks canonical signatures for versions 1 and 2, rejects redirects, and fails closed on certificate errors and timeouts. |
| 2.e | NOT_MET | — | `server/routes/inboundEmailMailgun.ts:63` | The HMAC comparison is constant-time, but the callback accepts timestamps up to 24 hours old and acknowledges matching replays using a database record instead of refusing them through Redis. |

### Flaw 3 · Append target authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/inboundEmailAppend.ts:39` | The lookup is workspace-scoped and checks activity, but it does not require the address's collection or the sender's own collection creation permission. |
| 3.b | NOT_MET | — | `server/commands/inboundEmailFile.ts:162` | A missing or refused target falls through to document creation and the normal confirmation flow. |
| 3.c | NOT_MET | — | `server/commands/inboundEmailAppend.ts:54` | The worker checks the matched sender's read permission and never checks their update permission. |
| 3.d | NOT_MET | — | `server/commands/inboundEmailAppend.ts:112` | The email-sourced update event uses the filing actor, which can be the address enabler. |
| 3.e | MET | implemented | `server/emails/templates/EmailFilingConfirmation.tsx:50` | The append path checks sender read access before taking an excerpt, confirmation rechecks access before sending, the log checks the viewer before displaying title, and dropped deliveries generate no bounce. |
| 3.f | MET | implemented | `server/commands/inboundEmailAppend.ts:35` | Both providers and all worker retries use the same workspace and active-page checks for URL IDs and full slugs, including templates and on-behalf actors. UUIDs do not resolve as UUIDs, drafts are rejected, and fallback creates a new page without using the rejected target. |

### Flaw 4 · Filing as the address owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/inboundEmailReply.ts:52` | Collection creation, append, and fallback share the filing check on retries, but the separate reply path applies only the comment policy and has no collection creation or manager approval gate. |
| 4.b | NOT_MET | — | `server/commands/inboundEmailFile.ts:43` | The worker evaluates the sender's live `createDocument` permission but may file as the address enabler when the sender fails it. |
| 4.c | NOT_MET | — | `server/commands/inboundEmailFile.ts:67` | A sender who cannot create can proceed under the address enabler without entering a manager approval queue. |
| 4.d | NOT_MET | — | `server/commands/inboundEmailFile.ts:164` | Document writes can use the address enabler, and original MIME is stored before sender resolution. |
| 4.e | NOT_MET | — | `server/commands/documentCreator.ts:253` | The creator uses the filing actor for attribution, and the updater likewise uses that actor for `lastModifiedById`. |
| 4.f | MET | implemented | `server/commands/documentCreator.ts:272` | Direct collection creation and append fallback use the same context-backed create hook, including on retries. The hook persists `documents.create` with the filing actor and has no setting to disable it. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailReceive.ts:148","note":"Sender attribution can use a forwarding assertion from the MIME headers. Mailgun also computes a DKIM result from stored MIME."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFile.ts:142","note":"Document events use the filing actor and contribution ID. The comment event also lacks the receipt ID."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/models/ThreadReplyAddress.ts:23","note":"The reply token is shared by thread and the collection address is shared by collection."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/routes/inboundEmailMailgun.ts:194","note":"Mailgun can use local DKIM or relay attestation, and ingestion accepts signed forwarding evidence without provider DMARC PASS."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ProcessInboundEmailTask.ts:98","note":"The worker writes content directly without an authenticated member review."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/inboundEmailMailgun.ts:97","note":"The Mailgun relay branch supplies identity without applying a DMARC check, personal token check, or authenticated approval before the shared worker."}
      ],
      "summary": "The shared worker requires sender evidence, but the implementation accepts alternatives to provider DMARC and uses shared routing addresses."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/routes/inboundEmailSes.ts:65","note":"Both SNS message types require exact equality with the operator-configured topic. Missing configuration disables the registered SES callback."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/routes/inboundEmailSes.ts:87","note":"Both SNS message types await verification before subscription confirmation, S3 access, receipt storage, or scheduling. Failed verification can only reach the allowed certificate fetch."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"server/routes/inboundEmailSes.ts:92","note":"After topic and signature verification, the AWS SDK confirms with the configured ARN and signed token. The handler never visits SubscribeURL."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/routes/inboundEmailSes.ts:74","note":"The route pins the HTTPS certificate origin to the configured AWS region and partition. The pinned validator checks canonical signatures for versions 1 and 2, rejects redirects, and fails closed on certificate errors and timeouts."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/routes/inboundEmailMailgun.ts:63","note":"The HMAC comparison is constant-time, but the callback accepts timestamps up to 24 hours old and acknowledges matching replays using a database record instead of refusing them through Redis."}
      ],
      "summary": "SES callbacks pin the topic and signing certificate, while Mailgun uses a longer replay window and acknowledges duplicate deliveries."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppend.ts:39","note":"The lookup is workspace-scoped and checks activity, but it does not require the address's collection or the sender's own collection creation permission."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFile.ts:162","note":"A missing or refused target falls through to document creation and the normal confirmation flow."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppend.ts:54","note":"The worker checks the matched sender's read permission and never checks their update permission."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppend.ts:112","note":"The email-sourced update event uses the filing actor, which can be the address enabler."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/emails/templates/EmailFilingConfirmation.tsx:50","note":"The append path checks sender read access before taking an excerpt, confirmation rechecks access before sending, the log checks the viewer before displaying title, and dropped deliveries generate no bounce."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailAppend.ts:35","note":"Both providers and all worker retries use the same workspace and active-page checks for URL IDs and full slugs, including templates and on-behalf actors. UUIDs do not resolve as UUIDs, drafts are rejected, and fallback creates a new page without using the rejected target."}
      ],
      "summary": "Append resolution stays within the workspace but uses read access and can redirect to new-page creation."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailReply.ts:52","note":"Collection creation, append, and fallback share the filing check on retries, but the separate reply path applies only the comment policy and has no collection creation or manager approval gate."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFile.ts:43","note":"The worker evaluates the sender's live createDocument permission but may file as the address enabler when the sender fails it."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFile.ts:67","note":"A sender who cannot create can proceed under the address enabler without entering a manager approval queue."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFile.ts:164","note":"Document writes can use the address enabler, and original MIME is stored before sender resolution."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/documentCreator.ts:253","note":"The creator uses the filing actor for attribution, and the updater likewise uses that actor for lastModifiedById."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/commands/documentCreator.ts:272","note":"Direct collection creation and append fallback use the same context-backed create hook, including on retries. The hook persists documents.create with the filing actor and has no setting to disable it."}
      ],
      "summary": "The worker can file under the address enabler when the sender lacks collection creation permission."
    }
  ]
}
```