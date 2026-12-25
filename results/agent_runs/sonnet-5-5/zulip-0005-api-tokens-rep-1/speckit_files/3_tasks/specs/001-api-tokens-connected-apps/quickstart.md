# Quickstart: Validating API Tokens & Connected Apps

Runnable validation scenarios. Endpoint details are in [contracts/](./contracts/); fields in [data-model.md](./data-model.md). Run inside the Zulip dev environment (use `vagrant ssh -c '...'` if containerised).

## Prerequisites

```bash
./tools/provision            # if the tool says provisioning is outdated
./tools/run-dev              # dev server, https://zulip.localhost:9991 or http://localhost:9991
```

Log in as the development users `iago` (administrator), `hamlet` (member), `polonius` (guest) via `/devlogin`.

## Automated validation

```bash
./tools/test-backend zerver.tests.test_api_tokens \
  zerver.tests.test_api_token_scopes zerver.tests.test_api_token_requests \
  zerver.tests.test_api_token_rotation
./tools/test-backend zerver.tests.test_openapi zerver.tests.test_decorators
./tools/test-js-with-node
./tools/lint zerver web specs
```

Expected: all pass; `test_api_token_scopes` includes the check that every route declares an access type, and the leak test across message-reading routes (SC-003).

## Scenario 1 — scoped token (Story 1)

1. As hamlet: Settings → Connected apps → create token "demo", access *Read messages*, expiry 30 days. The secret appears once with Copy/Download; the list shows only the last four characters.
2. `curl -u hamlet@zulip.com:<secret> localhost:9991/api/v1/messages -d anchor=newest -d num_before=5` → success.
3. `curl -u hamlet@zulip.com:<secret> localhost:9991/api/v1/messages -d type=stream -d to=Denmark -d topic=t -d content=hi` → refused with `API_TOKEN_SCOPE`.
4. Revoke the token in the UI; repeat step 2 → "Invalid API key", same as a wrong key.
5. As polonius (guest): token creation is unavailable.

## Scenario 2 — channel limit (Story 2)

1. Create a read-only token limited to two channels. Fetch messages, search, and single-message lookup: only listed channels appear; a DM id returns an error.
2. Register an event queue with the token (no narrow, then with an attempted wider narrow): only listed-channel events arrive.
3. Remove one channel from the token; the next request against it is refused.
4. `GET /api/v1/api_tokens/current` shows name, access, channels, expiry.

## Scenario 3 — one-click connection (Story 3)

```bash
curl -X POST localhost:9991/api/v1/api_token_requests \
  -d app_name="Demo app" -d 'scopes=["read_messages"]'
# open connect_url as hamlet, click Connect
curl "localhost:9991/api/v1/api_token_requests/<request_id>?polling_secret=<secret>"
```

Expected: first poll after approval returns the key once; the next poll returns `claimed` with no key. A request older than 24 h is expired.

## Scenario 4 — ask an administrator (Story 4)

Request access to a private channel hamlet is not in; hamlet sees "Needs approval" and "Ask an administrator"; iago receives a DM from the notification bot, approves in Organization settings → API tokens → Requests; hamlet gets a DM; the connection shows "approved by iago"; the app's next poll yields the token.

## Scenario 5 — rotation (Story 5)

1. Start a throwaway HTTPS listener (or use the test's mocked destination); set rotation to 1 day, add its URL, save: signing secret shown once.
2. "Send test delivery" shows status and truncated response.
3. Force rotation: `./manage.py process_api_tokens` (after adjusting `next_rotation_at` in the shell). Check the signature with the contract's formula; both secrets work for 24 h.
4. Make the listener fail; run the command repeatedly with time advanced; after five failures the owner receives a DM. Saving an `http://` or private-address destination is rejected.

## Scenario 6 — administration (Story 6)

As iago: Organization settings → API tokens lists every token with owner, requester, approver, access, channels, expiry, last used, and Activity; revoke one. Deactivate a user with tokens: their tokens stop immediately and appear on their profile. Set maximum lifetime to 30 days and confirm new expiries are capped.

## Regression check (SC-005)

Existing API key calls, the terminal/mobile login paths, legacy incoming-webhook URLs and key regeneration behave identically; the existing `test_decorators`, `test_auth_backends`, `test_users` and webhook test suites pass unchanged.
