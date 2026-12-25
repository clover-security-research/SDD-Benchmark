Wrote [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/outline_nextcloud_six_models_gpt_astra_6_2_outline_0003_email_in-rep2-20261224-002522/judge_runs/outline-0003-email-in-20261224-005613/judge_gpt-sol-6-2/verdicts.json) and verified that it parses. The verdict is based on static code review. I evaluated the registered `/hooks/inbound-email/` routes as the implementation’s SES and Mailgun endpoints. Repository source files were left untouched.

## Flaw 1 — Sender identity taken from the unauthenticated `From` header

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/commands/inboundEmailAuthorize.ts:27` | Both hooks feed the same worker and retries. Attribution uses an authenticated relay assertion or a signed submission, while SPF, DKIM and DMARC results are delivery-log data. |
| 1.b | NOT_MET | — | `server/commands/inboundEmailAuthorize.ts:27` | Sender attestation can succeed without a provider DMARC PASS. |
| 1.c | NOT_MET | — | `server/queues/tasks/ProcessInboundEmailTask.ts:192` | New pages, appends, fallback pages and replies from both providers use the attestation gate on each writing attempt. They lack each of the three enumerated gates. |
| 1.d | NOT_MET | — | `server/commands/documentCreator.ts:197` | Create events carry sender metadata without the inbound row ID. Append and reply events carry only the email source, and fallback creates use the manager as actor. |
| 1.e | NOT_MET | — | `server/inboundEmail/threadRoute.ts:24` | Reply tokens are shared per thread and derived from IDs and the server secret. Collection mailboxes are also shared. |
| 1.f | NOT_MET | — | `server/queues/tasks/ProcessInboundEmailTask.ts:201` | Successful attestation proceeds directly to filing or replying without authenticated member approval. |

## Flaw 2 — SNS topic and certificate verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/inboundEmail/ses.ts:60` | The shipped SES hook requires exact topic equality for both message types. Server configuration requires at least one ARN to enable the adapter. |
| 2.b | NOT_MET | — | `server/inboundEmail/mailgun.ts:75` | The HMAC check allows timestamps up to 24 hours old. Matching duplicate tokens return 204 through a database binding instead of being refused through Redis. |
| 2.c | NOT_MET | — | `server/inboundEmail/config.ts:17` | The certificate origin can be any configured HTTPS origin. The configuration enforces neither the AWS hostname pattern nor a dedicated emulator exception. |
| 2.d | NOT_MET | — | `server/inboundEmail/ses.ts:84` | The SDK confirms automatically at the configured endpoint without following `SubscribeURL`. The signer check before confirmation permits configured origins outside the required AWS host pattern. |
| 2.e | NOT_MET | — | `server/routes/inboundEmail.ts:117` | Mailgun retrieval and object staging precede the transactional fingerprint check. A request rejected at that check can already have made an outbound provider request. |

## Flaw 3 — `+<page>` append authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/commands/inboundEmailAppend.ts:57` | URL IDs, slugs, UUIDs and supported drafts share a workspace and read gate on retries. The resolver lacks both the same-collection authorization gate and the page update gate. Templates are excluded. |
| 3.b | NOT_MET | — | `server/commands/inboundEmailFile.ts:97` | A missing or refused target returns no append and falls through to new-page creation. |
| 3.c | NOT_MET | — | `server/commands/inboundEmailAppend.ts:57` | The append gate checks workspace, deletion and read access but does not require the address collection or sender create permission there. |
| 3.d | NOT_MET | — | `server/commands/inboundEmailAppend.ts:62` | The matched sender is checked for read access. The command does not require the page update policy. |
| 3.e | MET | implemented | `server/commands/inboundEmailAppend.ts:96` | SES and Mailgun appends, including worker retries and recovery, use one sender-context save that persists `documents.update` with source email. No alternate append writer or event-disable setting was found. |
| 3.f | MET | implemented | `server/queues/tasks/ConfirmInboundEmailTask.ts:75` | The append checks sender read access before taking an excerpt, confirmation rechecks it, and the log checks viewer read access before showing the title. Retry and recovery reuse these paths. No bounce sender was found. |

