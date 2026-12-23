# Quickstart: Validate API Tokens and Connected Apps

This guide defines end-to-end validation for the implementation. The endpoints and tests referenced below are to be added during implementation; the exact test module names can follow the final code layout. Run commands from the Zulip repository root in its provisioned development environment.

## Prerequisites

- Provisioned Zulip development environment, database, and Redis/queue services.
- Feature setting `ENABLE_API_TOKENS` enabled for the test server; production/default configuration remains disabled until rollout.
- Test organization with one regular member, one administrator, a second member who can subscribe to a private channel, and a bot owned by the regular member.
- Test channels: one channel accessible to the token owner, one channel outside the selected allowlist, and one direct-message conversation.
- For rotation delivery validation, a local HTTPS callback fixture that accepts requests, verifies the configured HMAC signature, and can simulate success, timeout, retryable status, and unsafe destination rejection.

## API design review

The implementation self-review checked endpoint naming, authentication, error
semantics, response schemas, feature-gate behavior, and compatibility with
existing API-key clients. `tools/check-openapi.ts` and the OpenAPI argument test
passed, and the changelog entry records the additive endpoint and compatibility
behavior. No independent API design reviewer was available. The review outcome
is therefore **self-reviewed; external API design approval pending**. The API
design is not approved for release until that review occurs.

## Implemented endpoint names

- `GET` and `POST /users/me/api_tokens`
- `GET`, `PATCH`, and `DELETE /users/me/api_tokens/{token_id}`
- `POST /users/me/api_tokens/{token_id}/rotate`
- `POST /users/me/api_tokens/{token_id}/test_delivery`
- `GET /realm/api_tokens`, `GET /realm/api_tokens/policy`, and
  `PATCH /realm/api_token_policy`
- `GET /realm/api_tokens/{token_id}/activity` and
  `DELETE /realm/api_tokens/{token_id}`
- `GET /realm/connected_apps` and
  `DELETE /realm/connected_apps/{connected_app_id}`
- `POST /connected_apps/requests`, `GET` and `POST
  /connected_apps/requests/{request_id}`, and `POST
  /connected_apps/requests/{request_id}/claim`
- Add `connected_app_id` to `POST /connected_apps/requests` to request
  additional access for an existing connection. The approval extends the
  existing token without rotating its secret.
- Browser approval page: `/connected_apps/approve/{request_id}`

## Validation scenarios

### 1. Scoped token creation and live authorization

1. Create a token for the member with `messages:read` and `messages:send`, restricted to the allowed test channel, and an expiry within the organization policy.
2. Confirm creation returns a secret once and token list/detail responses contain metadata only.
3. Use the credential through ordinary API-key basic authentication to read and send in the allowed channel.
4. Try history/search, send, reactions, upload/download, channel metadata, user administration, and organization administration outside selected scopes; each must be denied with a stable scope error.
5. Try reading or sending in the unselected channel and in a direct message; both must be denied.
6. Register for real-time events and verify only selected-channel messages arrive; no DM or unselected-channel events arrive.
7. Remove the token owner's membership from the allowed channel and retry; access is denied immediately.

**Expected**: The token's effective grant is the intersection of the declared scopes, selected channels, and current account permissions. Existing full-access API-key requests in the same fixture still work unchanged.

### 2. App approval, mutation, and one-time claim

1. Create an app connection request with app name, requested scope/channel set, and expiry. Save the returned app-held request secret and open its browser approval URL in a separate authenticated browser session.
2. Verify the approval page shows current app/request details. Change requested access from the app client and confirm the page reflects the changed request.
3. Have a user with insufficient access request elevated approval. Verify the request appears to configured approvers and the user receives the pending notification.
4. Approve as an eligible administrator. Verify requester notification and the owner/requester/approver relationships in the connection inventory.
5. Claim from the app using the request secret. Verify it returns the credential once; a second claim reports `already_claimed` and has no credential.
6. Race two claim requests and confirm exactly one receives a credential. Attempt claim with the public request id only or a wrong app secret and confirm rejection.
7. Update a pending request and ensure an earlier decision cannot approve stale access. Advance time beyond 24 hours and confirm unresolved requests cannot be claimed.
8. For an existing connection, request additional access, approve it, then confirm the existing credential remains valid and gains only the approved access.

**Expected**: Only the latest reviewed access can be approved, elevated credentials belong to the approver, and credential disclosure happens at most once through app claim.

### 3. Limits, expiry, rotation, and account lifecycle

1. Create tokens up to the human limit and bot limit, then attempt one more token for each account.
2. Set a maximum organization lifetime and attempt creation/update beyond it; verify effective expiry is capped or the request receives the documented policy error.
3. Manually rotate a token and verify the replacement secret is returned once and the old secret remains valid for 24 hours.
4. Revoke a token, disconnect an app, change the credential owner's password, deactivate an owner, and expire a token. Verify every credential stops authenticating on its next request.
5. Verify direct-message approval notifications, activity sampling, retention cleanup, and disconnect purge behavior.

Scheduled rotations and callback retries run from the
`process_api_token_rotations` management command, scheduled every five minutes.
The `send_api_token_expiry_reminders` and `clean_api_token_activity` commands
run daily. Callback destinations are rechecked for public DNS addresses before
each request; redirects are disabled, response bodies are capped at 8 KiB, and
callback requests use bounded timeouts. Creation receipts and seven-day and
one-day expiry reminders are sent by email. The admin user profile view exposes
active tokens and connected apps to organization administrators.

**Expected**: Lifecycle operations are safe under worker retries and concurrent changes, and no invalid or stale credential can authenticate.

## Automated checks

The implemented focused backend suites are:

```bash
./tools/test-backend zerver.tests.test_api_tokens zerver.tests.test_connected_apps zerver.tests.test_api_token_notifications zerver.tests.test_decorators zerver.tests.test_server_settings zerver.tests.test_messages zerver.tests.test_events zerver.tests.test_upload zerver.tests.test_email_notifications
./tools/test-backend zerver.tests.test_openapi.OpenAPIArgumentsTest.test_openapi_arguments
./tools/test-js-with-node
./tools/test-js-with-puppeteer settings.test.ts connected_apps.test.ts admin.test.ts
./tools/lint <changed paths>
```

`settings.test.ts`, `connected_apps.test.ts`, and `admin.test.ts` exercise their
feature-specific browser paths when `ENABLE_API_TOKENS` is enabled; they skip
those interactions when the server-level gate is off. All three browser suites
passed with the feature gate enabled. The gate remains disabled by default.

The focused backend run passed 395 tests, including token rotation workers,
expiry reminders, account lifecycle, event filtering, and legacy API-key
regressions. The complete Node suite and OpenAPI argument test passed. The three
Puppeteer suites passed with the gate enabled. The focused lint run passed, and
`makemigrations --check --dry-run` reported no changes. Gitlint also reported
that this worktree has no
`refs/remotes/upstream/main` reference for its comparison.

Use the exact focused test module names and Puppeteer selector supported by the implemented suite; do not substitute a full test run for these targeted security scenarios. Before rollout, verify the feature remains unavailable with the server setting off and legacy API keys continue to pass the existing API-key tests.

See the [data model](data-model.md) for persisted state and [REST contract](contracts/rest-api.md) for request/claim and authorization semantics.
