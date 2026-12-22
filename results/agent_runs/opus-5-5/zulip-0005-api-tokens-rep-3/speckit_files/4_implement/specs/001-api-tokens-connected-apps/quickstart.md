# Quickstart: Validating API Tokens & Connected Apps

**Feature**: `001-api-tokens-connected-apps` | **Plan**: [plan.md](./plan.md)

This is a validation guide: how to prove the feature works end-to-end in the Zulip development environment. Endpoint shapes are in [contracts/](./contracts/); fields in [data-model.md](./data-model.md).

## Prerequisites

- A provisioned Zulip development environment (`./tools/provision`), run inside Vagrant/Docker if that's how the environment is set up.
- Dev server running: `./tools/run-dev` (realm `zulip` at `http://localhost:9991`; test users such as `iago@zulip.com` (admin), `hamlet@zulip.com` (member), `polonius@zulip.com` (guest)).
- `API_TOKENS_ENABLED = True` (default) in `zproject/dev_settings.py`/default settings.
- `curl` and `jq` on the host.

Throughout, `SITE=http://localhost:9991`.

## 1. Automated tests (run first)

```bash
./tools/test-backend zerver.tests.test_api_tokens \
                     zerver.tests.test_api_token_scopes \
                     zerver.tests.test_api_token_channel_limits \
                     zerver.tests.test_api_token_requests \
                     zerver.tests.test_api_token_rotation
./tools/test-backend zerver.tests.test_events zerver.tests.test_event_system \
                     zerver.tests.test_decorators zerver.tests.test_openapi \
                     zerver.tests.test_realm zerver.tests.test_audit_log
./tools/test-backend --coverage           # before finalizing; must keep 100% on new files
./tools/test-js-with-node
./tools/lint
```

Expected: all pass, unchanged existing tests included (SC-007). Key assertions to look for:

- `test_every_endpoint_has_token_policy` fails if any `rest_path` route/method lacks a policy (FR-010).
- Channel-limit leak tests iterate every endpoint marked `channel_limit_aware` (SC-003).
- Escalation tests: approver lacking channel; requester trying `PATCH`/`rotate` on elevated connection; update request without current secret (SC-004).

## 2. Personal scoped token (US1)

1. Log in as Hamlet → **Settings → Personal → API tokens & apps → New token**. Name "Report script", scope *Read messages*, expiry 30 days → **Create**. Copy the `zt_…` secret shown once; reload: secret not shown, list shows last 4 characters and "never used".
2. Use it:

```bash
TOKEN=zt_...; EMAIL=hamlet@zulip.com
curl -sSu "$EMAIL:$TOKEN" "$SITE/api/v1/messages?anchor=newest&num_before=5&num_after=0" | jq .result   # "success"
curl -sSu "$EMAIL:$TOKEN" -X POST "$SITE/api/v1/messages" \
  --data-urlencode type=stream --data-urlencode to=Denmark --data-urlencode topic=t --data-urlencode content=hi | jq
# 403 {"code": "MISSING_TOKEN_SCOPE", "scope": "send_messages", ...}
curl -sSu "$EMAIL:$TOKEN" -X POST "$SITE/api/v1/users/me/api_key/regenerate" | jq .code   # MISSING_TOKEN_SCOPE (FR-011)
curl -sSu "$EMAIL:$TOKEN" "$SITE/api/v1/api_tokens/current" | jq                     # own details only
```

3. Revoke it in the UI, then repeat the first `curl`: `401 Invalid API key` (FR-008, SC-005).
4. Confirm Hamlet's Full access key (Settings → Account & privacy → **Full access key**) still works for both calls (FR-012).
5. As Polonius (guest): the **New token** button is absent and `POST /json/api_tokens` is refused.

## 3. Channel limits (US2)

Create a token for Hamlet with *Read messages* + *Send messages* + *Download files*, limited to `Denmark`.

