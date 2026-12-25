# Quickstart: Validating API Tokens & Connected Apps

How to check that the feature works from end to end. Details are in the [REST API](contracts/rest-api.md), [scope](contracts/scopes.md), [hook](contracts/rotation-hook.md) and [web interface](contracts/web-ui.md) contracts.

## Setup

```bash
./tools/provision
./tools/run-dev      # http://localhost:9991; also starts process_api_tokens
```

Sign in as Iago (administrator), Desdemona (owner) and Hamlet (member) in separate browser profiles.

The development environment doesn't use the outgoing proxy, so address filtering (US6 scenarios 4 and 5) must be checked in automated tests and on a production-style install.

## Automated tests

```bash
./tools/test-backend zerver.tests.test_api_tokens zerver.tests.test_api_token_scopes \
    zerver.tests.test_api_token_channels zerver.tests.test_api_token_events \
    zerver.tests.test_token_requests zerver.tests.test_api_token_rotation
./tools/test-backend zerver.tests.test_decorators zerver.tests.test_event_queue \
    zerver.tests.test_events zerver.tests.test_openapi zerver.tests.test_audit_log \
    zerver.tests.test_import_export zerver.webhooks
./tools/test-js-with-node
./tools/lint
```

The second command covers existing behavior (SC-011); it must pass without changing expectations for Full access keys.

## Scenarios

### 1. Scopes (US1)

1. As Hamlet, create a token with only `messages:read`. Copy the secret.
2. Read, then send:

   ```bash
   curl -sSu "$EMAIL:$TOKEN" -G http://localhost:9991/api/v1/messages \
       -d anchor=newest -d num_before=5 -d num_after=0
   curl -sSu "$EMAIL:$TOKEN" http://localhost:9991/api/v1/messages \
       -d type=stream -d to='"Verona"' -d topic=test -d content=hi
   ```

   **Expect**: messages, then `403` `API_TOKEN_SCOPE_REQUIRED` naming `messages:send`.
3. Repeat the read as `POST` with `method=DELETE` on a message. **Expect**: `403`.
4. Call `/api/v1/tokens` and `/api/v1/bots`. **Expect**: `403` `API_TOKEN_NOT_ALLOWED`.
5. Revoke the token and read again. **Expect**: `401` `INVALID_API_KEY`; Hamlet's Full access key still works.

### 2. Channel limits (US2)

1. Create a token limited to `#Verona` with `messages:read` and `messages:send`.
2. Register with no narrow, then poll `/events` in a loop.
3. From another account: post, edit, react and delete in `#Verona`, in `#Denmark`, and in a direct message to Hamlet. Move a message from `#Verona` to `#Denmark`.

   **Expect**: only the `#Verona` activity, and a deletion for the moved message. The register response has no direct message, unread or other channel data.
4. Try a direct message, a post to `#Denmark`, and a post to a channel that doesn't exist. **Expect**: the same `403` for all three.
5. While polling, remove `#Verona` from the token. **Expect**: `BAD_EVENT_QUEUE_ID`; after registering again, nothing is delivered.
6. Poll the queue with another of Hamlet's tokens, and with Hamlet's session. **Expect**: refused.

### 3. Connecting an app (US3)

1. Start a request with `POST /api/v1/token_requests`, no credentials.
2. Open `connect_url` signed out. **Expect**: sign-in, then the review page. Claim: `pending`.
3. Update the request from the app, then click **Connect** in the page already open. **Expect**: refused, and the new version shown.
4. Click **Connect** and claim twice. **Expect**: the secret once, then `claimed`.

### 4. Administrator approval (US4)

1. Request a private channel that Iago is in and Hamlet isn't. As Hamlet, click **Ask an administrator**.
2. **Expect**: Iago gets one Notification Bot message. Desdemona, if not in the channel, sees **Approve** unavailable.
3. Approve as Iago and claim. **Expect**: the app reads only that channel, and never Iago's direct messages.
4. As Hamlet, try each action in the requester column of the [permission table](data-model.md#who-can-do-what-to-a-token), in the interface and the API. **Expect**: no secret and no wider access.

### 5. Administration (US5)

1. As Iago, view all tokens and one token's **Activity**. **Expect**: sampled endpoints without parameters.
2. Use a token with `users:manage` to change a role. **Expect**: the `RealmAuditLog` row has `acting_api_token_id`.
3. Deactivate Hamlet. **Expect**: the connection from scenario 4 listed and preselected; Hamlet's tokens fail at once and are still listed on the profile.
4. Disconnect an app and include history. **Expect**: its activity is still there.

### 6. Rotation (US6)

1. Run an `https` receiver that records requests, and set it as the hook for a token.
2. Click **Send test delivery**. **Expect**: a valid signature and no usable secret.
3. Rotate. **Expect**: both secrets work. After 24 hours (use `time_machine` in tests), only the new one.
4. Make the receiver return `500`, then rotate automatically. **Expect**: 6 attempts with identical bodies, a Notification Bot message, and the original secret still working.

### 7. Changing access (US7)

1. From the connected app, request another scope with its token and `connection_id`. **Expect**: old and new access side by side; after **Allow**, the same secret has the new scope.
2. Repeat with a different valid token. **Expect**: the same `401` as for a nonexistent connection.

## Before calling it done

- No `zt_`, `zts_` or poll secret in `/var/log/zulip/`, the nginx access log, `/emails`, or a realm export. Include a webhook call with the token in its URL.
- Query counts for Full access key requests are unchanged.
- Settings and the connect page checked with the `visual-test` skill: light and dark themes, narrow widths, long names, and names containing Markdown or HTML.
- Usability (SC-001), beta approval times (SC-010) and support tickets (SC-012) are measured after release and can't be validated here.