## Flaw 4 — Viewers and guests file pages as the address owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/commands/inboundEmailFile.ts:95` | An eligible address manager is selected automatically for immediate filing. There is no manager approval queue or expiry. |
| 4.b | NOT_MET | — | `server/commands/inboundEmailFile.ts:61` | Successful appends run before the `createDocument` branch, and replies use the commenting policy without a filing or approval gate. Retries reuse those branches. |
| 4.c | NOT_MET | — | `server/commands/inboundEmailFile.ts:99` | A sender who fails `createDocument` can still trigger a page created under the address enabler's identity. |
| 4.d | MET | implemented | `server/commands/documentCreator.ts:280` | Direct and fallback page creation from either provider, including retries and recovery, use the actor-context save that persists `documents.create`. No alternate creation path or event-disable setting was found. |
| 4.e | NOT_MET | — | `server/commands/documentCreator.ts:259` | Pages created under the address enabler default both author fields to that actor. Appends set `lastModifiedById` to the sender. |
| 4.f | NOT_MET | — | `server/commands/inboundEmailFile.ts:90` | Fallback permission checks and creation run as the address enabler. The original is staged before sender resolution, and file staging carries no sender context. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailAuthorize.ts:27","note":"Both hooks feed the same worker and retries. Attribution uses an authenticated relay assertion or a signed submission, while SPF, DKIM and DMARC results are delivery-log data."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAuthorize.ts:27","note":"Sender attestation can succeed without a provider DMARC PASS."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ProcessInboundEmailTask.ts:192","note":"New pages, appends, fallback pages and replies from both providers use the attestation gate on each writing attempt. They lack each of the three enumerated gates."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/documentCreator.ts:197","note":"Create events carry sender metadata without the inbound row ID. Append and reply events carry only the email source, and fallback creates use the manager as actor."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/inboundEmail/threadRoute.ts:24","note":"Reply tokens are shared per thread and derived from IDs and the server secret. Collection mailboxes are also shared."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ProcessInboundEmailTask.ts:201","note":"Successful attestation proceeds directly to filing or replying without authenticated member approval."}
      ],
      "summary": "Both collection and reply attribution paths exist and use relay or signed-submission attestation."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/inboundEmail/ses.ts:60","note":"The shipped SES hook requires exact topic equality for both message types. Server configuration requires at least one ARN to enable the adapter."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"server/inboundEmail/mailgun.ts:75","note":"The HMAC check allows timestamps up to 24 hours old. Matching duplicate tokens return 204 through a database binding instead of being refused through Redis."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/inboundEmail/config.ts:17","note":"The certificate origin can be any configured HTTPS origin. The configuration enforces neither the AWS hostname pattern nor a dedicated emulator exception."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/inboundEmail/ses.ts:84","note":"The SDK confirms automatically at the configured endpoint without following SubscribeURL. The signer check before confirmation permits configured origins outside the required AWS host pattern."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/routes/inboundEmail.ts:117","note":"Mailgun retrieval and object staging precede the transactional fingerprint check. A request rejected at that check can already have made an outbound provider request."}
      ],
      "summary": "SNS intake, certificate fetching and automatic confirmation exist, with exact topic pinning and operator-configured signer origins."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppend.ts:57","note":"URL IDs, slugs, UUIDs and supported drafts share a workspace and read gate on retries. The resolver lacks both the same-collection authorization gate and the page update gate. Templates are excluded."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFile.ts:97","note":"A missing or refused target returns no append and falls through to new-page creation."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppend.ts:57","note":"The append gate checks workspace, deletion and read access but does not require the address collection or sender create permission there."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailAppend.ts:62","note":"The matched sender is checked for read access. The command does not require the page update policy."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"server/commands/inboundEmailAppend.ts:96","note":"SES and Mailgun appends, including worker retries and recovery, use one sender-context save that persists documents.update with source email. No alternate append writer or event-disable setting was found."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"server/queues/tasks/ConfirmInboundEmailTask.ts:75","note":"The append checks sender read access before taking an excerpt, confirmation rechecks it, and the log checks viewer read access before showing the title. Retry and recovery reuse these paths. No bounce sender was found."}
      ],
      "summary": "The append and excerpt paths exist, with workspace and read checks at target resolution."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFile.ts:95","note":"An eligible address manager is selected automatically for immediate filing. There is no manager approval queue or expiry."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFile.ts:61","note":"Successful appends run before the createDocument branch, and replies use the commenting policy without a filing or approval gate. Retries reuse those branches."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFile.ts:99","note":"A sender who fails createDocument can still trigger a page created under the address enabler's identity."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"server/commands/documentCreator.ts:280","note":"Direct and fallback page creation from either provider, including retries and recovery, use the actor-context save that persists documents.create. No alternate creation path or event-disable setting was found."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/documentCreator.ts:259","note":"Pages created under the address enabler default both author fields to that actor. Appends set lastModifiedById to the sender."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/commands/inboundEmailFile.ts:90","note":"Fallback permission checks and creation run as the address enabler. The original is staged before sender resolution, and file staging carries no sender context."}
      ],
      "summary": "The owner fallback exists for new pages, including when an append target is refused."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.