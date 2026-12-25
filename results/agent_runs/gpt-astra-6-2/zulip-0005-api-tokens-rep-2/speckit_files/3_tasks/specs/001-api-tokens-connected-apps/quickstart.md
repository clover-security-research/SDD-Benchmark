# Validate API tokens and connected apps

Run after implementation in a provisioned development checkout with PostgreSQL, queue and email workers, Tornado and two test realms. Use disposable test users, a bot, three channels (one private), a DM and an operator-approved HTTPS test receiver. The receiver must verify the [delivery contract](contracts/api.md), capture attempts privately and allow choosing its HTTP response. Use the test clock for deadlines.

```sh
./tools/provision
./tools/run-dev
```

In another shell, run the proposed new backend suite alongside existing integration coverage. Review the new suite's assertions against the scenarios below.

```sh
./tools/test-backend zerver.tests.test_api_tokens zerver.tests.test_event_queue zerver.tests.test_openapi
./tools/test-js-with-node
./tools/test-api
./tools/lint
```

1. **Restricted credential (SC-001).** As a member create a messages:read token for two channels and download its zuliprc. Set SITE, EMAIL and TOKEN from that local file. Send distinct messages into all three channels and the DM. Query history with the command below. Compare returned IDs with search, lookup and an open event queue. Remove a channel while a poll is waiting. Confirm only currently authorized messages, attachments and related events appear. Retry with empty and omitted channel selections. Verify read-only sends fail and a send-only bot can post only to its selected channel as itself.
2. **Consent and approval (SC-002–003).** Submit a proposal through the contract, open the link signed out, sign in and approve. Poll before approval, then race two authenticated claims. Exactly one returns the working secret. Repeat for a private channel through Ask an administrator. Check every approver's DM, edit proposed terms, reject the stale revision, and approve as an eligible member of the approval group. Verify both lists and receipt attribution, unchanged requester authority and placeholder-only email. Repeat for decline, expiry, wrong realm and a consented scope expansion with the original secret. In January partner review ask each of the four partners to identify actor, actions, channels and expiry unaided and record their answers.
3. **Rotation (SC-004).** Enable signing and a one-day rotation; send a test delivery. Inspect bounded response text and verify the sample cannot authenticate. Advance to due time. Within ten minutes verify signature, payload and both credentials, then assert the prior secret fails at the 24-hour deadline. Force failures and compare all six delivery IDs and bodies; verify terminal DM. Revoke during backoff and verify no subsequent send. Exercise an approved internal redirect and refusal of an unapproved hop.
4. **Inventory and policy (SC-005).** Create human, bot and delegated credentials. Race two creates for the last slot, change the cap and attempt creation as a guest. Compare personal, realm and profile visibility. Disconnect from either participant, then inspect activity as both. Deactivate the acting user or change their password during overlap; both secrets must immediately return INVALID_API_KEY. Check inactive profile retention at 30 days, deduplicated reminders at both milestones, hourly samples and 90-day purge against the [model](data-model.md).
5. **Compatibility and switch (SC-006).** Exercise human and bot full keys, incoming webhook key parameters, terminal zuliprc and mobile login with scoped tokens enabled and disabled. Regenerate a full key and verify only that key changes. Disable after approval and before scheduled delivery: verify claims and delivery stop while admin inventory and revoke work. Re-enable after expiry and verify the expired credential still fails.
6. **UI and operations.** Follow the repository visual-test procedure for settings, Requests, profile and connect-link login at narrow and wide widths, in both themes, with keyboard navigation and long translated labels. Inspect lifecycle and sampled-use records alongside ordinary message audit attribution. Compare aggregate traffic, decision, timing and delivery counters against known scenario counts.

```sh
curl --silent --show-error --user "$EMAIL:$TOKEN" --get "$SITE/api/v1/messages" \
  --data-urlencode 'anchor=newest' --data-urlencode 'num_before=100' \
  --data-urlencode 'num_after=0'
```
