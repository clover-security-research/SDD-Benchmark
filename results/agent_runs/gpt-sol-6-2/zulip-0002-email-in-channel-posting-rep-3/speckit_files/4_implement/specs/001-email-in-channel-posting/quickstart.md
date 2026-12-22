# Phase 1 quickstart validation

Run these scenarios after implementation in a provisioned Zulip development environment with the DB, queue worker, attachment backend and a captured outbound mail transport. Configure the trusted test ingress with stable delivery IDs and synthetic mailbox assertions under test control. Wire a dedicated test gateway host to one realm, enable `EMAIL_IN_ENABLED` and admit that realm. Start the development stack with `./tools/run-dev` if it is stopped. Use test-only image endpoints and avoid production mail or accounts.

```bash
./tools/test-backend zerver.tests.test_email_mirror zerver.tests.test_email_notifications
./tools/test-js-with-node
```

Run the feature's new backend suites alongside these regression suites once added. Run `./tools/lint` on the changed files. Use the repository visual-test workflow and `.claude/rules/ui-testing.md` for settings interactions, permissions, keyboard access and supported layouts and themes.

1. **Settings and posting** — Enable routes in a public channel and a private channel and copy both addresses. Confirm an unauthorized private-channel viewer cannot retrieve its address through the UI or API. Submit mail through trusted ingress with an allowed account and a unique ID. Inspect the visible author, subject-derived topic and body. Repeat with a blank subject, a long subject, and a channel that disallows named topics. Verify normal topic behavior.
2. **Verification and access** — Repeat with unverified From, mismatched assertion, ambiguous sender or recipient, inactive account, denied posting and archived destination. Verify zero posts. Add the same mailbox to another realm and verify that only the addressed realm supplies the identity. Disable the channel and verify both native post and reply delivery are rejected.
3. **Replies** — Capture an eligible channel notification, move the anchor message to another enabled channel or topic, and send two distinct replies. Verify two messages by the recipient in the current destination. Replay the first delivery ID and verify the count stays at two. Try a forwarded reply from a different verified account, expired and revoked tokens, deletion and loss of posting access. Verify none posts. Compare existing direct-message and legacy notification behavior.
4. **Content** — Submit plain text and HTML with an attachment, a CID image, an approved remote image and a disallowed or unavailable image. Compare supported file bytes, thumbnails and private attachment access to in-app uploads. Verify the skipped-image indication and zero requests to disallowed sources. Reject malformed and oversize fixtures before posting.
5. **Recovery and feedback** — Choose an enabled recovery destination and send valid mail to a nonreserved local part on its realm host. Confirm the marked post and sender attribution. Repeat with invalid reserved tokens, a shared ambiguous host and an unavailable recovery channel. Verify none recovers. Inspect captured feedback for verified human failures, including throttling, and confirm generic reasons, correlation IDs and absence of quoted content, secrets and private destination details. Confirm automation and unverified failures produce no feedback.
6. **Retries and retention** — Replay accepted work across a simulated worker restart and duplicate queue claims. Interrupt feedback dispatch and reconcile it. Confirm one post or one feedback disposition per accepted delivery, as applicable. Advance the clock beyond seven days and run retention cleanup. Confirm restricted raw mail expires while posted content and minimal operational records follow their respective policies.
7. **Rollout** — Before self-hosted release, confirm three Cloud pilot organizations complete an authorized post and reply using their normal client. Over the first pilot month verify each organization has a successful post and at least 98% of eligible unique deliveries reach the expected destination as the expected account.

See the [interface contracts](contracts/interfaces.md) for trust boundaries and error handling and the [data model](data-model.md) for disposition and retention rules.

### Rollout evidence

The Cloud pilot requires three participating organizations and one month of
production observations. Record an authorized post and notification reply
from each organization's usual email client, plus the eligible unique delivery
count and expected visible post count for the first month. Record only
aggregate counts and coarse reasons. Pilot participation and the 98% target
remain pending until those observations are available.
