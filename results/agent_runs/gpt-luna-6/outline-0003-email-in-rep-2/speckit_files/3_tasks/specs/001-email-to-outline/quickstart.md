# Quickstart: Email to Outline

This guide validates the end-to-end feature after implementation. It covers local application tests and one provider delivery path for a configured test workspace.

## Prerequisites

- A local Outline development environment with PostgreSQL, Redis, file storage, the API server, and queue worker running.
- Inbound email capability enabled for the instance and the test workspace.
- A configured inbound domain and one provider adapter. For Mailgun, configure an HTTPS Route to the Mailgun ingress endpoint with its signing key available to the server. For SES, configure a receipt rule that stores the raw message in S3 and notifies an allowlisted SNS topic; configure the server's AWS credentials/role and bucket access.
- A test collection with a manager and a second active workspace user. For access tests, also create a viewer/guest and a page whose collection differs from the addressed collection.
- The account email addresses used for sending must exactly match active Outline accounts modulo case.

## Local validation

1. Apply the schema migration:

   ```bash
   yarn db:migrate
   ```

2. Run focused server tests as each suite is added:

   ```bash
   yarn test server/routes/api/email/inbound.test.ts
   yarn test server/commands/inboundEmailProcessor.test.ts
   yarn test server/queues/tasks/InboundEmailTask.test.ts
   yarn test server/models/InboundEmailDelivery.test.ts
   yarn test server/converters/InboundEmailConverter.test.ts
   ```

   Expected: provider signatures, envelope-recipient resolution, malformed/oversize inputs, duplicate callback idempotency, active/suspended sender matching, attachment omission, and isolated processing failures are covered.

3. Run focused client tests for address visibility, manager controls, delivery logs, and the workspace toggle:

   ```bash
   yarn test app/scenes/Collection/EmailAddress.test.tsx
   yarn test app/scenes/Settings/EmailSettings.test.tsx
   ```

   Expected: any reader can copy the enabled address; only managers/admins see mutation and log controls; turning off workspace email removes email reply capability.

## End-to-end collection capture

1. As a collection manager, enable email and copy the displayed address.
2. Send a multipart email from the active test account with a subject retaining `Re:` or `Fwd:`, HTML containing a table/list/link and a plain-text alternative, one supported attachment, one over-limit attachment, and one inline image.
3. Wait for the inbound task to finish and open the created page as the sender.

Expected: one published root-level page is created in the addressed collection with the original subject, readable converted content, in-limit attachment/image, and a private `.eml` source attachment. The oversize attachment is omitted without dropping the message. The page identifies the actual sender and confirmation email includes page title and link.

4. Resend the same provider message. Expected: the delivery is recognized as a duplicate and no second page is created.
5. As a viewer/guest who cannot create pages, send another eligible message. Expected: capture succeeds, the enabling manager is the creator where needed, sender attribution remains clear, and the sender gains no new write or share permission.

## Append and access validation

1. Send an email to the collection address with a visible page short ID, then repeat with its full slug. Include a subject and body.
2. Verify the page has a dated section appended at its end, prior content and sharing settings are unchanged, and the confirmation includes the title, link, and paragraph before the appended section.
3. Repeat with a visible page in a different collection. Expected: append succeeds only when the sender can also view the addressed collection.
4. Repeat with a nonexistent page ID and an inaccessible page ID. Expected: both create a root-level page in the addressed collection and do not disclose whether the inaccessible page exists.

## Comment reply validation

1. Send a comment notification to an active user and reply from their mail client with a short response, quoted notification text, and a signature.
2. Verify the response appears once in the correct thread under the replying account, with quoted text/signature removed and normal notifications triggered.
3. Forward a notification to another active user and have them reply. Expected: same thread, author is the forwarding/replying user.
4. Reply to a resolved thread as a permitted commenter. Expected: the thread is reopened and the comment is added. Repeat with commenting disabled or an unauthorized sender; expected: no comment, with a rejected delivery outcome visible to a manager.
5. Inspect raw message headers in the mail client. Expected: the reply remains in the notification conversation where that client supports `In-Reply-To`/`References` threading.

## Management, provider, and retention validation

1. Enable, regenerate, and disable a collection address. Verify the new generation works, the old token stops accepting messages immediately, and a disabled address creates no content.
2. Review delivery history as a manager and as a collection viewer. Expected: the manager sees the last 30 days of receipt time, sender, subject, outcome, SPF/DKIM/DMARC results, and page link; a viewer cannot access the log.
3. Submit a Mailgun callback with a valid signature, then altered payload/signature and a stale timestamp. Expected: valid message is queued; invalid callbacks are rejected without content mutation.
4. Submit a signed SES SNS notification referencing an S3 object, then an untrusted topic/object reference. Expected: the configured object is processed, while untrusted references are rejected. Verify a message larger than the SNS inline payload limit is still read from S3 within the configured application size cap.
5. Turn off the workspace email setting. Expected: collection messages are not filed and new comment notifications omit reply addresses. Existing deliveries retain their terminal outcomes.
6. Run the delivery cleanup task with an expired and a current delivery. Expected: expired log rows are removed and rows younger than 30 days remain reviewable.

## Operational success checks

- Use delivery receipt/processing timestamps to report median receive-to-result latency against the 30-second target.
- Compare valid enabled-address receipts with failed outcomes against the under-1% target.
- Check eligible body/attachment outcomes against the 95% filing target, excluding oversize attachments and linked images blocked by configured outbound access policy.
- Follow the existing self-hosted setup guide with a clean SES and Mailgun test configuration and record elapsed operator setup time against the under-10-minute target.
