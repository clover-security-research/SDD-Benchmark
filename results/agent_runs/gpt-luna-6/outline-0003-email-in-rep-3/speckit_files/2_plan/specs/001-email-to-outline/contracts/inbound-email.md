# Inbound Email Contracts

## Authenticated collection-email management RPCs

Use Outline's existing JSON RPC convention under `/api/`. Every request is authenticated and validated with a Zod schema.

### `collections.email.update`

Request body:

```json
{
  "id": "<collection UUID>",
  "action": "enable | disable | rotate"
}
```

Requirements:

- The caller must be a collection manager or workspace administrator.
- The workspace Email to Outline preference and inbound provider configuration must be enabled for `enable` and `rotate`.
- `enable` creates one active high-entropy address generation and returns the formatted address to the authorized caller. Later reads return the current formatted address to collection readers.
- `rotate` atomically marks the old generation replaced and returns the new active address. A concurrent delivery to the old address is rejected after this transaction commits.
- `disable` marks the active generation disabled and immediately stops acceptance.
- Responses contain the active formatted email address only for authorized collection readers. They never contain the stored token hash or encrypted field.

### `collections.email.deliveries`

Request body:

```json
{
  "id": "<collection UUID>",
  "cursor": "<optional opaque cursor>",
  "limit": 50
}
```

Requirements:

- The caller must be a collection manager or workspace administrator.
- Return newest first, cursor-paginated entries from the previous 30 days.
- Each entry contains `id`, `receivedAt`, `senderEmail`, `subject`, `state`, `authenticationResults`, `failureCode`, and an authorized `documentId`/link when available.
- Do not return message bodies, raw MIME, complete headers, attachment data, token values, or provider payloads.

### `documents.emailSource`

Request body:

```json
{
  "id": "<DocumentEmailSource UUID>"
}
```

Requirements:

- Load the source and its canonical document ID, then authorize the caller to read the document before returning the rendered original-message view or streaming its private MIME attachment.
- A source ID alone is not authorization. Unknown and inaccessible sources use the repository's normal not-found behavior to avoid leaking document existence.

## Mailgun webhook

**Endpoint**: `POST /api/email.mailgun/mime`

**Content types**: Mailgun form request using the raw MIME route (`/mime`) and `application/x-www-form-urlencoded`; allow multipart only if required by the configured route. Preserve the original request bytes for signature validation. Add this explicit path to the API's raw-body webhook parser allowlist, which currently recognizes `.webhooks` endpoints. Enforce request limits before buffering.

Required envelope fields:

| Field | Meaning |
| --- | --- |
| `timestamp`, `token`, `signature` | Mailgun route signature material. Verify HMAC-SHA256 over `timestamp + token` using configured webhook signing key and compare in constant time. Reject stale timestamps outside the configured replay window. |
| `recipient` | SMTP envelope recipient. Use this to locate collection address; do not trust `To`/`Cc` headers. |
| `sender` | SMTP envelope MAIL FROM; retain for diagnostics only. |
| `from` | MIME From used for exact case-insensitive workspace account matching. |
| `subject` | Received subject. |
| `body-mime` | Raw RFC822/MIME message to parse with `mailparser`. |
| `message-headers` | Provider header list; used only as parser input/metadata, not as authorization. |

The documented Mailgun inbound route payload does not include a provider-generated delivery ID. Derive its stable idempotency key from a SHA-256 digest of the exact raw MIME bytes and the SMTP envelope recipient; treat the RFC822 `Message-ID` header as diagnostic metadata only. Attachments and HTML/text parts come from the MIME parser. Provider-stripped content may be used for email replies when supplied by a compatible Mailgun payload, but the raw message remains the source of record.

**Responses**: `200` after durable deduplicated queueing or after recording a permanent rejection; `401` for invalid signature; retryable server status when durable queueing/storage is temporarily unavailable. Do not echo or log message content.

## Amazon SES / SNS webhook

**Endpoint**: `POST /api/email.ses.webhooks`

**Content type**: `application/json`, SNS message envelope.

Requirements:

- Validate the SNS signing certificate URL against HTTPS SNS hostnames, retrieve a trusted certificate, verify the SNS signature, and require the configured `TopicArn` before processing `Notification`, `SubscriptionConfirmation`, or unsubscribe events.
- For `Notification`, parse the SNS `Message` as an SES receipt event. Use `receipt.recipients` as the SMTP envelope recipients and `mail.messageId` as the provider identity. Do not use email `To`/`Cc` headers for address selection.
- Configure SES to deliver the raw message to the configured S3 bucket and publish a receipt notification. The worker requires the event bucket to match configuration and validates the object key before reading with the installation's AWS credentials. It enforces the configured byte limit while reading, parses the raw MIME, and stores the Outline original separately in configured private attachment storage.
- Normalize `spfVerdict`, `dkimVerdict`, and `dmarcVerdict` to the shared authentication result fields. These are history metadata and do not by themselves reject the message.
- Confirm subscriptions only after signature and expected-topic validation; do not fetch an arbitrary `SubscribeURL`.

**Responses**: `200` after durable queueing or verified no-op/rejection; retryable server status if the queue or required S3 metadata is temporarily unavailable. Never expose raw event/message details in the response.

## Shared inbound processing contract

Both providers produce the same internal message input:

```text
provider, providerMessageId (normalized), envelopeRecipients[], fromAddress, subject,
receivedAt, rawMimeSource, authenticationResults, providerStorageReference?
```

The processing job must:

1. Resolve the envelope's collection token and optional `+<uuid-or-full-slug>` target.
2. Check workspace feature state, address generation state, active sender account, sender collection read access, and append target read access.
3. Create a delivery record before content side effects and serialize retries by provider message identity.
4. Reject unknown/suspended senders without creating content. Do not reject only on SPF, DKIM, or DMARC.
5. For an unavailable append target, create a new page in the addressed collection without returning target details.
6. Store supported attachments and images within configured byte/count limits, preserve original MIME for successful filing, and write content with the existing Outline schema/helpers.
7. Commit the page/append/comment source relation and success outcome atomically with database effects; clean up unreferenced object storage on rollback.
8. Schedule confirmation and normal comment notifications after commit. Queue failures after commit are non-fatal and retried independently.

## Comment notification reply contract

Comment notification templates include a `Reply-To` mailbox using an opaque thread token only while Email to Outline is active. The inbound adapter resolves the token to a root thread, matches From to an active user in the same workspace, checks current comment permission, deduplicates by provider message ID, removes quoted/signature text, reopens a resolved root if needed, and creates the comment through the regular context-aware model hook path. Forwarding the notification does not transfer permission to the forwarder.
