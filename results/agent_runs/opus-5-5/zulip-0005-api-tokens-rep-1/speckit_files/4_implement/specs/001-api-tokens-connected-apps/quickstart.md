# Quickstart: Validating API Tokens & Connected Apps

**Feature**: `001-api-tokens-connected-apps` | **Plan**: [plan.md](./plan.md)

This guide proves the feature works end to end in the Zulip development
environment. Interfaces are defined in [contracts/](./contracts/) and entities in
[data-model.md](./data-model.md); this guide does not repeat them.

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`). Run
  commands inside Vagrant/Docker if that's your setup.
- The dev server: `./tools/run-dev` (in the background). The examples use realm
  `zulip` at `http://localhost:9991` and dev users:
  - `iago@zulip.com` (administrator)
  - `hamlet@zulip.com` (member)
  - `polonius@zulip.com` (guest)
- Migrations applied (`./manage.py migrate`; provision does this).
- `API_TOKENS_ENABLED` is at its default, `True`.

Abbreviation: `H = hamlet@zulip.com`, `API = http://localhost:9991/api/v1`.

## 1. Automated test suites (primary verification)

```bash
./tools/lint zerver/ zproject/ web/src/ templates/
./tools/test-backend zerver.tests.test_api_tokens \
    zerver.tests.test_api_token_scopes \
    zerver.tests.test_api_token_channel_limits \
    zerver.tests.test_api_connection_requests \
    zerver.tests.test_api_token_rotation
./tools/test-backend zerver.tests.test_decorators zerver.tests.test_events \
    zerver.tests.test_event_queue zerver.tests.test_message_fetch \
    zerver.tests.test_upload zerver.tests.test_audit_log zerver.tests.test_openapi
./tools/test-js-with-node
```

**Expected**:
- Everything passes.
- `test_api_token_scopes` fails if any endpoint lacks a scope declaration
  (SC-003).
- The existing API-key, webhook, upload and event tests pass unchanged (SC-007).

Then run the full backend suite once before review (`./tools/test-backend`), with
`--coverage` to keep the new modules at 100% coverage.

## 2. Manual scenario: scoped token (US1)

1. Log in as Hamlet, open **Personal settings → API tokens** and create
   "Report script" with `messages:read`, expiring in 30 days.
   **Expected**: the secret is shown once with **Copy** and
   **Download zuliprc**. The list shows `…xxxx`, the scopes and the expiry.
2. `curl -u "$H:$TOKEN" "$API/messages?anchor=newest&num_before=5&num_after=0"`
   → `"result": "success"`.
3. `curl -u "$H:$TOKEN" -d type=stream -d to=Denmark -d topic=t -d content=x "$API/messages"`
   → 403 `MISSING_SCOPE`, and no message is sent.
4. `curl -u "$H:$TOKEN" "$API/users/me/api_key/regenerate" -X POST` → 403
   `MISSING_SCOPE` (FR-013).
5. `curl -u "$H:$TOKEN" "$API/api_tokens/me"` → the token's name, scopes, null
   channels and expiry (FR-014).
6. Reload settings. The secret is not retrievable; only the last 4 characters
   are shown.
7. Use the Full access key from **Account & privacy** with the same `curl`
   calls. Everything works as before (FR-010).

## 3. Manual scenario: channel-limited token (US2)

1. Create a token with `messages:read` + `messages:send`, limited to `Verona`.
2. **Expected**:
   - `GET /messages` with no narrow → only Verona messages.
   - `GET /messages?narrow=[{"operator":"is","operand":"dm"}]` → no messages.
   - `GET /messages/{id}` for a DM or a Denmark message ID → "Invalid message(s)".
   - `POST /messages` to Denmark or as a DM → refused.
   - `POST /register` → `unread_msgs.pms == []`,
     `recent_private_conversations == []`, and `subscriptions` contains only
     Verona.
   - `GET /events` on that queue while Iago DMs Hamlet and posts in Denmark and
     in Verona → only the Verona message event arrives.
   - Polling that queue with Hamlet's Full access key → `BAD_EVENT_QUEUE_ID`.
