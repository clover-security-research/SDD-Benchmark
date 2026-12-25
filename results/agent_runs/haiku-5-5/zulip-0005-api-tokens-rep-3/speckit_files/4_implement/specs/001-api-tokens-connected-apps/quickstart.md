# Quickstart: validating API Tokens & Connected Apps

**Feature**: `001-api-tokens-connected-apps` | **Date**: 2026-12-24

This is a run-and-check guide, not an implementation guide. Endpoint details are in
[contracts/](contracts/), entities in [data-model.md](data-model.md), and design
choices in [research.md](research.md).

The test module names below are the ones this plan proposes. They do not exist yet;
create them as the tasks in `tasks.md` require.

## Prerequisites

- A provisioned development environment: `./tools/provision`. If provision reports
  that it is out of date, run it. Do not pass `--skip-provision-check`.
- Start the server with `./tools/run-dev`. Development org: `http://zulip.zulipdev.com:9991`.
- Enable the feature for the development server through the operator setting
  (FR-060). It is off by default in beta until the security review is approved.
- Two users in one organization (a member and an administrator), a bot owned by the
  member, and a channel `#fleet-alerts` the member belongs to.
- Anonymous connection requests are limited per IP to 10 per hour and 50 per day
  (`connection_requests_by_ip` in `zproject/default_settings.py`). Each organization
  may hold at most 100 pending or needs-approval requests at a time (research R7).

## Scenario 1: scoped, channel-limited token (User Story 1, SC-001, SC-003, SC-004)

1. As the member, create a token named "Fleet dashboard" with `messages:read`,
   limited to `#fleet-alerts`, expiry 30 days (contracts/tokens-api.md, `POST /json/api_tokens`).
2. Confirm the secret is shown once, with Copy and Download zuliprc actions (FR-007, FR-009).
3. Close the screen, reopen the token, and confirm no secret is shown (FR-007).
4. Using the token as the Basic password, call `GET /api/v1/messages` for
   `#fleet-alerts` and for another channel and for direct messages. Only
   `#fleet-alerts` messages come back (FR-020, FR-021).
5. Try to send a message with the token. The request is refused and nothing is sent (FR-018).
6. Call `GET /api/v1/tokens/me`. It returns `scopes: ["messages:read"]` and the channel ID (FR-024).

Expected: all six steps pass. Time the flow for SC-001 (under 2 minutes).

## Scenario 2: existing keys are unchanged (User Story 2, FR-064, SC-008)

1. Note the member's Full access key. Call the API with it (send, read, events, upload).
2. Create a token, then regenerate the Full access key.
3. Confirm the token still works and the new Full access key works.
4. Confirm the old Full access key is refused (existing behavior).
5. Run the existing regression tests without changes: see "Verification" below.

## Scenario 3: connect an app with one click (User Story 3, SC-002)

1. Start a request anonymously: `POST /api/v1/connection_requests` with `app_name`,
   `scopes` and a channel the member can use (contracts/connection-requests-api.md).
   Keep `request_id` and `check_secret`.
2. Check before approval: `GET /api/v1/connection_requests/<id>` returns `pending` and no token.
3. Open `connect_url` signed out. Log in. The screen shows app name, scopes in plain
   words, channels and expiry (FR-030).
4. Click Connect. Check again with the check secret. The response includes the
   token once (FR-032, FR-033).
5. Check a third time. The status is `claimed` and no secret is returned (FR-033).
6. Confirm the connection appears under Connected apps with requester and approver (FR-035).

## Scenario 4: approval for missing access (User Story 4, FR-031, FR-036, FR-034)

1. As the member, request a connection that includes a private channel the member
   is not in. The screen marks it Needs approval and offers Ask an administrator.
2. An approver receives a Notification Bot direct message with a link (FR-036, FR-063).
3. The approver opens the Requests tab, sees the app, requester, scopes, channels,
   expiry and hook URL, and approves.
4. The app checks and receives the token. The connection shows "approved by" and
   "requested by" (FR-034, FR-035).
5. Repeat with decline. The app is told it was declined and gets no token (FR-033, FR-037).

## Scenario 5: rotation into a hook (User Story 5, SC-006)

1. Create a token with rotation every 1 day and an HTTPS hook URL. Save the signing
   secret shown once (FR-041).
2. Save an `http://` hook URL. Confirm saving is refused with an explanation (FR-039).
3. Click Send test delivery. Confirm the status code and bounded body are shown (FR-044).
4. Trigger rotation. The hook receives the new secret with a valid
   `X-Zulip-Signature` (contracts/rotation-hook.md). The old secret still works for
   24 hours and then is refused (FR-040, FR-008).
5. Point the hook at a failing endpoint. Confirm the retry schedule and the
   Notification Bot direct message after the last retry (FR-042).

## Scenario 6: administrator visibility and revocation (User Story 7, FR-048)

1. As an administrator, open the organization API tokens page. Confirm the member's
   token and connection are listed with owner, scopes, channels and expiry (FR-051).
2. Open the Activity tab. Confirm lifecycle events and sampled calls with IP
   addresses (FR-052).
3. Revoke the token. Its next request is refused with the invalid-key error (FR-050).
4. Deactivate the member. All their tokens stop at once. The user's profile lists them (FR-048, FR-053, SC-007).
5. Change a user's password. Their tokens are revoked (FR-048).

## Verification (run before each commit, and before the PR)

```bash
# Lint and type checks for changed files, including mypy
./tools/lint <changed files>

# New backend tests (proposed module names; see tasks.md)
./tools/test-backend zerver.tests.test_api_tokens zerver.tests.test_connection_requests \
  zerver.tests.test_api_token_rotation zerver.tests.test_api_token_channel_limits

# Existing regression tests for API keys and auth (SC-008, must pass unmodified)
./tools/test-backend zerver.tests.test_decorators zerver.tests.test_auth_backends \
  zerver.tests.test_rate_limiter zerver.tests.test_bots zerver.tests.test_settings

# Frontend changes
./tools/test-js-with-node
```

Read the output. If a test fails, report the output; do not weaken the test.

## UI verification

For every web change, use the `visual-test` skill (`.claude/skills/visual-test/SKILL.md`)
and the checklist in `.claude/rules/ui-testing.md`. Check the settings section, the
admin page, the connect screen, and the Requests tab in light and dark themes and
at narrow widths.

## Cross-check before beta

- Security review sign-off for the rotation hook and private-network delivery (spec
  Assumptions, research R10). Beta does not proceed without it.
- Scope-coverage test: every REST endpoint declares a scope or is marked full-access
  only (research R4). This test must be part of the backend test run.
