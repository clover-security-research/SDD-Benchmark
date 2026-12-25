# Quickstart: API Tokens & Connected Apps

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

This is a validation guide: it lists how to run the feature end to end and what a correct result looks like. Implementation details live in the plan, data model and tasks, not here.

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`). If the environment runs in a container, run the commands inside it (`vagrant ssh -c 'cd ~/zulip && …'`).
- A development server (`./tools/run-dev`) with at least one organization, one administrator, one member, and one channel the member is not subscribed to (the private-channel case in User Story 4).
- `API_TOKENS_ENABLED` is on (default). For rotation scenarios, a local HTTPS receiver is needed; Smokescreen must allow the hook role to reach it (see plan.md, security review items).

## 1. Automated checks

Run the checks for every commit in the feature branch, as `AGENTS.md` requires.

```bash
./tools/lint <changed files>
./tools/test-backend zerver.tests.test_api_tokens zerver.tests.test_api_token_scopes \
  zerver.tests.test_api_token_channels zerver.tests.test_app_connections \
  zerver.tests.test_api_token_rotation zerver.tests.test_api_token_admin
./tools/test-js-with-node
./tools/test-backend zerver.tests.test_openapi   # documentation and examples for new endpoints
```

Expected: all pass. The scope test (`test_api_token_scopes`) must fail if any `rest_path` operation lacks both a scope flag and an explicit exclusion (FR-009). The existing API suite must still pass unchanged (SC-008).

## 2. Scenario: scoped token for a script (User Story 1)

1. As a member, open Settings → Personal → API tokens & apps. Create a token named "Laptop backup script" with `messages:read` only and a 30-day expiry.
2. Expected: the secret is shown once with **Copy** and **Download zuliprc** (FR-056). Reopening the token shows only the last four characters (FR-006).
3. Call a message-reading endpoint with the token as the Basic-auth secret. Expected: success, and the message author is attributed to the member.
4. Try to send a message with the same token. Expected: refused with an authorization error; no message is sent (SC-002).
5. Try the same reading call with a token whose secret was revoked. Expected: refused with the same error a wrong API key gets (FR-008).

## 3. Scenario: channel-limited token (User Story 2)

1. Create a token limited to one channel the member belongs to.
2. Read messages across the organization. Expected: only that channel's messages; no direct messages (FR-011).
3. Post to a different channel. Expected: refused, nothing posted (FR-012).
4. Register a real-time event queue with the token and an empty narrow. Expected: only messages from the token's channel arrive (FR-015, D5).
5. Remove the channel from the token. Expected: the next request is refused for that channel (FR-014).

## 4. Scenario: one-click connection (User Story 3)

1. From a test client, `POST /api/v1/app_connection_requests` with `app_name`, `scopes: ["messages:read"]` and one accessible channel. Keep the `request_id` and `poll_secret`.
2. Poll with `X-Zulip-Poll-Secret`. Expected: `status: pending` and no token.
3. Open `connect_url` signed out. Expected: sign-in, then the consent page with app name, scopes, channel, expiry, and a **Connect** button (FR-019, FR-020).
4. Click **Connect**. Poll again. Expected: `status: approved` with a `zt_` secret, once.
5. Poll a third time. Expected: `status: claimed`, no secret (User Story 3 scenario 4).
6. The connection appears in Settings → Personal → Connected apps for the member. Disconnect it. Expected: the token stops working at once and the connection disappears (FR-037).

## 5. Scenario: administrator approval (User Story 4)

1. As a member without access to a private channel, start a request that includes that channel. Open the connect link. Expected: the item reads **Needs approval** and the button reads **Ask an administrator** (FR-019).
2. Click **Ask an administrator**. Expected: each administrator receives a Notification Bot direct message naming the requester and the app (FR-024).
3. As an administrator, open the organization's API tokens & apps page, then the Requests tab. Expected: app, requester, scopes, channels, expiry and rotation hook destination are shown (FR-027, User Story 4 scenario 3).
4. Approve. Expected: the requester receives a direct message; the app's next poll returns a token; the connection shows "approved by" the administrator and lists the requester (FR-022).
5. Decline a second request. Expected: poll returns `declined`, no token; the requester gets a direct message (User Story 4 scenario 5).
6. As a member who is neither requester nor approver, try to approve a request via the decision endpoint. Expected: refused (FR-021).

## 6. Scenario: extending a connection (User Story 7)

1. While a request is pending, `PATCH` it with an added scope using the poll secret. Expected: the consent page and Requests tab show the new version (FR-018).
2. After connecting, start a new request referencing the existing connection to add a scope. Approve it. Expected: the token gains the scope, keeps its secret, and the activity shows a `scopes_changed` event (FR-025).

## 7. Scenario: automatic rotation (User Story 5)

Requires a local HTTPS receiver that the hook role can reach through Smokescreen.

1. Turn on 30-day rotation with the receiver's `https` URL. Expected: the signing secret is shown once and saved (FR-028, FR-030).
2. Click **Send test delivery**. Expected: the status code and response body are shown; the token's secret does not change (FR-034).
3. Trigger a rotation (`POST /api/v1/api_tokens/{id}/rotate`). Expected: the receiver gets the payload in `rotation-hook.md`, with a valid `X-Zulip-Signature` (FR-030).
4. Use the old secret. Expected: still works. Advance the clock past 24 hours (or set `previous_secret_valid_until` in a test) and use the old secret again. Expected: refused (FR-029, FR-008).
5. Make the receiver fail. Expected: five retries at the scheduled times (research D11) and then a direct message to the token's user; each failure appears in activity (FR-032).
6. Make the receiver redirect once to another path that returns 200. Expected: delivery succeeds (FR-033).

## 8. Scenario: administrator visibility and revocation (User Story 6)

1. Create tokens and connections as two members. As an administrator, open the organization page. Expected: all of them appear with owner, requester, approver, scopes, channels, expiry and activity summary (FR-045, SC-007).
2. Revoke one. Expected: it stops working at once and the revocation appears in its Activity tab (FR-036).
3. Deactivate a member with live tokens. Expected: their tokens stop working at once; the administrator can still see them on the member's profile (FR-038, User Story 6 scenario 4).
4. Change a member's password. Expected: their scoped tokens are revoked; their Full access key still works (FR-038, Assumptions).
5. Open a token's Activity tab after several calls. Expected: endpoints called in the last 90 days with counts and IP addresses (FR-043, FR-044).

## 9. Scenario: limits and refusals

- Create a 51st active token as a member. Expected: refused with the limit message (FR-005).
- Create a token as a guest. Expected: refused regardless of `can_create_api_tokens_group` (FR-051).
- Start a connection request with an empty scope list and no channels. Expected: refused (edge case).
- Start a request with a 61-character name. Expected: refused (edge case).
- Save a rotation hook URL that uses `http`. Expected: saving is refused (FR-031).
- Start more than 20 connection requests in an hour for one organization. Expected: `429` (D19).

## 10. Visual checks

Use the `visual-test` skill to capture screenshots of the personal panel, the organization page with the Requests tab, and the consent page at desktop and narrow widths, in light and dark themes. Check that long channel names and the **Needs approval** label do not overflow (`.claude/rules/ui-testing.md`).

## Done when

- Every automated check in section 1 passes.
- Scenarios 2 to 9 behave as described.
- Screenshots for section 10 have been reviewed.
- The existing API test suite passes with no change (SC-008).