3. Remove Verona from the token in the UI. The next `GET /messages` returns
   nothing, and the event queue is gone (`BAD_EVENT_QUEUE_ID`).
4. Use the token as `api_key=` on an incoming webhook URL whose `stream=Denmark`
   → refused. With `stream=Verona` → delivered.

## 4. Manual scenario: connect an app (US3, US4)

1. `curl -X POST "$API/connection_requests" -d app_name="Dashboard" -d 'scopes=["messages:read"]'`
   → `request_id`, `poll_secret` and `connect_url`.
2. `curl -X POST "$API/connection_requests/$RID/claim" -d poll_secret=$PS`
   → `pending`.
3. Open `connect_url` as Hamlet. The page shows the app name with the
   "not verified" notice and the plain-language scopes. Click **Connect**.
4. Claim → `approved` with a secret, once. Claim again → `claimed`.
5. Repeat with a request for `users:manage`:
   - Hamlet sees **Needs approval** and **Ask an administrator**.
   - Iago receives a Notification Bot DM.
   - While Iago has the Requests tab open, `PATCH` the request to add a scope.
     Iago's **Approve** fails with "request changed" and the request
     re-renders.
   - Iago approves the new version. Hamlet is notified. The claim returns a
     token whose user is Iago, and Hamlet's **Connected apps** shows it as
     "approved by Iago" with only **Disconnect** available.
6. Try `curl -X POST "$API/connection_requests/$RID/claim" -d poll_secret=wrong`
   → a 404 identical to one for an unknown ID.

## 5. Manual scenario: admin visibility and revocation (US5)

1. As Iago, open **Organization settings → API tokens**. Hamlet's tokens are
   listed with no secrets. Open **Activity**: created, used and other entries
   appear.
2. Revoke one. The next `curl` with it → 401 `INVALID_API_KEY`.
3. Deactivate Hamlet (or change his password). All his tokens → 401. His profile
   (manage-user tab) still lists the tokens for Iago.
4. **Organization settings → Administrative actions** (audit log) shows token
   created, approved and revoked, and no usage or rotation entries.

## 6. Manual scenario: rotation (US6)

Run a local HTTPS receiver (e.g. a small Python `http.server` behind a
self-signed certificate, or a request-capture service). In development there is
no Smokescreen, so the SSRF behaviour is covered by the automated tests that
mock `OutgoingSession` and the proxy refusal.

1. Edit a token: rotate every 1 day with the hook URL. The signing secret is
   shown once. **Send test delivery** shows success and the status code, and
   the payload has `"test": true` and no real secret.
2. A non-`https` hook URL is refused.
3. Move `next_rotation_at` to the past (`./manage.py shell`) and run
   `./manage.py process_api_tokens`. The receiver gets a signed payload; check
   the HMAC with the signing secret. The old secret still works, and the new one
   works.
4. Move time forward 24 h (the tests use `time_machine`). The old secret → 401.
5. Point the hook at a failing URL and run the command repeatedly with times
   advanced through the backoff schedule. After the 6th attempt Hamlet gets a
   Notification Bot DM.

## 7. Bots (US7) and settings

1. As Hamlet, create a `messages:send` token for one of his bots, limited to
   `Verona`. Sending works as the bot, and only to Verona.
2. As Othello (a member who doesn't own Hamlet's bot), `POST /api_tokens` with
   that `bot_id` → 403. Administrators are allowed, matching
   `access_bot_by_id`.
3. Set **Maximum API token lifetime** to 90 days. Creating a 365-day token →
   400 `EXPIRY_EXCEEDS_REALM_MAXIMUM`.
4. As Polonius (guest): no API tokens section, the connect page says
   "not available", and `POST /api_tokens` → 403.
5. Set `API_TOKENS_ENABLED = False` in `zproject/dev_settings.py` and restart.
   Tokens → 401, the UI section is hidden, and the Full access key still works.

## 8. UI verification

Use the `/visual-test` skill on each surface in [contracts/ui.md](./contracts/ui.md):
light and dark themes, narrow window, long token and app names, and empty lists.
