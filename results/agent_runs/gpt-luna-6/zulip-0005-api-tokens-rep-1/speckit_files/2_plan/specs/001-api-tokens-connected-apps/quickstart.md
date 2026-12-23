# Quickstart: API Tokens and Connected Apps Validation

This guide describes validation after the feature is implemented. It exercises the supported public app flow and the Zulip account/admin settings. The request and callback formats are in [contracts/connected-apps-api.md](contracts/connected-apps-api.md); entity and lifecycle rules are in [data-model.md](data-model.md).

## Prerequisites

- A provisioned Zulip development checkout with PostgreSQL, RabbitMQ, and a test browser environment available.
- The feature migrations applied to the development/test database.
- At least two active member accounts, an organization administrator, and two channels. Include a private channel and a direct-message conversation for access-boundary checks.
- For callback scenarios, a local HTTPS callback test server whose destination is accepted by the test configuration. Do not use a real credential or production callback destination.

Start or prepare the environment:

```bash
./tools/provision
./tools/run-dev
```

## Focused automated validation

Run the new backend coverage after implementing it:

```bash
./tools/test-backend zerver.tests.test_api_tokens
```

Run the frontend unit suite and settings browser tests:

```bash
./tools/test-js-with-node
./tools/test-js-with-puppeteer web/e2e-tests/settings_api_tokens.test.ts
```

Expected result: all tests pass, including scope default-deny cases, one-time claim behavior, stale approval versions, callback retry/idempotency, and preservation of legacy API key behavior.

## Scenario 1: Create and exercise a channel-limited token

1. As a member, create a token named `Read-only integration` with `messages:read` and `channels:read`, one allowed channel, and a short expiry.
2. Copy the secret and configure a test API client using the token owner's email and the new secret.
3. Read messages from the allowed channel; then try message history/search for a different channel and a direct message.
4. Try to send a message and to read a permitted channel after removing the owner's membership.

Expected result: allowed reads succeed; other-channel and direct-message reads, sends, and unmapped operations are denied. Removing the owner's access denies the read on the next request. The secret is not returned by token list/detail endpoints. A full-access legacy key still works on the same supported API inputs.

## Scenario 2: Request, approve, and claim an app connection

1. POST an app request to the organization's endpoint using the request example in the contract. Retain the returned claim credential securely.
2. Open the returned approval URL in a signed-in browser session. Review the exact app name, permissions, channels, and expiry.
3. Approve the request as the requester if their current access permits it; otherwise ask an authorized approver to approve it.
4. Poll the status endpoint, claim once, configure the returned owner email and API secret, then claim again.
5. Update a pending request and attempt approval using an earlier request version.

Expected result: approval creates a visible connection and a working scoped credential. Elevated approval assigns the token to the approver while preserving the requester. The first successful claim returns the credential; later claims return `already_claimed` without a secret. A stale version cannot be approved. A pending request expires after 24 hours.

## Scenario 3: Revoke, upgrade, and preserve legacy credentials

1. Create one personal token and one connected app. Use both successfully.
2. Revoke the personal token and disconnect the app from the requester or owner view.
3. On an existing app, request additional access, approve it, and use the same API secret for the newly approved action.
4. Regenerate the user's Full access key and make requests with both the replacement key and an independently created token.

Expected result: revoked/disconnected credentials stop authenticating immediately and disappear from active lists; disconnected app activity follows its deletion policy. An approved app access upgrade takes effect without changing its secret. Full access key regeneration does not alter scoped credentials, while the old full key keeps its existing invalidation semantics.

## Scenario 4: Enforce policy, limits, and lifecycle

1. As an organization administrator, set the token creation group, approval group, and maximum token lifetime; try creating/approving credentials as members inside and outside those groups and as a guest.
2. Create credentials up to the personal and bot active limits, then attempt one more creation.
3. Change a token owner's password and separately deactivate a token owner; try each owner's token afterward.
4. Advance the test clock through expiry reminders, credential expiry, revoked-record cleanup, and 90-day activity cleanup.

Expected result: only eligible non-guests can create/connect, approval requires the configured group, chosen expiry respects the organization maximum, and limit failures are actionable without revoking existing credentials. Password change/deactivation invalidates credentials on the next request. Reminders occur at seven days and one day; retention windows match the spec.

## Scenario 5: Rotate through a secure callback

1. Configure a token with an HTTPS test destination, a signing secret, and a supported automatic rotation interval. Verify the destination test result.
2. Trigger a rotation where the callback returns 2xx, validate the signature and payload, and authenticate with both replacement and previous secrets during overlap.
3. Test a 3xx response, a non-2xx response, connection failure, and five failed attempts. Revoke the token while a candidate is pending and during the overlap period.

Expected result: destinations with invalid schemes or non-public addresses are rejected; redirects are not followed. Each retry sends the same candidate secret. On success, the replacement becomes active and the prior credential stops after 24 hours. Final delivery failure leaves the still-valid prior credential active and notifies its owner. Revocation or expiry invalidates all current, previous, and pending credentials; no rotation extends expiry.
