# Validation guide

Run after implementation in a disposable provisioned Zulip development checkout. Use test mailboxes and a capturing mail transport. Never use live partner data.

```bash
./tools/provision
./tools/test-backend zerver.tests.test_email_mirror zerver.tests.test_queue_worker zerver.tests.test_outgoing_http zerver.tests.test_thumbnail
./tools/test-backend zerver.tests.test_email_in
./tools/test-js-with-node
./tools/lint
./tools/run-dev
```

The new test_email_in module should drive the [trusted adapter](contracts/email-in.md) with synthetic envelopes, captured notifications, real queued handlers, controlled HTTP responses and a test clock. Existing SMTP alone cannot supply verification. Configure EMAIL_IN_ENABLED in development settings, two isolated realm hosts and one shared host, a two-delivery test window per minute, a capture inbox and a controlled approved image origin. Start with the switch off for the baseline.

1. Confirm legacy forwarding and DM replies still work. Enable the switch. As administrator provision public and private channels, copy both addresses, rename one and replace the other. Check keyboard operation, translations, narrow layouts and both themes. Verify ordinary subscribers cannot retrieve settings or change grants.
2. Use the same mailbox in two realms. Submit “Launch dates” twice with one delivery ID and retry after commit. Expect one correct realm post. Try mismatched host, token, forged or multiple From, inactive account, private nonmember and read-only author. Pause preparation and disable one channel or revoke permission. Expect zero posts there and continued delivery elsewhere. Reset the test window between independent cases.
3. Capture a multi-message notification. Rename the last message's topic, advance several weeks and reply twice with different IDs and changed subjects. Expect two posts in the current topic. Repeat after forwarding, moving across channels, deleting, revoking or disabling. Expect no post or disclosure. Test blank subjects with both topic policies.
4. Grant a service one channel. Compare a multipart report against an in-app upload for formatting, quote removal, one body, file hashes, filenames, authorized and unauthorized downloads, CID placement and public and approved thumbnails. Test blocked redirects, missing images, oversized files, revocation and other channels against the contract.
5. Enable restricted recovery. Compare unknown alias, ambiguous host, bad credentials and inaccessible recovery. Only the eligible alias diverts. Inspect captured notices for redaction and suppression. Exceed the window across channels, check a second sender and advance one minute. Verify [outcomes and expiry](data-model.md) with crash retries, staff isolation, seven-day and shorter deadlines.

## Pilot evidence

For the first 30 days record one or more successes each for Acme Freight, Helioscale and Larksfield Capital. Reconcile distinct eligible receipt IDs against exactly one correct author, channel and topic at send time. Include processing failures and pending receipts in the denominator, excluding policy denials, malformed mail and diversions. Require at least 98%, full paired upload and preview parity and zero unauthorized posts or disclosures. Observe at least nine of ten participants independently post and reply and every pilot administrator find a diversion and disable a channel.
