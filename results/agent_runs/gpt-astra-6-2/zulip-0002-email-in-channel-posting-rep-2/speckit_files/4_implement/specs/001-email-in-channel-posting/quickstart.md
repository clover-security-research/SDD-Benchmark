# Email-in channel posting validation

Run these checks after implementing the design. Use disposable organizations and mailboxes. Record the submission identifier, expected account, message ID, channel ID, topic and disposition for each delivery. Compare the results with the [routing and delivery design](data-model.md) and [interface contracts](contracts/).

## Start the development environment

From the repository root in a supported Zulip development environment, run:

```bash
./tools/provision
./manage.py migrate
./tools/run-dev
```

Use the development server and its queue workers for the interactive checks. Configure a test gateway host for each of two organizations, the trusted mailbox verifier from the ingress contract, and an outbound mail capture. The development server's `/emails` page displays outgoing mail. For a mail-client test, use a staging relay and test inboxes. Configure the global switch, enable the pilot for the first organization, and leave the second outside the pilot for an initial negative control. Create an enabled private project channel, an enabled review channel named `email` selected as the catch-all, a channel administrator, a member with a verified mailbox and an outsider. Give the member posting access in both channels. Check address visibility and administration with both the member and the outsider.

In a second terminal, run the feature cases added to the gateway and notification suites, plus the existing upload, preview and web regression suites:

```bash
./tools/test-backend zerver.tests.test_email_mirror zerver.tests.test_message_notification_emails
./tools/test-backend zerver.tests.test_upload zerver.tests.test_markdown_thumbnail zerver.tests.test_thumbnail
./tools/test-js-with-node
./tools/lint
```

Use offline fixtures for verifier decisions, MIME samples and remote image responses in the automated suites. Keep the manual path through the configured delivery service, RabbitMQ and the worker. The existing `send_to_email_mirror` developer command rewrites the recipient to a legacy address, so use it only to exercise legacy delivery.

## Post and reply from a mailbox

1. Copy the member-visible address in channel settings. Rename the channel. From the member's verified mailbox send a message to the copied address with subject `Launch date` and a distinctive body. Expect exactly one post with that subject as the topic, under the member's user ID. Repeat with a blank subject in channels with different empty-topic policies and compare each result with composing in Zulip.
2. Give a second organization an account with the same mailbox, then enable it for this isolation check. Deliver to each organization's own address. Verify the realm, sender ID and channel ID independently. Try a mismatched channel/token/host combination through the fixture ingress. Expect zero messages, including in the catch-all.
3. Trigger an ordinary channel email notification to the member. Save it, rename its topic, and reply with an unrelated subject. Expect a single post in the referenced message's current topic. Exercise a weeks-old notification using the test clock. Reply from a different verified mailbox and repeat after deleting the referenced message. Both attempts must fail with zero posts. Check that a notification containing several messages targets the invited message. Run a direct-message notification and reply and verify existing behavior, including recipient selection.
4. Restrict the member to replying. Compare a direct email for an existing topic, email for a new topic, and a notification reply with the corresponding in-app actions. Pause the worker in the test fixture after ingestion. Revoke membership, disable the channel, archive the channel or turn off the global switch in separate runs before releasing the worker. Observe zero posts for each denied delivery, including zero in the review channel.

## Compare a multipart report with an in-app upload

Send a multipart ticket from an authorized service account, using plain text and HTML versions of a report with paragraphs, a list and a link. Attach a log and reference an attached PNG by content ID inside the report. Include an explicitly approved enterprise image and an unavailable image. Upload the same files in the channel directly as a control. Hold the image worker while sending the email, open the post, then release it.

Expect a single readable body immediately, with CID content in the intended position. Check filenames, downloaded bytes and thumbnail behavior against the controls. Verify authorized members can read the uploads and an outsider cannot. Confirm the approved preview appears after processing and the unavailable image has descriptive fallback text. Use offline responses for unapproved sources and redirects outside the approved source. Verify that no protected content is fetched or shared. Repeat with an oversize attachment and malformed MIME fixture. Verify there is no partial post and the sender receives the permitted failure explanation.

## Inspect routing, feedback and recovery

| Exercise | Observable result |
| --- | --- |
| Send to an unknown local part on the identified host. Remove catch-all access and repeat, then repeat with no available catch-all. | Only the authorized delivery creates a review-channel post. Its sender learns where it went. The failures disclose only destinations visible to their sender. |
| Use an invalid recognized address, multiple ambiguous recipients or an ambiguous host. | No post or redirect. Authorized operators can distinguish the outcomes and unresolved fields. |
| Send unverified mail, mail with ambiguous From, and automated delivery reports. Send a verified rejection containing quoted history and more than 200 characters of original text. | Suppressed feedback is recorded. Verified human senders get the permitted explanation, quoting at most 200 characters of their own text and excluding quoted history, attachments and routing tokens. Automated reports generate no reply loop. |
| Replay an accepted submission concurrently and after a worker restart. Repeat with a separate legitimate message with identical text. | Retries reference at most one post for the original submission. The independent message can be delivered. |
| Reach the configured sender limit with distinct deliveries, then send one more. Also send from a different verified mailbox. | Excess mail creates no post and has a rate-limit disposition. The other sender retains its own allowance. |
| Inspect delivery records using the operator interface. Advance the fixture clock across the seven-day retention cutoff and run the planned cleanup job. | Authorized staff can trace timestamp, sender, resolved account, destination and outcome. Expired raw mail is gone, younger mail remains until its deadline, and disposition records remain usable without raw content. |

## Pilot acceptance

For the first month, enable only the three designated Cloud organizations. Record the first successful member-attributed post and activation date for each. Reconcile distinct eligible submissions against channel messages by their stored message IDs. Count an eligible submission as successful only when it appears exactly once under the intended account, channel and topic. Include processing failures in the denominator and report policy rejections and catch-all deliveries separately. Require at least 98% success, all three organizations posting, full parity for the supported file sample, zero unauthorized posts and a traceable disposition and appropriate feedback for every delivery case. Exercise the disable switch with queued mail before enabling the self-hosted release.

## Local verification record

On 2026-12-25 a disposable organization received mail through the Unix socket using the relay process's peer credentials. An isolated RabbitMQ queue carried the receipt IDs to the mirror worker. Two concurrent submissions with the same transport ID produced one receipt and one member-attributed post. Disabling the channel after acceptance of a second delivery produced one rejection and one captured sender notice. The reporting command reconciled one eligible receipt with its message and counted one duplicate separately.

The first-month Cloud assessment requires the three designated organizations’ activation dates, delivery outcomes and posts. Local fixture organizations do not supply those observations. Self-hosted rollout remains gated on SC-001 through SC-005.

The final verification run passed 336 focused backend tests, the Node suite, browser role checks, TypeScript, OpenAPI validation, migration consistency and the production webpack build. Changed-file lint passed with commit-history lint excluded because the checkout has no upstream reference.
