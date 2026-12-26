# Validation after implementation

Use a disposable provisioned Zulip development environment with PostgreSQL, RabbitMQ, Tornado, workers, scheduler, test mail capture, Notification Bot and a configured encryption key. Use a controlled HTTPS receiver recording delivery IDs and returning selectable statuses. Never use production credentials. See [interfaces](contracts/api.md) and [state rules](data-model.md).

From the repository root after implementation, run the following. The api_tokens suite is proposed.

```bash
./tools/provision
./tools/test-backend zerver.tests.test_api_tokens zerver.tests.test_decorators zerver.tests.test_event_queue zerver.tests.test_openapi
./tools/test-js-with-node
./tools/lint
./tools/run-dev
```

In a second terminal run `./tools/test-js-with-puppeteer settings`. Use separate browser profiles for a member, reviewer with private access, admin and guest. Create an owned bot, two allowed channels and a third private channel. Keep an existing key client running.

1. **SC-01/02.** Time ten members creating messages:read tokens restricted to two channels. At least nine finish within three minutes and explain both limits. Use downloaded zuliprc with a test client. Compare seeded message IDs against search, history, matches and live events. Require all allowed and zero unrelated results. Try DM, send, move and direct file access, then remove the last channel during a held poll. Verify denial including buffered events. Check bot webhook sends only to its allowed target under bot identity.
2. **SC-03.** Use the contract POST sequence from a test app. Open signed out, sign in and connect once. Race two polls and expect one secret. Repeat with unavailable private rights, verify every reviewer DM, edit during review and reject stale approval. Reconfirm, approve and verify both lists, requester DM and reviewer identity. Check decline, 24-hour timeout, foreign proof and upgrade with unchanged credential.
3. **SC-04.** Advance a controlled test clock through 100 due rotations. Check start within ten minutes, signatures, uninterrupted switching and rejection at overlap deadline. Test blocked redirects and authorized private store. Force six failures and verify identical replacement, fixed deadline, one DM and one failed cycle. Revoke mid-retry and verify cancellation.
4. **SC-05.** Race creations at 49 and 9 grants. Check policy roles, guest denial, custom midnight, placeholder receipts and deduplicated reminders. Compare activity and counters to known traffic across minute/hour boundaries. Disconnect and verify immediate removal. Deactivate during overlap and require admins to identify every affected integration within five minutes. Advance through 30/90-day cleanup. Repeat password reset and confirm unrelated grants survive.
5. **SC-06.** Exercise existing web, terminal, mobile login, Basic and webhook fixtures before and after legacy regeneration and server disablement. Only the regenerated legacy key changes. Disabled scoped calls fail while inspection and revocation remain. Check logs, mail and errors for secret leakage. Exercise settings in light/dark themes, narrow layouts, keyboard navigation and translated strings.
