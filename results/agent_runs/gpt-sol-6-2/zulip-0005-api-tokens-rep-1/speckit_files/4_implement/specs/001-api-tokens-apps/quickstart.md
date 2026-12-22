# Validation Guide — API Tokens & Connected Apps

Run after implementation on a provisioned development checkout. Use two test organizations, an eligible member, a guest, an approver, an owner and a member-owned bot. Set up two allowed channels, an excluded private channel and DMs. Use a disposable HTTPS receiver authorized by the development operator. Keep the deployment feature switch enabled for baseline scenarios.

```bash
./tools/provision
./tools/run-dev
```

In another shell run the affected backend and frontend suites. The planned feature suite name is shown below. Run targeted lint on the changed implementation paths.

```bash
./tools/test-backend zerver.tests.test_api_tokens zerver.tests.test_message_fetch zerver.tests.test_event_queue zerver.tests.test_upload
./tools/test-js-with-node
./tools/test-js-with-puppeteer web/e2e-tests/settings.test.ts
git diff --check
```

Use [the interface contracts](contracts/interfaces.md) for calls and [the data model](data-model.md) for clock and state fixtures.

1. **Issue and use.** In personal settings create a two-channel read-only token. Use its downloaded `zuliprc` or query `GET /api/v1/api_tokens/current` with the account email and token in HTTP Basic. Register an event queue with that key. Verify only permitted messages and metadata appear in reads, searches and events, and verify send, DM and excluded resource denial. Repeat with null and empty channel limits. Remove the final channel and change membership while a long poll is waiting. Verify still-buffered events respect current access. Create a bot send token and check attribution, channel checks and incoming webhook compatibility. Exercise cross-channel moves and linked file access.
2. **Propose, review and claim.** Create one app proposal, open the review link in the eligible member's browser, approve and claim twice. Repeat with a delegated proposal, stale version, declined proposal, guest, wrong realm and incorrect claim credential. Check approval messages, approver attribution, receipt redaction, concurrent claims and unclaimed expiry. Expand an existing grant using app-control proof and exact token-user consent. Verify the same key and identity work with the new grant.
3. **Rotate and deliver.** Activate rotation and send a test. Verify signature, absence of live credentials and editor-only response visibility. Use a controlled clock for daily due delivery, overlap cutoff, revocation during overlap and expiry. For failed deliveries check stable identifiers and secrets across all five retries and one final Notification Bot message. Verify the egress policy using controlled destination fixtures and verify queued work cancellation when a destination is cleared.
4. **Inventory and revoke.** Inspect credentials and Activity in organization settings and the user profile. Disconnect as requester, revoke as administrator, deactivate the token user, and change their password using supported paths. Check both generations on the next request, including the event receive path. Use clock fixtures for 30-day revoked retention, 90-day usage pruning and both expiry reminders. Verify activity sampling, last-used throttling and absence of rotations from ordinary organization audit.
5. **Compatibility and release checks.** Repeat legacy mobile, terminal, bot and incoming webhook flows, and confirm legacy key regeneration leaves scoped credentials usable. Disable the feature switch and check authentication, creation, claims and delivery. Use a fixture with 1,800 monthly rotations to verify Activity pagination. Record timed user trials for creation, connection and administrator revocation against SC-001, SC-003 and SC-005. In browser checks cover light and dark themes, narrow layouts, keyboard navigation and translated text. Run the updated Python and JavaScript clients against the same grant discovery and queue scenarios.

## Local implementation results

- Provisioning applied the additive migrations to the development and test databases. Django's migration consistency check found no model changes.
- The affected backend suite passed 1,342 tests across authentication, message fetch, uploads, event queues, organization settings, scoped credentials, OpenAPI, and webhook integrations. Focused tests also exercised concurrent issuance and claims, stale reviews, CSRF protection, channel access at long-poll release, attachment authorization, rotation retries, and 1,800 Activity records.
- The Node suite and TypeScript check passed. The scope and endpoint descriptions use the repository's Zulip 14.0 feature-level placeholder.
- Browser smoke checks covered issuance, one-time disclosure, Activity, real Tornado queue registration and polling, rejection of a revoked credential, organization and profile inventory, Activity pagination, and requester disconnect. Both Chromium suites passed, including stale review, approval, submission for review, decline, and requester and reviewer attribution. Browser review uses same-origin referrers to support CSRF validation.
- The server's client documentation describes grant discovery and queue generation binding. External Python and JavaScript releases, design-partner trials, and the full release acceptance matrix require the corresponding external clients, deployment fixtures, and participants.
