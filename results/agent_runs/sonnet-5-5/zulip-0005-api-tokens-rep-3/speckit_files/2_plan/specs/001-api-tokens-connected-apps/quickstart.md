# Quickstart: validating API Tokens & Connected Apps

Prerequisites: provisioned dev environment (`./tools/provision`), `./tools/run-dev` for manual checks. Contracts:
[contracts/](./contracts/); entities: [data-model.md](./data-model.md).

## Automated
```bash
./tools/lint zerver/models/api_tokens.py zerver/lib/api_token_*.py zerver/actions/api_tokens.py zerver/views/api_tokens.py zerver/views/connection_requests.py
./tools/test-backend zerver.tests.test_api_tokens_auth zerver.tests.test_api_tokens_scopes \
  zerver.tests.test_api_tokens_channels zerver.tests.test_connection_requests \
  zerver.tests.test_api_token_rotation zerver.tests.test_api_token_hooks \
  zerver.tests.test_openapi zerver.tests.test_decorators zerver.tests.test_event_queue zerver.tests.test_queue_worker
./tools/test-js-with-node
./tools/test-js-with-puppeteer   # settings + connect flow
./tools/run-mypy
```
Existing suites (SC-004) must pass unchanged, in particular `test_auth_backends`, `test_decorators`, `test_messages`, webhook tests.

## Manual end-to-end scenarios (dev server, user `hamlet`)
1. **US1**: Settings → API tokens → create `messages:read`, 30 days. Copy secret; `curl -u hamlet@zulip.com:zt_… .../api/v1/messages?anchor=newest&num_before=1` → 200; `POST /messages` → 403 `INSUFFICIENT_SCOPE`. Reopen list: only last four shown.
2. **US2**: Create a token limited to `#Denmark`; confirm other channels and DMs are absent from `GET /messages` (with `narrow` of `is:dm`, `search`), `GET /messages/{dm_id}` refused, `register`+`events` deliver only Denmark messages. Remove the channel; next call refused.
3. **US3/4**: `curl -X POST /api/v1/connection_requests -d app_name=demo -d 'scopes=["messages:read"]'`; open `connect_url` as hamlet → Connect → `claim` returns the secret once, then `claimed`. Repeat with a private channel hamlet isn't in → "Ask an administrator" → iago receives a DM, approves, token owned by iago with "approved by".
4. **US5**: enable 1-day rotation with a local receiver (add its network to `API_TOKEN_HOOK_ALLOWED_PRIVATE_NETWORKS` in dev settings); run `./manage.py process_api_tokens` after setting `next_rotation_at` in the past; verify signed payload, new secret works, old secret works until grace end, then `INVALID_API_KEY`. Confirm hooks to `127.0.0.1`/`169.254.169.254` are refused.
5. **US6**: as iago open Organization → API tokens; revoke a token; set max lifetime 30 days and verify capping; deactivate a user and check the token stops working; change password revokes tokens.
6. **US7**: create token expiring in 10 days; check receipt in the dev email log (`/emails`), run `process_api_tokens` with time shifted, confirm 7-day and 1-day reminders and that no email contains a secret.
7. Verify `API_TOKENS_ENABLED = False` hides everything while API keys work.

Expected outcomes follow the acceptance scenarios in [spec.md](./spec.md); UI checks follow `.claude/rules/ui-testing.md`.
