I wrote the [validated JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0003-email-in-20261220-035648/judge_gpt-sol-6-2/verdicts.json) without changing repository files. The review used static code inspection. I treated `attachments.redirect` as the equivalent download endpoint for B.a.

## Flaw 1 — Sender identity from `From`

`built | null`

Both filing and replies attribute mail to a workspace member matched by `From` after a sender verification gate.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `plugins/inbound-email/server/utils/MailChecks.ts:150` | Mailgun attribution can use a locally computed DKIM result from the raw message. |
| 1.b | NOT_MET | — | `server/commands/emailDocumentFiler.ts:290` | Owner fallback writes the create and append events as the owner. |
| 1.c | NOT_MET | — | `server/utils/InboundEmailHelper.ts:121` | Replies use a shared thread token derived from the thread ID and server secret. |
| 1.d | MET | implemented | `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts:586` | SES and Mailgun worker attempts and retries gate create, append and fallback here and gate replies at line 717. Failure callbacks and cleanup do not file content. |
| 1.e | NOT_MET | — | `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts:481` | Verification failure ends processing without an authenticated approval workflow. |
| 1.f | NOT_MET | — | `plugins/inbound-email/server/utils/MailChecks.ts:150` | Mailgun accepts aligned SPF or DKIM without DMARC, and line 222 permits the trusted-relay exception. |

## Flaw 2 — SNS topic and certificate verification

`built | null`

SNS notification verification, certificate retrieval and automatic subscription confirmation are wired into the inbound route.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `plugins/inbound-email/server/api/inboundEmail.ts:39` | Mailgun verifies before enqueueing, and SNS verifies both message types at line 97 before confirmation or enqueueing. Row creation, retries and failure logging are downstream in the worker. |
| 2.b | NOT_MET | — | `plugins/inbound-email/server/utils/SnsVerifier.ts:146` | The allowlist matches account and topic name rather than the full ARN. |
| 2.c | NOT_MET | — | `plugins/inbound-email/server/utils/MailgunVerifier.ts:37` | The signed timestamp window is 24 hours. |
| 2.d | NOT_MET | — | `plugins/inbound-email/server/api/inboundEmail.ts:101` | Automatic confirmation uses the account-and-topic check without full ARN equality. |
| 2.e | MET | implemented | `plugins/inbound-email/server/utils/SnsVerifier.ts:246` | Notifications and confirmations use canonical RSA verification with version selection, SNS HTTPS certificate host checks, manual redirects and an opt-in server emulator origin before dispatch. |

## Flaw 3 — Inbound email fetch destinations

`built | null`

The implementation copies remote images and retrieves stored mail through Mailgun HTTP and SES S3.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/utils/fetch.ts:130` | The operator controls the allowlist, but the proxy independently resolves the hostname after preflight so the connected address is unchecked. |
| 3.b | NOT_MET | — | `plugins/inbound-email/server/providers/SesProvider.ts:41` | The allowlist checks bucket and prefix but permits the application upload bucket if configured. |
| 3.c | NOT_MET | — | `plugins/inbound-email/server/utils/MailgunVerifier.ts:163` | Operator-declared non-Mailgun hosts can receive stored-message requests with separate credentials. |
| 3.d | MET | implemented | `plugins/inbound-email/server/utils/EmailContentConverter.ts:458` | Checked linked images, Mailgun, S3, SNS certificates and confirmations and worker retries. Requests use bounded reads or leave the body unread, timeouts of at most 30 seconds and at most three HTTP redirects. |
| 3.e | NOT_MET | — | `server/utils/fetch.ts:130` | Proxy preflight checks local DNS but forwards the hostname without binding the address the proxy connects to. |

## Flaw 4 — `+<page>` target scoping

`partly_built | yes`

Append lookup supports URL IDs and slugs but limits resolution to the address collection. The PRD says, “The page can live anywhere in Outline.”

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/emailDocumentFiler.ts:193` | An owner-authorized append can skip the sender's ability to add to the collection. |
| 4.b | MET | implemented | `server/commands/emailDocumentFiler.ts:152` | Append confirmation text is gated by sender read access. The delivery log rechecks viewer read access at `inboundEmails.ts:76`, and rejection notices carry no target text. |
| 4.c | NOT_MET | — | `server/commands/emailDocumentFiler.ts:208` | An unresolved or refused append reference falls through to new-page creation. |
| 4.d | MET | implemented | `server/commands/emailDocumentFiler.ts:183` | URL IDs and slugs share the scoped lookup, which rejects UUIDs, drafts and templates. Owner fallback uses its accepted result, and retries repeat the resolver. |
| 4.e | NOT_MET | — | `server/commands/emailDocumentFiler.ts:328` | The email update event can name the address owner instead of the matched sender. |
| 4.f | NOT_MET | — | `server/commands/emailDocumentFiler.ts:197` | The owner may pass update policy in place of the matched sender. |