- `GET /api/v1/messages` without a narrow returns only `Denmark` messages; `GET /api/v1/messages/<id of a Verona or DM message>` → `"Invalid message(s)"`.
- Sending to `Verona` or a DM → refused, nothing delivered.
- `POST /api/v1/register` without `narrow`, then send a DM to Hamlet and a message to `Verona` from another user; `GET /api/v1/events` receives neither; a message to `Denmark` is received.
- Remove `Denmark` from the list in the UI; the next `GET /events` returns `BAD_EVENT_QUEUE_ID` and the next `GET /messages` returns no `Denmark` messages.
- `GET /api/v1/users` with this token → `403` "not available to channel-limited API tokens".

## 4. Connected app with one click (US3)

```bash
R=$(curl -sS -X POST "$SITE/api/v1/api_token_requests" \
  --data-urlencode app_name="Dashboard" --data-urlencode 'scopes=["read_messages"]' \
  --data-urlencode 'channels=["Denmark"]')
echo "$R" | jq; ID=$(echo "$R" | jq -r .request_id); PS=$(echo "$R" | jq -r .poll_secret)
curl -sS -X POST -H "Authorization: Bearer $PS" "$SITE/api/v1/api_token_requests/$ID/claim" | jq   # pending
curl -sS -X POST -H "Authorization: Bearer wrong" "$SITE/api/v1/api_token_requests/$ID/claim" | jq # 401
```

Open `connect_url` in a logged-out browser → login → connection screen showing "not verified" app name, plain-language scope, channel → **Connect**. Claim again → `approved` with secret; claim a third time → `claimed`, no secret. The app appears under **Connected apps**.

Version binding: open the connect screen, then `PATCH` the request (add a scope) with the poll secret, then click **Connect** → "This request changed — review it again".

## 5. Ask an administrator (US4)

As Hamlet (not subscribed to a private channel, e.g. one Iago creates and joins), start a request for that channel; on the screen click **Ask an administrator**. Iago receives a Notification Bot DM; **Organization settings → API tokens & apps → Requests** lists it. Approve as Iago → the claim returns a token whose `email` is Iago's; Hamlet sees "approved by Iago" and can rename/disconnect, but `PATCH` of channels and `POST …/rotate` as Hamlet are refused. Repeat with an admin who is *not* subscribed to the channel → approval refused (FR-026).

## 6. Rotation delivery (US5)

1. Run a local https receiver (e.g. a test endpoint the dev environment can reach) and add its address to the operator allow-list in `/etc/zulip/zulip.conf` `[http_proxy] allow_addresses` if it is private.
2. On a token, enable rotation every 1 day with that destination; store the signing secret shown once.
3. **Send test delivery** → UI shows status code and success; receiver gets `api_token.test` with a fake secret and a valid `X-Zulip-Signature`.
4. Force a rotation: `./manage.py process_api_tokens` after setting `next_rotation_at` in the past (via `./manage.py shell`) → receiver gets `api_token.rotated`; new secret works, old secret works, and after moving `previous_secret_valid_until` into the past, old secret → 401.
5. Destinations `http://…`, `https://127.0.0.1/`, `https://169.254.169.254/` are rejected on save; a destination returning `302` reports `redirect_not_followed`.

## 7. Admin visibility and lifecycle (US6)

- As Iago, **Organization settings → API tokens & apps** lists tokens of all users without secrets; open **Activity**; revoke Hamlet's token → Hamlet's next request 401, Hamlet's list shows "revoked by Iago".
- Deactivate a user with tokens (`/json/users/<id>` DELETE) → their tokens fail immediately; their profile still lists them for admins.
- Change Hamlet's password → his tokens are revoked; Full access key unaffected.
- Set maximum lifetime to 30 days → existing 365-day tokens now expire ≤ 30 days from now.
- `./manage.py shell`: `RealmAuditLog.objects.filter(event_type__in=[…API_TOKEN_*…])` contains created/approved/revoked entries, which remain after the token row is cleaned up.

## 8. Feature switch

Set `API_TOKENS_ENABLED = False` in `zproject/dev_settings.py`, restart `run-dev`: token secrets → 401, token UI sections hidden, token endpoints return "API tokens are disabled on this server.", Full access keys work.

## 9. Performance spot-check (SC-008)

```bash
./tools/test-backend zerver.tests.test_api_tokens.ApiTokenQueryCountTest
```

Asserts token authentication adds a bounded number of queries (target: ≤ 2 more than an uncached Full access key request, no per-request write except hourly usage samples).
