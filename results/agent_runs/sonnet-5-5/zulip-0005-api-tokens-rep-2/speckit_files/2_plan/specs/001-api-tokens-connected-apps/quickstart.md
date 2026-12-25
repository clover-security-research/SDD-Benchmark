# Quickstart: validating the feature

Prerequisites: provisioned dev environment (`./tools/provision`), `./tools/run-dev`.

1. **Automated**: `./tools/test-backend zerver.tests.test_api_tokens zerver.tests.test_decorators zerver.tests.test_events zerver.tests.test_openapi`, `./tools/test-js-with-node`, `./tools/lint`.
2. **Scoped token (US1)**: in Settings → API tokens create a `messages:read` token (30 days). Then:
   `curl -u iago@zulip.com:zt_… localhost:9991/api/v1/messages?anchor=newest\&num_before=5` succeeds;
   `curl -u … -d type=stream -d to=Denmark -d topic=t -d content=x localhost:9991/api/v1/messages` is refused.
3. **Channel limit (US2)**: create a token limited to one channel; confirm DMs and other channels are
   absent from `/messages`, `/messages/{id}`, search, and `/events` (register with no narrow).
4. **Connect (US3/4)**: `curl -d app_name=Demo -d 'scopes=["messages:read"]' localhost:9991/api/v1/api_token_requests`, open the `connect_url` as a user, click Connect, then poll twice: token once, then `claimed`. Repeat with a private channel the user cannot access and approve as an administrator.
5. **Rotation (US5)**: run a local HTTPS receiver, add it to Smokescreen `allow_ranges` (dev: setting override), set interval 1 day, run `./manage.py process_api_tokens --once` after moving `next_rotation_at`; verify signature, 24-hour grace, and that `https://127.0.0.1` and `169.254.169.254` hooks are refused (SC-010).
6. **Lifecycle (US7)**: deactivate or change the password of a user with tokens; all fail immediately and show on the admin profile view.
7. **Regression (SC-006)**: existing API-key, mobile, and webhook tests pass unchanged.
