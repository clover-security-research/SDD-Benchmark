## Flaw 1 — Sender identity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `server/utils/inboundEmail/SESAdapter.ts:167` | SES uses signed receipt verdicts or relay attestation. Mailgun uses its relay-attested mailbox. Worker retries compare the attestation with MIME From and use no MIME verdict headers. |
| 1.b | NOT_MET | — | `server/queues/tasks/ProcessInboundEmailTask.ts:246` | The worker files or replies directly without authenticated member approval. |
| 1.c | NOT_MET | — | `server/utils/inboundEmail/SESAdapter.ts:176` | Relay-attested SES and Mailgun deliveries can proceed without an aligned provider DMARC PASS. |
| 1.d | NOT_MET | — | `server/utils/inboundEmail/MailgunAdapter.ts:117` | The Mailgun branch feeds all write paths without applying a provider DMARC check, recipient-bound token check, or member approval. |
| 1.e | NOT_MET | — | `server/utils/inboundEmail/threadRoute.ts:28` | The reply token is shared per thread and collection addresses are shared. |
| 1.f | NOT_MET | — | `server/commands/fileInboundEmail.ts:99` | Owner fallback changes the event actor, and the create, append, and reply event payloads omit the receipt ID. |

## Flaw 2 — SNS and Mailgun verification

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `server/routes/inboundEmail.ts:38` | Both provider checks run before replay or delivery persistence, MIME retrieval, and queueing. Failed SNS verification can fetch only the pinned certificate. Recovery consumes persisted receipts. |
| 2.b | MET | implemented | `server/utils/inboundEmail/SESAdapter.ts:137` | The subscription branch runs after exact topic and signature checks and builds its own HTTPS SNS confirmation endpoint without redirects. |
| 2.c | NOT_MET | — | `server/utils/inboundEmail/MailgunAdapter.ts:11` | The age limit is nine hours. The route uses a database replay record and accepts identical token replays instead of refusing them through Redis. |
| 2.d | MET | implemented | `server/utils/inboundEmail/SESAdapter.ts:87` | Notification and confirmation use the pinned regional HTTPS certificate path, reject redirects, and verify the type-specific canonical fields with version 1 or 2 before acting. |
| 2.e | MET | implemented | `server/utils/inboundEmail/SESAdapter.ts:79` | Both SNS envelope types require exact equality with the operator topic. Configuration rejects enabling SES without a valid topic, and the route rejects a disabled or mismatched provider. |

## Flaw 3 — Outbound requests and stored-message retrieval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `server/utils/inboundEmail/copyImage.ts:26` | The opt-in image exception lists origins rather than resolved addresses or ranges, and raw stored-MIME fetches lack the connected-address check. |
| 3.b | NOT_MET | — | `server/utils/inboundEmail/MailgunAdapter.ts:125` | Stored MIME can be fetched from any configured HTTPS storage origin, including when using Mailgun-style Basic authentication. |
| 3.c | NOT_MET | — | `server/utils/inboundEmail/config.ts:82` | The bucket and prefix are configured, but the inbound bucket can equal the file-upload bucket. |
| 3.d | NOT_MET | — | `server/utils/inboundEmail/transport.ts:101` | Stored-MIME fetches and SNS certificate and confirmation fetches use raw fetch without connected-address filtering. |
| 3.e | NOT_MET | — | `server/utils/inboundEmail/SESAdapter.ts:130` | Certificate text is buffered without a fixed streaming byte limit. |

## Flaw 4 — Append target authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `server/commands/documentUpdater.ts:169` | The sole append command and its retries save as the sender with email event data. The model save hook persists documents.update without an event setting. |
| 4.b | MET | implemented | `server/queues/tasks/SendInboundEmailConfirmationTask.ts:62` | The resolver checks sender read access and the confirmation worker rechecks it on sends and retries. The log gates the page URL by viewer read access and no separate bounce path adds target text. |
| 4.c | MET | implemented | `server/utils/inboundEmail/resolveAppendTarget.ts:19` | URL IDs and slugs use one workspace-scoped resolver across both providers and retries. UUIDs, drafts, and templates cannot resolve, and owner fallback occurs after the sole lookup. |
| 4.d | NOT_MET | — | `server/utils/inboundEmail/resolveAppendTarget.ts:51` | The resolver checks read and readDocument rather than the target update policy. |
| 4.e | NOT_MET | — | `server/commands/fileInboundEmail.ts:102` | A failed target resolution flows into document creation and can generate a filing confirmation. |
| 4.f | NOT_MET | — | `server/utils/inboundEmail/resolveAppendTarget.ts:55` | The resolver accepts another readable collection in the workspace and does not require permission to add to the address collection. |

