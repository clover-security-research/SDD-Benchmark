# Validate API Tokens & Connected Apps

Run this guide after implementation in a provisioned Zulip development environment. See [development setup](../../docs/development/setup-recommended.md). Use a disposable organization with a member, an eligible admin, a guest, a member-owned incoming webhook bot, two allowed channels, an excluded private channel and a DM. Configure an operator-authorized HTTPS test receiver that captures delivery IDs and validates the signature. Use test credentials throughout.

```sh
./tools/provision
./tools/run-dev
```

Set and export `ZULIP_TEST_SITE` to the development realm URL. Open that URL and use the desktop/web client for the settings scenarios. In a second terminal, exercise the planned feature suites and adjacent existing coverage:

```sh
./tools/test-backend zerver.tests.test_api_tokens zerver.tests.test_app_connections zerver.tests.test_api_token_rotation
./tools/test-backend zerver.tests.test_decorators zerver.tests.test_message_fetch zerver.tests.test_events zerver.tests.test_webhooks_common zerver.tests.test_upload zerver.tests.test_openapi
./tools/test-js-with-node
```

## 1. Issue scoped credentials (SC-001, SC-002, SC-006)

Create a 7-day personal token with `messages:read` and the two allowed channels. Time the first attempt through successful client configuration. Use Copy and Download zuliprc in the reveal screen, then reload settings and check that only the suffix remains. Check the development receipt using the configured email capture and verify the placeholder. Enter the fixture account email and test key at the curl prompts:

```sh
read -r -p 'Test account email: ' zulip_test_email
curl --user "$zulip_test_email" "$ZULIP_TEST_SITE/api/v1/api_tokens/me"
curl --user "$zulip_test_email" --get "$ZULIP_TEST_SITE/api/v1/messages" \
  --data-urlencode anchor=newest --data-urlencode num_before=20 --data-urlencode num_after=0
curl --user "$zulip_test_email" --request POST "$ZULIP_TEST_SITE/api/v1/register" \
  --data-urlencode 'event_types=["message"]'
```

Send channel messages and a DM from the normal browser session. Set `zulip_test_queue_id` and `zulip_test_last_event_id` from registration and poll with the same credential:

```sh
curl --user "$zulip_test_email" --get "$ZULIP_TEST_SITE/api/v1/events" \
  --data-urlencode "queue_id=$zulip_test_queue_id" \
  --data-urlencode "last_event_id=$zulip_test_last_event_id" \
  --data-urlencode dont_block=true
```

Confirm only allowed messages appear across normal reads, search, individual retrieval and live events. Remove a channel grant while polling, then re-register if the queue was invalidated. Confirm there is no buffered or new data for that channel. Repeat with empty and omitted channel grants to verify the distinction. Attempt a write with the read token. Create a separate send-only bot token and exercise its fixture webhook with both allowed and forbidden channel destinations. The allowed post uses the bot identity and normal organization permission checks.

## 2. Connect and expand an app (SC-003)

Use the [HTTP contract](contracts/api.md#app-proposals-and-consent) to create a proposal, open its connect URL while signed in, connect directly and claim the credential. Repeat the claim with the same proof and verify claimed status without another secret. Run the concurrency tests to verify simultaneous claims and quota checks. Use an elevated proposal targeting a private channel the member cannot access. Confirm review links reach eligible approvers. Edit the proposal while review is open and submit the old revision. Refresh after the conflict and approve with the eligible account. Verify actor identity, activity and visibility in both parties' Connected apps lists. Test decline, lost access, expired request and cross-realm proof rejection. Submit an expansion using the connection proof, obtain consent and approval, and exercise the expanded permissions using the unchanged API key.

## 3. Rotate and test delivery (SC-004)

Configure rotation for one day. Verify the signing secret is displayed once. Send a test and check the receiver receives signed synthetic data and settings show the sanitized outcome. In the rotation suite, freeze and advance time and run the production due-job entry point with the fixture receiver to cover due dispatch, retries and overlap without waiting. Check that a successful rotation produces a stable delivery ID and a usable replacement, both versions work during overlap, and expiry or cutoff ends old-secret access. Rotate again during overlap and verify earlier cutoff promises still hold. Exercise an unauthorized destination and unauthorized redirect and confirm the receiver receives no payload at the unauthorized target. Simulate transient and terminal failures. On exhaustion verify six total attempts, one Notification Bot DM, sanitized failure activity and continuity with the original credential.

## 4. Revoke, offboard and verify compatibility (SC-005, SC-006)

Create scoped queues with overlapping secret versions and leave a poll outstanding. Exercise revocation, disconnection, password change and deactivation on separate fixtures. Confirm both secrets and outstanding queue delivery stop, active lists refresh, and offboarding entries remain visible to an admin for the retention window. Inspect authorized Activity for actors, timestamps, usage endpoint/IP and bounded sampling. Advance fixture time for reminder thresholds and retention and verify the two reminder windows and cleanup. Regenerate a Full access key in a separate case and confirm scoped keys continue working. Verify existing mobile sign-in, terminal integration and legacy webhook credentials with their normal workflows. Check settings at supported sizes, in both themes, with keyboard navigation and a translated locale.


## Implementation verification

The local Zulip test fixtures supplied the disposable organization, users,
bots and channels. The rotation sender delivered a synthetic signed body
to a loopback HTTPS receiver with an explicitly allowed address. The same
receiver received no request for an unlisted path.

Local verification passed 656 backend, transaction, export and OpenAPI
tests. The Node suite, mypy, and TypeScript checks passed. Chromium
verified personal issuance, one-time reveal, same-token queue binding,
DM exclusion and grant-edit invalidation. Backend coverage confirmed
legacy-key access with the kill switch enabled. Focused reruns passed
after the mixed-version change, including issuance for a realm with
policy columns omitted by an older writer and quota recovery after an
unclaimed reservation expires.

Server-side discovery is available in `GET /server_settings` and
`GET /api_tokens/me`. For each separately released Python and JavaScript
binding, verify that it uses the effective grant for registration,
re-discovers the grant on queue invalidation, and keeps its existing
registration behavior when token inspection is unavailable on an older
server. Binding release verification remains pending in the separate
binding repositories.

Production rollout still requires mixed-version deployment verification
and design-partner, dogfood, beta and GA sign-off.
