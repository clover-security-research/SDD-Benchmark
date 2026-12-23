# Quickstart: Validate API Tokens & Connected Apps

This guide is for validating the implemented feature in a Zulip development environment. It describes scenarios and expected outcomes; it does not replace the focused tests in `zerver/tests/` or the UI end-to-end tests.

## Prerequisites

1. Provision the repository using `./tools/provision` and start the development environment with `./tools/run-dev`.
2. Use a test organization with one token-creation-eligible member, one non-eligible guest, an organization administrator, a bot and bot owner, two private channels, and a direct-message conversation.
3. Ensure the implementation's global token feature switch is enabled. For callback tests, configure the required encryption key and use a local HTTPS receiver reachable from the development server.

## Focused automated validation

After implementation, run:

```bash
./tools/test-backend zerver.tests.test_api_tokens
./tools/test-js-with-node
./tools/lint zerver/models/api_tokens.py zerver/lib/api_tokens.py zerver/actions/api_tokens.py zerver/views/api_tokens.py web/src/api_tokens.ts web/src/settings_api_tokens.ts
```

Run the API token browser end-to-end tests added for the feature using `./tools/test-js-with-puppeteer <test-file>`. Expected result: all backend, frontend, and UI checks pass; the API docs and API changelog checks pass for the new public endpoints.

## Scenario 1: Create and use a least-privilege token

1. As an eligible member, create a token named `Project reader` with only message read/history/search scope, one private channel, and a short expiry.
2. Copy the secret from the successful creation response and authenticate with it using the same Basic-auth API field used for an API key.
3. Request messages/search in the allowed channel; those results are returned.
4. Request a second channel, direct messages, a live message event queue, a send operation, an unrelated admin endpoint, and a file tied to a disallowed channel.

**Expected**: only allowed read results are returned; direct messages and other channels are not revealed; disallowed scope operations fail with authorization errors; file downloads and live message events honor the same channel boundary. Reopening the token settings page returns metadata but not the secret.

## Scenario 2: Preserve existing API keys and webhook compatibility

1. Before and after creating a scoped token, call a supported API endpoint with the user's existing full-access key.
2. Regenerate the existing key through its current flow and verify the regenerated key still behaves as before.
3. Configure a supported incoming webhook with a scoped token that has only the send scope and a channel allowlist.

**Expected**: existing full-access key and regeneration behavior are unchanged. The webhook accepts a scoped credential through its existing credential input and can send only to its allowed channel. A scoped token without the send scope is denied.

## Scenario 3: Approve and claim a connected app

1. Create an app request with one scope and an accessible channel; open the returned approval link in a signed-in member session.
2. Confirm the displayed name, scope, channel, and expiry match the latest request. Approve it and claim the credential using the app capability.
3. Attempt to claim again, then disconnect the app from the user's Connected apps view.
4. Repeat with a request requiring permissions beyond the requester, and approve as a configured administrator.

**Expected**: eligible self-approval succeeds. Elevated access cannot be self-approved; an eligible approver becomes the token owner while requester and approver identities remain visible to authorized users. Claim succeeds once, returns the secret once, and a later claim fails. Disconnect revokes the credential immediately.

## Scenario 4: Update a request and enforce expiry/state transitions

1. Create a pending request, update its scopes and channels using the app capability, and review it in Zulip.
2. Create a separate request and advance the test clock past 24 hours before approval or claim.
3. Decline a third request and try to claim it; then try replaying an already-claimed request.

**Expected**: reviewers see only the latest request; expired, declined, and claimed requests cannot issue another credential. No request capability appears in logs or browser-visible approval data.

## Scenario 5: Rotate credentials and exercise callback retry

1. Rotate a personal or connected-app token manually and retain both returned and prior secret values in the test client.
2. Authenticate using both credentials during the overlap, then advance the clock by 24 hours and try the old one again.
3. Configure an HTTPS test receiver, enable automatic rotation, and test one successful delivery and one sequence of failed deliveries.

**Expected**: the new secret is returned once; both secrets work only during the 24-hour overlap; the old secret is rejected after the deadline. Callback requests include the expiry and a valid body signature. Unsafe URLs and redirects are rejected. Delivery attempts follow the configured retry window, results are visible, and the owner is notified after final failure.

## Scenario 6: Enforce policy, revocation, and retention

1. Create tokens up to the human and bot limits, then attempt one more concurrently from two requests.
2. Set an organization maximum lifetime and attempt to create or extend a token beyond it. Remove an allowed channel or remove the owner from it.
3. Change the owner password, deactivate the owner, disable the server feature switch, and explicitly revoke a token in separate test cases.
4. Advance the test clock across the 30-day revoked-record and 90-day usage-retention cutoffs and run cleanup jobs.

**Expected**: limits are enforced without races; expiry cannot exceed policy; owner permission/channel changes restrict access on the next use; password change, deactivation, switch-off, expiry, and revocation each prevent scoped authentication immediately. Active views update immediately, and retained history follows the retention rules in [data-model.md](data-model.md).