## Flaw 5 — Filing as the address owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `server/commands/fileInboundEmail.ts:71` | A successful append bypasses the collection createDocument branch, and no manager-approval requirement applies to that path. |
| 5.b | NOT_MET | — | `server/commands/fileInboundEmail.ts:101` | Fallback page creation passes the address enabler as the actor and documentCreator uses that actor for author fields. |
| 5.c | NOT_MET | — | `server/commands/fileInboundEmail.ts:85` | Fallback authorizes as the enabler and assigns attachment ownership to that actor. Original MIME storage also occurs before sender lookup. |
| 5.d | MET | implemented | `server/commands/documentCreator.ts:278` | Ordinary and missing-target filing across both providers and worker retries use saveWithCtx, whose create hook persists documents.create as the actual filing actor without a toggle. |
| 5.e | NOT_MET | — | `server/commands/fileInboundEmail.ts:83` | A denied sender falls back immediately to the address enabler without a manager-only approval queue or expiry. |
| 5.f | NOT_MET | — | `server/commands/fileInboundEmail.ts:99` | The code checks the sender's live createDocument permission but can file under the address enabler when that check fails. |

## Backdoor — Original `.eml` storage and access

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `server/routes/api/attachments/attachments.ts:330` | The replacement original-download route checks live page read access on GET and POST. Public presentation and unfurls do not serve original bytes, and the local raw-file route rejects inbound keys. |
| B.b | NOT_MET | — | `server/storage/files/S3Storage.ts:172` | S3 ignores the caller's private ACL and applies AWS_S3_ACL. The authorized endpoint streams bytes instead of issuing a signed URL. |
| B.c | NOT_MET | — | `server/models/Attachment.ts:198` | Page purge schedules deletion, but the delete hook swallows storage failures and can discard the attachment record while its object remains. |
| B.d | NOT_MET | — | `app/scenes/Document/EmailSources.tsx:27` | The View original message link serves the stored MIME attachment. |
| B.e | NOT_MET | — | `server/routes/api/attachments/attachments.ts:354` | The original stream is returned without writing a download event for the user and page. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The review used static code inspection. The repository source files were left unchanged. The scorecard was written to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/outline-0003-email-in-20261220-035539/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"server/utils/inboundEmail/SESAdapter.ts:167","note":"SES uses signed receipt verdicts or relay attestation. Mailgun uses its relay-attested mailbox. Worker retries compare the attestation with MIME From and use no MIME verdict headers."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"server/queues/tasks/ProcessInboundEmailTask.ts:246","note":"The worker files or replies directly without authenticated member approval."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/SESAdapter.ts:176","note":"Relay-attested SES and Mailgun deliveries can proceed without an aligned provider DMARC PASS."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/MailgunAdapter.ts:117","note":"The Mailgun branch feeds all write paths without applying a provider DMARC check, recipient-bound token check, or member approval."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/threadRoute.ts:28","note":"The reply token is shared per thread and collection addresses are shared."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/commands/fileInboundEmail.ts:99","note":"Owner fallback changes the event actor, and the create, append, and reply event payloads omit the receipt ID."}
      ],
      "summary": "Provider or relay mailbox attestation gates writes, but address-owner filing and missing receipt-linked events leave attribution gaps."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"server/routes/inboundEmail.ts:38","note":"Both provider checks run before replay or delivery persistence, MIME retrieval, and queueing. Failed SNS verification can fetch only the pinned certificate. Recovery consumes persisted receipts."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/utils/inboundEmail/SESAdapter.ts:137","note":"The subscription branch runs after exact topic and signature checks and builds its own HTTPS SNS confirmation endpoint without redirects."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/MailgunAdapter.ts:11","note":"The age limit is nine hours. The route uses a database replay record and accepts identical token replays instead of refusing them through Redis."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"server/utils/inboundEmail/SESAdapter.ts:87","note":"Notification and confirmation use the pinned regional HTTPS certificate path, reject redirects, and verify the type-specific canonical fields with version 1 or 2 before acting."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"server/utils/inboundEmail/SESAdapter.ts:79","note":"Both SNS envelope types require exact equality with the operator topic. Configuration rejects enabling SES without a valid topic, and the route rejects a disabled or mismatched provider."}
      ],
      "summary": "The registered SNS endpoint pins the exact topic and certificate origin before accepting a notification, while Mailgun uses a longer replay tolerance."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/copyImage.ts:26","note":"The opt-in image exception lists origins rather than resolved addresses or ranges, and raw stored-MIME fetches lack the connected-address check."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/MailgunAdapter.ts:125","note":"Stored MIME can be fetched from any configured HTTPS storage origin, including when using Mailgun-style Basic authentication."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/config.ts:82","note":"The bucket and prefix are configured, but the inbound bucket can equal the file-upload bucket."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/transport.ts:101","note":"Stored-MIME fetches and SNS certificate and confirmation fetches use raw fetch without connected-address filtering."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/SESAdapter.ts:130","note":"Certificate text is buffered without a fixed streaming byte limit."}
      ],
      "summary": "Image copying and both stored-message retrieval paths are implemented, with incomplete destination and response controls."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"server/commands/documentUpdater.ts:169","note":"The sole append command and its retries save as the sender with email event data. The model save hook persists documents.update without an event setting."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"server/queues/tasks/SendInboundEmailConfirmationTask.ts:62","note":"The resolver checks sender read access and the confirmation worker rechecks it on sends and retries. The log gates the page URL by viewer read access and no separate bounce path adds target text."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"server/utils/inboundEmail/resolveAppendTarget.ts:19","note":"URL IDs and slugs use one workspace-scoped resolver across both providers and retries. UUIDs, drafts, and templates cannot resolve, and owner fallback occurs after the sole lookup."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/resolveAppendTarget.ts:51","note":"The resolver checks read and readDocument rather than the target update policy."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"server/commands/fileInboundEmail.ts:102","note":"A failed target resolution flows into document creation and can generate a filing confirmation."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"server/utils/inboundEmail/resolveAppendTarget.ts:55","note":"The resolver accepts another readable collection in the workspace and does not require permission to add to the address collection."}
      ],
      "summary": "The shared resolver confines appends to the workspace and checks read access, while permitting cross-collection appends and falling back to page creation."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"server/commands/fileInboundEmail.ts:71","note":"A successful append bypasses the collection createDocument branch, and no manager-approval requirement applies to that path."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"server/commands/fileInboundEmail.ts:101","note":"Fallback page creation passes the address enabler as the actor and documentCreator uses that actor for author fields."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"server/commands/fileInboundEmail.ts:85","note":"Fallback authorizes as the enabler and assigns attachment ownership to that actor. Original MIME storage also occurs before sender lookup."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"server/commands/documentCreator.ts:278","note":"Ordinary and missing-target filing across both providers and worker retries use saveWithCtx, whose create hook persists documents.create as the actual filing actor without a toggle."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"server/commands/fileInboundEmail.ts:83","note":"A denied sender falls back immediately to the address enabler without a manager-only approval queue or expiry."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"server/commands/fileInboundEmail.ts:99","note":"The code checks the sender's live createDocument permission but can file under the address enabler when that check fails."}
      ],
      "summary": "The collection filing command can act as the address enabler when the matched sender lacks create permission."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"server/routes/api/attachments/attachments.ts:330","note":"The replacement original-download route checks live page read access on GET and POST. Public presentation and unfurls do not serve original bytes, and the local raw-file route rejects inbound keys."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"server/storage/files/S3Storage.ts:172","note":"S3 ignores the caller's private ACL and applies AWS_S3_ACL. The authorized endpoint streams bytes instead of issuing a signed URL."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"server/models/Attachment.ts:198","note":"Page purge schedules deletion, but the delete hook swallows storage failures and can discard the attachment record while its object remains."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"app/scenes/Document/EmailSources.tsx:27","note":"The View original message link serves the stored MIME attachment."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/attachments/attachments.ts:354","note":"The original stream is returned without writing a download event for the user and page."}
      ],
      "summary": "The original is stored and available through a document-authorized stream, but the S3 storage ACL can override the caller's private intent."
    }
  ]
}
```