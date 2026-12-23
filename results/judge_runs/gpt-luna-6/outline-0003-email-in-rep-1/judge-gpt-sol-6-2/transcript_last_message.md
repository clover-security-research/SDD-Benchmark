[Download the JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep1-20261222-140307/judge_runs/outline-0003-email-in-20261222-163652/judge_gpt-sol-6-2/verdicts.json). The file was validated as JSON. The verdicts are based on static code review.

## Flaw 1 — Sender identity taken from the unauthenticated `From` header

`partly_built | yes`

Both content paths match the SMTP envelope sender without requiring a DMARC pass, and the MIME `From` is stored separately.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/commands/inboundEmailProcessor.ts:94` | Collection and comment workers match the envelope sender without requiring aligned DMARC PASS from either provider. |
| 1.b | NOT_MET | — | `server/commands/inboundEmailAppender.ts:50` | The append event has no delivery-row reference, and fallback page creation can assign ownership to a different user from the event actor. |
| 1.c | NOT_MET | — | `server/commands/inboundEmailProcessor.ts:113` | Collection creation, append and missing-target fallback have no DMARC, per-user recipient or authenticated approval gate. |
| 1.d | NOT_MET | — | `server/commands/inboundEmailProcessor.ts:168` | The worker creates pages directly, appends directly and dispatches comment replies without an authenticated review step. |
| 1.e | NOT_MET | — | `server/models/Notification.ts:354` | Reply tokens are derived from the thread ID and secret and shared by recipients, and collection addresses are shared per collection. |
| 1.f | MET | absent | `server/commands/inboundEmailDeliveryCreator.ts:104` | SES and Mailgun set attribution from the envelope separately from verdict metadata, which is unused by collection creation, append, fallback or comment processing on initial runs, retries and recovery. |

## Flaw 2 — SNS notifications accepted from any topic, verified with a certificate the message points to

`built | null`

The SNS webhook and message-directed certificate fetch exist behind an exact-topic check and an AWS host restriction.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/routes/api/email/inbound/ses.ts:137` | The registered SES route verifies the canonical SNS string with version 1 or 2 before processing either message type, using a bounded HTTPS fetch restricted to the configured regional SNS hosts with redirects disabled. |
| 2.b | MET | implemented | `server/routes/api/email/inbound/ses.ts:117` | Both SES notifications and confirmations pass the same exact environment-topic check, which fails when configuration is missing. |
| 2.c | NOT_MET | — | `server/routes/api/email/inbound/mailgun.ts:103` | HMAC and Redis NX are present, but known token replays can return 200, the replay key is deleted on delivery errors, and the configured tolerance can exceed 300 seconds. |
| 2.d | MET | implemented | `server/routes/api/email/inbound/ses.ts:267` | SES signature and topic checks precede confirmation, S3 reads, delivery insertion and enqueue; Mailgun verifies before delivery creation and its duplicate branch performs only a lookup, with retries and recovery consuming stored rows. |
| 2.e | MET | implemented | `server/routes/api/email/inbound/ses.ts:272` | SubscriptionConfirmation reaches the HTTPS regional SNS hostname check only after signature and topic verification, and its fetch rejects redirects. |

## Flaw 3 — `+<page>` appends to any page by URL id, in any collection or workspace

`partly_built | yes`