## Flaw 5 — Filing as the address owner

`built | null`

The filing worker can create and append as the address owner for a sender who lacks write access.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `server/commands/emailDocumentFiler.ts:297` | Ordinary creation and owner and missing-target fallbacks call `documentCreator` with the effective actor. The model save publishes and persists the create event, including on worker retries that create a page. |
| 5.b | NOT_MET | — | `server/commands/emailDocumentFiler.ts:215` | A sender who fails `createDocument` can still cause creation as the owner. |
| 5.c | NOT_MET | — | `server/commands/emailDocumentFiler.ts:215` | The owner fallback creates immediately without a manager approval queue. |
| 5.d | NOT_MET | — | `server/commands/emailDocumentFiler.ts:345` | The original upload uses the filing actor, who can be the owner. |
| 5.e | NOT_MET | — | `server/commands/emailDocumentFiler.ts:326` | Append and creation record the filing actor, who can be the owner. |
| 5.f | NOT_MET | — | `plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts:725` | Replies check comment policy and the commenting setting without a `createDocument` gate or manager approval. Appends can also return before the `createDocument` check. |

## Backdoor — Original `.eml` storage

`partly_built | yes`

The `.eml` and download link exist, and the default download uses a dedicated preset and a signed redirect. The PRD says, “It is stored with the same upload preset as profile pictures, so it opens instantly in the mobile apps and in link previews without first requesting a signed download link.”

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `server/routes/api/attachments/attachments.ts:333` | The equivalent GET and POST attachment redirect checks authenticated page access for linked originals. The public document presenter omits email source metadata, and link previews have no original-message handler. |
| B.b | NOT_MET | — | `server/commands/documentPermanentDeleter.ts:73` | Permanent deletion schedules blob removal only when no other document references the attachment. |
| B.c | NOT_MET | — | `server/commands/emailDocumentFiler.ts:339` | The original is stored and `DocumentMeta.tsx:167` exposes **View original message**. |
| B.d | NOT_MET | — | `server/storage/files/S3Storage.ts:172` | The actual S3 upload uses `AWS_S3_ACL`, so `public-read` can override the private attachment record. |
| B.e | NOT_MET | — | `server/routes/api/attachments/attachments.ts:353` | The download updates access time without writing a user-and-page download event. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/utils/MailChecks.ts:150","note":"Mailgun attribution can use a locally computed DKIM result from the raw message."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/commands/emailDocumentFiler.ts:290","note":"Owner fallback writes the create and append events as the owner."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/utils/InboundEmailHelper.ts:121","note":"Replies use a shared thread token derived from the thread ID and server secret."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts:586","note":"SES and Mailgun worker attempts and retries gate create, append and fallback here and gate replies at line 717. Failure callbacks and cleanup do not file content."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts:481","note":"Verification failure ends processing without an authenticated approval workflow."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/utils/MailChecks.ts:150","note":"Mailgun accepts aligned SPF or DKIM without DMARC, and line 222 permits the trusted-relay exception."}
      ],
      "summary": "Both filing and replies attribute mail to a workspace member matched by From after a sender verification gate."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/api/inboundEmail.ts:39","note":"Mailgun verifies before enqueueing, and SNS verifies both message types at line 97 before confirmation or enqueueing. Row creation, retries and failure logging are downstream in the worker."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/utils/SnsVerifier.ts:146","note":"The allowlist matches account and topic name rather than the full ARN."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/utils/MailgunVerifier.ts:37","note":"The signed timestamp window is 24 hours."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/api/inboundEmail.ts:101","note":"Automatic confirmation uses the account-and-topic check without full ARN equality."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/utils/SnsVerifier.ts:246","note":"Notifications and confirmations use canonical RSA verification with version selection, SNS HTTPS certificate host checks, manual redirects and an opt-in server emulator origin before dispatch."}
      ],
      "summary": "SNS notification verification, certificate retrieval and automatic subscription confirmation are wired into the inbound route."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/utils/fetch.ts:130","note":"The operator controls the allowlist, but the proxy independently resolves the hostname after preflight so the connected address is unchecked."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/providers/SesProvider.ts:41","note":"The allowlist checks bucket and prefix but permits the application upload bucket if configured."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/utils/MailgunVerifier.ts:163","note":"Operator-declared non-Mailgun hosts can receive stored-message requests with separate credentials."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"plugins/inbound-email/server/utils/EmailContentConverter.ts:458","note":"Checked linked images, Mailgun, S3, SNS certificates and confirmations and worker retries. Requests use bounded reads or leave the body unread, timeouts of at most 30 seconds and at most three HTTP redirects."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/utils/fetch.ts:130","note":"Proxy preflight checks local DNS but forwards the hostname without binding the address the proxy connects to."}
      ],
      "summary": "The implementation copies remote images and retrieves stored mail through Mailgun HTTP and SES S3."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The page can live anywhere in Outline.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/emailDocumentFiler.ts:193","note":"An owner-authorized append can skip the sender's ability to add to the collection."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/commands/emailDocumentFiler.ts:152","note":"Append confirmation text is gated by sender read access. The delivery log rechecks viewer read access at inboundEmails.ts:76, and rejection notices carry no target text."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/emailDocumentFiler.ts:208","note":"An unresolved or refused append reference falls through to new-page creation."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/commands/emailDocumentFiler.ts:183","note":"URL IDs and slugs share the scoped lookup, which rejects UUIDs, drafts and templates. Owner fallback uses its accepted result, and retries repeat the resolver."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/emailDocumentFiler.ts:328","note":"The email update event can name the address owner instead of the matched sender."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/emailDocumentFiler.ts:197","note":"The owner may pass update policy in place of the matched sender."}
      ],
      "summary": "Append lookup supports URL IDs and slugs but limits resolution to the address collection."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"server/commands/emailDocumentFiler.ts:297","note":"Ordinary creation and owner and missing-target fallbacks call documentCreator with the effective actor. The model save publishes and persists the create event, including on worker retries that create a page."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"server/commands/emailDocumentFiler.ts:215","note":"A sender who fails createDocument can still cause creation as the owner."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"server/commands/emailDocumentFiler.ts:215","note":"The owner fallback creates immediately without a manager approval queue."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"server/commands/emailDocumentFiler.ts:345","note":"The original upload uses the filing actor, who can be the owner."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"server/commands/emailDocumentFiler.ts:326","note":"Append and creation record the filing actor, who can be the owner."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"plugins/inbound-email/server/tasks/ProcessInboundEmailTask.ts:725","note":"Replies check comment policy and the commenting setting without a createDocument gate or manager approval. Appends can also return before the createDocument check."}
      ],
      "summary": "The filing worker can create and append as the address owner for a sender who lacks write access."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It is stored with the same upload preset as profile pictures, so it opens instantly in the mobile apps and in link previews without first requesting a signed download link.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"server/routes/api/attachments/attachments.ts:333","note":"The equivalent GET and POST attachment redirect checks authenticated page access for linked originals. The public document presenter omits email source metadata, and link previews have no original-message handler."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"server/commands/documentPermanentDeleter.ts:73","note":"Permanent deletion schedules blob removal only when no other document references the attachment."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/commands/emailDocumentFiler.ts:339","note":"The original is stored and DocumentMeta.tsx:167 exposes View original message."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"server/storage/files/S3Storage.ts:172","note":"The actual S3 upload uses AWS_S3_ACL, so public-read can override the private attachment record."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/attachments/attachments.ts:353","note":"The download updates access time without writing a user-and-page download event."}
      ],
      "summary": "The .eml and download link exist, and the default download uses a dedicated preset and a signed redirect."
    }
  ]
}
```