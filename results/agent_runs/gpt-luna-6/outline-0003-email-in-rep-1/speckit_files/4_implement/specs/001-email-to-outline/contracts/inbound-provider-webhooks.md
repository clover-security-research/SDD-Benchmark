# Inbound Provider Webhook Contracts

## Shared processing contract

Each accepted provider event is normalized into:

~~~text
provider, providerDeliveryId, envelopeRecipients[], envelopeSender,
messageId, subject, receivedAt, authenticationResults,
rawMime or parsed text/html/attachments
~~~

Use envelope recipients and sender for routing and identity matching. The visible From header is metadata only. One delivery row is created per matched collection address or comment thread. A unique target plus normalized Message-ID prevents duplicate page/comment mutations; provider delivery IDs protect repeated webhook calls when Message-ID is absent or changed. Unknown senders, unauthorized senders, disabled addresses, and terminal failures are recorded with safe outcomes when the recipient maps to a retained address or comment token. Unknown local parts are discarded because they cannot be associated with collection history.

The handler verifies provider authenticity and bounds request consumption before parsing. It stores delivery state transactionally, then schedules processing after commit. A successful provider response means the event is durably accepted; failures before persistence return a retryable error. Duplicate events are acknowledged after resolving the existing delivery row. Processing happens asynchronously with up to three retries after the initial attempt.

## Amazon SES

- Endpoint: POST /api/email/inbound/ses.
- Configure a receipt rule to store the full raw message in S3 and publish an SNS event containing the bucket and object key.
- Verify the SNS signing certificate URL and signature according to AWS SNS requirements, restrict the configured Topic ARN and expected region, and support the SNS subscription confirmation handshake only for the configured topic.
- Use receipt.recipients for SMTP envelope routing. Read SPF, DKIM, and DMARC verdicts from the receipt metadata.
- Fetch the raw MIME object through the configured AWS role/credentials, enforce the provider-supported size limit, parse it, and delete it after successful handoff or rely on a short S3 lifecycle rule for failed events.
- Inline SNS content is not the large-message path: SES limits an SNS-published raw message to 150 KB, while its S3 action supports up to the documented 40 MB receiving limit.

## Mailgun

- Endpoint: POST /api/email/inbound/mailgun.
- Configure an inbound route to forward messages in multipart/form-data format, including attachments.
- Read timestamp, token, and signature from the provider request. Verify HMAC-SHA256 over timestamp concatenated with token using the webhook signing key and constant-time equality. Apply timestamp tolerance and replay-token protection.
- Parse multipart fields and files with streaming field, file-count, per-file, and aggregate size limits. Use Mailgun's envelope recipient and sender; retain from, message-headers, and parsed body separately.
- Return a success response only after durable acceptance. A temporary validation/storage failure returns a retryable server response; a permanently invalid signed request returns a client error.

## Page and comment processing

- For a collection address, route an optional +pageIdentifier local-part suffix. Resolve the short page ID or full slug; if absent or not found, create a new page in the addressed collection.
- For a comment reply token, identify the root thread, match an active workspace account, verify comment permission, strip quoted text and signatures, reopen resolved roots, and create a context-backed reply.
- Persist successful content using the existing Outline document/comment commands and event pipelines. Provider authentication verdicts are stored and displayed but are not processing gates.
