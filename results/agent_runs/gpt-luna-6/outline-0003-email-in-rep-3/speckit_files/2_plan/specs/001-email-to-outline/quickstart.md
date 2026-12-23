# Email to Outline Validation Guide

This guide describes validation to run after the implementation and migrations are available. It covers a local test path and provider-backed staging checks. Keep provider credentials and test message bodies out of logs and screenshots.

## Prerequisites

- A configured Outline development or staging workspace with PostgreSQL, Redis, and the existing private attachment storage available.
- An active workspace user with a verified email address and a collection manager who can configure that collection.
- The workspace Email to Outline preference enabled and one configured inbound provider/domain. The address returned by `collections.email.update` is the test recipient.
- A test page and comment thread in the workspace; the sender used for each case must have the permission described in that case.
- Amazon SES receiving configured with an S3 receipt action plus SNS notification, or Mailgun inbound routes configured to post raw MIME to the Mailgun webhook endpoint.

## Local migration and focused tests

Run migrations:

```bash
yarn db:migrate
```

Run the focused implementation tests after adding them in the listed existing directories:

```bash
yarn test server/services/email/InboundEmailProvider.test.ts
yarn test server/commands/inboundEmailProcessor.test.ts
yarn test server/commands/commentEmailReplyHandler.test.ts
yarn test server/routes/api/collectionEmails/collectionEmails.test.ts
yarn test server/routes/api/email/email.test.ts
yarn test app/scenes/Collection/components/EmailSettings.test.tsx
```

Expected outcomes:

- Provider signature validation rejects altered, stale, wrong-topic, and wrong-recipient events before queueing.
- Replaying one provider message ID produces at most one page, append, or comment, including after delivery-history expiry.
- Unknown/suspended users and disabled/replaced addresses do not create content; their delivery outcome contains no body or attachment data.
- A collection viewer without create permission can file email under the address enabler with actual-sender attribution. A sender without collection read access cannot use the address.
- A view-only sender can append to an accessible page without changing existing content/shares; inaccessible or missing targets create a new page without revealing target data.
- MIME fallback, formatting conversion, attachment limits, linked images, internal-host allowlisting, raw-original permissions, comment quote removal, resolved-thread reopening, and ordinary thread notifications behave as specified.
- Collection history is manager-only, paginated, limited to 30 days, and omits message contents.

If an implementation uses different filenames, run the corresponding focused tests at their actual collocated paths.

## Provider-backed staging flow

1. Configure the instance inbound domain and one provider using the setup instructions delivered with the feature. For Mailgun, configure a raw MIME route and webhook signing key. For SES, configure a receipt rule to store raw messages in S3 and publish notifications to the configured SNS topic. The SNS and SES receiving resources must be in a supported region, and AWS credentials must permit reading the configured S3 objects.
2. Enable Email to Outline for the workspace, enable a collection address, and copy the address as a view-only contributor. Confirm the collection overview shows the address and concise send instructions.
3. Send a message from the registered user containing HTML formatting, plain text, one supported attachment, and one linked image. Confirm the page appears at the collection top level within 30 seconds, preserves its subject prefixes, contains its readable body and files, shows the actual sender attribution, and opens the original message only for collection readers. Confirm the sender receives a page link.
4. Send a second message to the same collection address with `+<target UUID>` and repeat using the target's full slug. Confirm each appends a dated section, retains old content and share settings, and sends a confirmation including preceding paragraph text when present.
5. Repeat with a page the sender cannot read. Confirm a new page is filed and neither the response nor delivery history reveals the target identifier or title.
6. Reply to a comment notification as a permitted active user. Include quoted prior content and a signature. Confirm only the new reply is posted under that user, a resolved thread reopens, subscribers receive the usual notification, and retrying the same message creates no second comment. Forward the notification to a different active account and verify that account is accepted only if it independently has comment permission.
7. Send from an unknown and a suspended address, then rotate and disable the collection address and resend to the old address. Confirm no content is created and the manager history records safe outcomes and available SPF/DKIM/DMARC results without rejecting solely for a failed check.
8. Disable the workspace preference. Confirm collection messages are not processed and newly generated comment notifications contain no email reply address. Re-enable it and verify processing resumes.
9. Set the instance's attachment limit low in a disposable staging environment and send a message exceeding it. Confirm bytes are bounded while reading, no partial/unsafe page is published, the delivery outcome is clear, and the provider/job retry behavior does not duplicate content.

## Success measurements

- Compare provider receive timestamps with page/append availability to calculate median processing latency; target is under 30 seconds.
- Calculate failed outcomes among messages sent to valid active addresses; target is below 1% after excluding sender/address permission failures and provider setup errors.
- Verify a self-hosted operator can configure one of the supported providers with this setup guide in under ten minutes.
- Confirm entries older than 30 days are absent from manager history while original messages remain readable as long as their related pages remain available.

See [the data model](data-model.md) for persistence and retention rules and [the ingress/API contract](contracts/inbound-email.md) for request verification and response behavior.
