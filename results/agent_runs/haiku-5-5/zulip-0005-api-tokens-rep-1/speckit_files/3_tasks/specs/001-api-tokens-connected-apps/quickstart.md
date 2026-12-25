# Quickstart: Validating API Tokens & Connected Apps

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/](contracts/)

This guide shows how to run the feature end-to-end in a development server and what each
scenario should produce. It refers to the contracts for exact fields and error codes, and to the
spec for requirement numbers.

## Prerequisites

- A provisioned Zulip development environment: `./tools/provision`. If the tools report that
  provisioning is outdated, run `./tools/provision`. Do not skip the check.
- For UI checks, the visual-test skill (`.claude/skills/visual-test/SKILL.md`).
- Two accounts in one organization: a member, and an administrator. Optionally a bot and a
  guest.
- A private channel the member is not in, and a public channel `#fleet-alerts` and `#builds`.

## Start the server

```bash
./tools/run-dev
```

Visit the development organization in a browser and sign in as the member.

## Scenario 1: Scoped personal token (US1)

1. Open the API tokens settings page. Create a token named `Dashboard` with `messages:read` and a
   30-day expiry.
2. Confirm the secret is shown once with **Copy** and **Download zuliprc**, and that the list shows
   only the last four characters.
3. Reload the page. Confirm no action reveals the full secret.
4. With the token, read messages through `/api/v1/messages` (succeeds).
5. With the same token, send a message (refused with the scope error in contracts/rest-api.md,
   and nothing is sent).

**Expected**: read succeeds, send is refused, no message is created by the refused request.

## Scenario 2: Channel limits (US2)

1. Create a token with `messages:read` and `messages:send`, limited to `#fleet-alerts`.
2. Post in `#fleet-alerts` and in `#builds` as the member.
3. Read history with the token. Only the `#fleet-alerts` message is returned. No direct message is
   returned, even when one exists.
4. Post to `#fleet-alerts` with the token (sent). Post to `#builds` or to a direct message
   (refused).
5. Open an event queue with the token and post in both channels. Only the `#fleet-alerts` event
   is delivered.
6. Remove `#fleet-alerts` from the token's channel list: confirm the change applies on the next
   request without rotating the secret.

**Expected**: every refusal happens before anything changes. The per-handler channel matrix,
defined in tasks.md, passes.

## Scenario 3: One-click connection (US3)

1. Start a request with a test app: `POST /api/v1/connection_requests` with `messages:read` on
   `#fleet-alerts` (contracts/connection-flow.md). Keep the returned poll secret.
2. Poll before approval. Confirm the response is `pending` with no token.
3. Open the `connect_url` signed in as the member. Confirm the app name, scopes, channels and
   expiry are shown before approval.
4. Click **Connect**. Poll again. Confirm the app receives the token once.
5. Poll a third time. Confirm the response is `claimed` with no token.
6. Confirm the connection is listed under **Connected apps**.

**Expected**: no key was copied by hand. The timing target is under 60 seconds (SC-003).

## Scenario 4: Approval (US4)

1. As the member, start a request needing the private channel the member is not in. Open the
   connect link.
2. Confirm the item is marked **Needs approval** and the button reads **Ask an administrator**.
3. Click it. Confirm every approver receives a direct message from Notification Bot.
4. As the administrator, open the Requests tab, check the details, approve.
5. Poll as the app. Confirm it receives a token whose owner is the administrator and whose access
   includes the private channel.
6. As the member, confirm the connection shows as approved by the administrator.

**Expected**: a member who is not an approver is refused on the Requests tab and its data.

## Scenario 5: Rotation (US5)

1. Turn on 1-day rotation for a token with an `https` hook address pointing at a local test
   receiver. Confirm `http` is refused on save.
2. Send a test delivery. Confirm the status code and response body are shown.
3. Advance the scheduler (or use the test clock in the test suite) to the rotation time.
4. Confirm the receiver gets a new secret with a valid signature (contracts/rotation-hook.md).
5. Confirm both old and new secrets work until the 24-hour window ends, and only the new one works
   afterwards.

**Expected**: each rotation delivers once. Redirects count as success only when the final response
is successful.

## Scenario 6: Visibility and revocation (US6)

1. As the administrator, open the organization's API tokens page. Confirm every token and
   connection is listed with owner, requester and approver.
2. Open a token's Activity tab. Confirm creation, approval, rotation and revocation are listed,
   and endpoint activity shows IP addresses.
3. Revoke the token. Confirm the next request with it is refused with the same error as a wrong
   key, and the token disappears from lists.

**Expected**: revocation is immediate. Lifecycle events do not appear in the organization audit
log (FR-055).

## Scenario 7: Lifecycle (US8)

1. Create a token expiring in one hour, then advance the test clock past expiry. Confirm refusal.
2. Deactivate a user with an active token. Confirm the token is refused immediately.
3. Change the user's password. Confirm all their tokens are refused.
4. Set the organization maximum lifetime to 90 days. Confirm a longer expiry or no expiry is capped.

## Scenario 8: Compatibility (US1, FR-061, SC-008)

1. Use an existing full access key from a bot and from a user to read and send messages.
2. Regenerate a user's key. Confirm tokens are unaffected (FR-060).
3. With `API_TOKENS_ENABLED = False`, confirm token authentication is refused and full access keys
   still work.

## Automated checks

```bash
./tools/lint <changed files>
./tools/test-backend zerver.tests.test_api_tokens
./tools/test-js-with-node
```

Tests for each phase are listed in tasks.md. The channel-limit matrix, the scope-declaration
completeness test and the OpenAPI tests must pass before merge.