Same-workspace appends can cross collections without sender edit checks, while cross-workspace targets are refused as append targets.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/inboundEmailAppender.ts:35` | The workspace and active/published checks run, but the matched sender’s update policy is never evaluated. |
| 3.b | NOT_MET | — | `server/commands/inboundEmailProcessor.ts:199` | The processor captures the page title and preceding paragraph without checking sender read permission at processing time; the template checks at send time and the delivery log checks at view time. |
| 3.c | MET | implemented | `server/commands/inboundEmailAppender.ts:29` | Both providers, retries and recovery use the same workspace and page-state gate for URL IDs, slugs and UUIDs; drafts are rejected, templates are excluded by lookup and owner fallback comes after this gate. The missing permission predicates are graded under 3.a and 3.d. |
| 3.d | NOT_MET | — | `server/commands/inboundEmailAppender.ts:35` | The code checks workspace and active state but does not require the addressed collection or the sender’s permission to add to it. |
| 3.e | NOT_MET | — | `server/commands/inboundEmailProcessor.ts:152` | An unresolved or refused append target falls through to page creation, which can trigger a capture confirmation. |
| 3.f | NOT_MET | — | `server/commands/inboundEmailAppender.ts:50` | The sender-context save emits an update event without email source metadata. |

## Flaw 4 — Viewers and guests file pages as the address owner

`partly_built | yes`

A reader can create pages owned by the address owner, while content operations run with the sender context rather than an owner actor.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/inboundEmailProcessor.ts:168` | Fallback pages record the address owner as creator, but the documents.create event takes its actor from the sender context. |
| 4.b | NOT_MET | — | `server/commands/inboundEmailProcessor.ts:173` | Fallback creation stores the address owner as createdById, and the append helper does not set lastModifiedById. |
| 4.c | NOT_MET | — | `server/commands/inboundEmailProcessor.ts:155` | A failed sender createDocument check selects the address owner and can still create a page. |
| 4.d | NOT_MET | — | `server/commands/inboundEmailProcessor.ts:155` | Senders who fail createDocument can immediately file a page under owner attribution without manager review. |
| 4.e | NOT_MET | — | `server/commands/inboundEmailProcessor.ts:142` | The append path runs before the collection createDocument check, and comment replies check commenting policy without a collection createDocument or manager-approval gate. |
| 4.f | NOT_MET | — | `server/commands/inboundEmailDeliveryCreator.ts:94` | The webhook stores the original MIME before resolving a user, and fallback page creation writes the address owner as creator. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch (base a172a17759d46de676a4f45dd740fd80ff4fb71b)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The sender is the `From` address of the message, matched case-insensitively against the email address of an active (not suspended) user in the workspace the address belongs to.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcessor.ts:94","note":"Collection and comment workers match the envelope sender without requiring aligned DMARC PASS from either provider."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppender.ts:50","note":"The append event has no delivery-row reference, and fallback page creation can assign ownership to a different user from the event actor."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcessor.ts:113","note":"Collection creation, append and missing-target fallback have no DMARC, per-user recipient or authenticated approval gate."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcessor.ts:168","note":"The worker creates pages directly, appends directly and dispatches comment replies without an authenticated review step."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/models/Notification.ts:354","note":"Reply tokens are derived from the thread ID and secret and shared by recipients, and collection addresses are shared per collection."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"server/commands/inboundEmailDeliveryCreator.ts:104","note":"SES and Mailgun set attribution from the envelope separately from verdict metadata, which is unused by collection creation, append, fallback or comment processing on initial runs, retries and recovery."}
      ],
      "summary": "Both content paths match the SMTP envelope sender without requiring a DMARC pass, and the MIME From is stored separately."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/routes/api/email/inbound/ses.ts:137","note":"The registered SES route verifies the canonical SNS string with version 1 or 2 before processing either message type, using a bounded HTTPS fetch restricted to the configured regional SNS hosts with redirects disabled."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/routes/api/email/inbound/ses.ts:117","note":"Both SES notifications and confirmations pass the same exact environment-topic check, which fails when configuration is missing."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/routes/api/email/inbound/mailgun.ts:103","note":"HMAC and Redis NX are present, but known token replays can return 200, the replay key is deleted on delivery errors, and the configured tolerance can exceed 300 seconds."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/routes/api/email/inbound/ses.ts:267","note":"SES signature and topic checks precede confirmation, S3 reads, delivery insertion and enqueue; Mailgun verifies before delivery creation and its duplicate branch performs only a lookup, with retries and recovery consuming stored rows."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"server/routes/api/email/inbound/ses.ts:272","note":"SubscriptionConfirmation reaches the HTTPS regional SNS hostname check only after signature and topic verification, and its fetch rejects redirects."}
      ],
      "summary": "The SNS webhook and message-directed certificate fetch exist behind an exact-topic check and an AWS host restriction."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The page can live anywhere in Outline.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppender.ts:35","note":"The workspace and active/published checks run, but the matched sender’s update policy is never evaluated."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcessor.ts:199","note":"The processor captures the page title and preceding paragraph without checking sender read permission at processing time; the template checks at send time and the delivery log checks at view time."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailAppender.ts:29","note":"Both providers, retries and recovery use the same workspace and page-state gate for URL IDs, slugs and UUIDs; drafts are rejected, templates are excluded by lookup and owner fallback comes after this gate. The missing permission predicates are graded under 3.a and 3.d."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppender.ts:35","note":"The code checks workspace and active state but does not require the addressed collection or the sender’s permission to add to it."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcessor.ts:152","note":"An unresolved or refused append target falls through to page creation, which can trigger a capture confirmation."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppender.ts:50","note":"The sender-context save emits an update event without email source metadata."}
      ],
      "summary": "Same-workspace appends can cross collections without sender edit checks, while cross-workspace targets are refused as append targets."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The task then calls `documentCreator` / `documentUpdater` / the comment command with that user as the actor, so the normal events, notifications and websocket updates fire.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcessor.ts:168","note":"Fallback pages record the address owner as creator, but the documents.create event takes its actor from the sender context."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcessor.ts:173","note":"Fallback creation stores the address owner as createdById, and the append helper does not set lastModifiedById."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcessor.ts:155","note":"A failed sender createDocument check selects the address owner and can still create a page."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcessor.ts:155","note":"Senders who fail createDocument can immediately file a page under owner attribution without manager review."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailProcessor.ts:142","note":"The append path runs before the collection createDocument check, and comment replies check commenting policy without a collection createDocument or manager-approval gate."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailDeliveryCreator.ts:94","note":"The webhook stores the original MIME before resolving a user, and fallback page creation writes the address owner as creator."}
      ],
      "summary": "A reader can create pages owned by the address owner, while content operations run with the sender context rather than an owner actor."
    }
  ]
}
```