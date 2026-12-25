# Contract: Token authentication, scopes and token endpoints

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md)

This is the external contract for API clients. The public API reference is generated from
`zerver/openapi/zulip.yaml`. Each change to it is double-entry logged as described in
`.claude/rules/api-changelog.md`. This file is the design source for those entries.

## 1. Authentication

Token secrets are accepted anywhere an API key is accepted today (FR-007), with the same HTTP
Basic format:

```text
Authorization: Basic base64("<owner email>:zt_<40 alphanumeric characters>")
```

- The existing key-based forms keep working unchanged (FR-061).
- A token request is accepted only on `/api` paths. Web-session (`/json`) requests never use
  tokens.
- The `key` parameter of incoming webhook URLs accepts token secrets (FR-007), subject to the
  owner's and token's scopes.
- A token whose owner email does not match the owner is refused, the same as a wrong key.

### Error behavior

Each of these returns the same response as a wrong API key today (FR-011, Edge Cases), so a
client cannot tell which condition applied:

| Condition | Response |
|---|---|
| Unknown secret | Existing `Invalid API key` error |
| Expired (`expires_at` passed) | Same |
| Revoked | Same |
| Rotated out and past the 24-hour window | Same |
| Owner deactivated | Same |
| Password changed after token creation | Same |
| Feature switched off (`API_TOKENS_ENABLED = False`) | Same, for token secrets only |

A request that is authenticated with a live token but outside its scope is a different case.
It is refused with a dedicated error that names the missing scope, because a client needs to
know which scope to request. Its HTTP status and error code are fixed in the OpenAPI source.

Example refusal for a token without `messages:send`:

```json
{
  "result": "error",
  "msg": "This API token does not have the messages:send scope.",
  "code": "API_TOKEN_SCOPE_MISSING"
}
```

The `code` value `API_TOKEN_SCOPE_MISSING` is a proposal; its final name and HTTP status are
decided with the OpenAPI change in the implementation phase.

## 2. Scopes

Nine scopes (FR-002). Each is independent (no implied scopes, spec Assumptions).

| Scope | What it allows |
|---|---|
| `messages:read` | Read messages, history, search, real-time message events |
| `messages:send` | Send messages, add reactions, upload files |
| `messages:manage` | Edit, move, delete messages |
| `channels:read` | List channels, subscribers, topics |
| `channels:manage` | Create channels, change channel settings and subscriptions |
| `users:read` | List users, profiles, presence |
| `users:manage` | Deactivate and reactivate users, change roles and user groups |
| `organization:manage` | Organization settings, custom emoji, linkifiers, playgrounds |
| `uploads:read` | Download uploaded files attached to messages the token can read |

Effective access (FR-003) is computed per request as the token's scopes ∩ what the owner can do
now. A token never grants more than its owner can do in the web app.

### Handler declarations

Every `rest_path` handler must declare its scope or be marked session-only. A handler without a
declaration refuses token requests (fail closed; research.md, R2). This is checked by a test over
all routes in `zproject/urls.py`.

## 3. Channel limits

For a token with a channel list:

- History, search, channel listing, subscribers and topics return only channels in the list
  (FR-012, FR-017). Direct messages are never returned (FR-013).
- Sending, reactions and uploads are allowed only in listed channels; direct-message sends are
  refused (FR-013).
- Real-time events deliver only for listed channels (FR-016).
- The list is readable by the token itself so client libraries can set up subscriptions
  (FR-018). Proposed endpoint: `GET /api/v1/api_tokens/me`, which returns the token's name, scopes,
  expiry and channel IDs. It does not return the secret.
- A handler not marked channel-aware refuses channel-limited tokens (fail closed).

## 4. Token management endpoints (proposed)

The web app manages tokens through session-authenticated `/json` endpoints. Token management is
not exposed to token-authenticated clients in this release, so a token cannot create or revoke
other tokens. Final paths follow the conventions in `docs/processes/api-design.md` at
implementation time.

| Method and path | Purpose | Who |
|---|---|---|
| `GET /json/api_tokens` | List the caller's tokens | Signed-in member |
| `POST /json/api_tokens` | Create a personal token (returns the secret once) | Members in `can_create_api_tokens_group`; not guests |
| `PATCH /json/api_tokens/<id>` | Change name, scopes, channel list | Owner, subject to FR-014 |
| `POST /json/api_tokens/<id>/rotate` | Rotate the secret (returns the new secret once) | Owner |
| `DELETE /json/api_tokens/<id>` | Revoke | Owner, requester, or administrator (FR-042) |
| `GET /json/api_tokens/<id>/activity` | Activity view | Owner, requester, administrator (FR-047) |
| `GET /json/realm/api_tokens` | Organization-wide list | Administrator (FR-047) |
| `GET /json/users/<id>/api_tokens` | A user's tokens on their profile | Administrator (FR-049) |

### Secret return rules

- The secret is returned only in the response that creates, rotates or delivers it (FR-005).
- No later response includes the secret. List and detail responses include `secret_last_four`
  only.
- Creation returns the secret with `Copy` and `Download zuliprc` available in the web app. The
  zuliprc is generated from the response, not stored.

## 5. Compatibility

- Existing endpoints do not change behavior for full access keys (FR-008, FR-061).
- The per-user and per-bot key regeneration endpoints regenerate only the Full access key and do
  not affect tokens (FR-060).
- Adding fields to existing responses is not planned. Any change to existing response shapes
  needs a separate compatibility review under `docs/processes/api-design.md`.
