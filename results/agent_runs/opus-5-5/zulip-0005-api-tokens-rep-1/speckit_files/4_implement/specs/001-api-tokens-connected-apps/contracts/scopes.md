# Contract: Scope catalog and endpoint scope declarations

**Feature**: `001-api-tokens-connected-apps` | **Plan**: [../plan.md](../plan.md)

## Scope catalog (beta, FR-011)

Scope strings are a public, stable API surface. Apps hard-code them.

| Scope | Plain-language description (connect screen) | Covers |
|---|---|---|
| `messages:read` | Read messages, search, and receive live updates | GET messages, search, single message and history, `matches_narrow`, read receipts, topics, `/register`, `/events` |
| `messages:send` | Send messages, and edit, react to or mark as read your own messages | POST messages, incoming webhooks, uploading files, editing and deleting own messages, reactions, read flags, channel typing |
| `messages:manage` | Edit, move or delete other people's messages, where you're allowed to | Message edit, move or delete of others' messages, topic deletion |
| `channels:read` | See channels and their subscribers | GET channels, subscriptions, subscribers, channel folders |
| `channels:manage` | Create, change, archive and subscribe to channels | Channel creation, settings, (un)subscribe, user topics, channel folders write |
| `users:read` | See users, groups and presence | GET users, user groups, presence, custom profile fields |
| `users:manage` | Manage users, bots and groups, where you're allowed to | User or bot role, deactivation, group membership, custom profile data of others |
| `organization:manage` | Change organization settings, where you're allowed to | `PATCH /realm`, emoji, linkifiers, playgrounds, default channels, invites |
| `uploads:read` | Download files shared in messages you can access | `/user_uploads/…`, thumbnails, avatars |

Every scope is intersected with the token user's current permissions on every
request (FR-004). That happens naturally, because every request acts as the
token's user and goes through the normal permission checks.

## Declaration rule (FR-012)

`zerver/lib/api_token_scopes.py:ENDPOINT_SCOPES` maps every
`(route pattern, HTTP method)` in these lists to an `EndpointScopeRule`:
- `v1_api_and_json_patterns`
- `v1_api_mobile_patterns`
- the upload `rest_path`s
- `zproject/tornado_urls.py`

```python
@dataclass(frozen=True)
class EndpointScopeRule:
    scope: ApiTokenScope | None      # None → forbidden to tokens
    channel_limit: Literal["enforced", "refuse", "not_applicable"]
```

- **Undeclared → refused.** `rest_dispatch` treats a missing entry like
  `scope=None`.
- **Paths outside `rest_dispatch`** call `require_api_token_scope` explicitly:
  incoming webhooks (`messages:send`, `enforced`), tusd (`messages:send`) and
  Tornado `GET /events` (`messages:read`, `enforced`).
- **`channel_limit`**:
  - `"enforced"`: the endpoint is protected by the choke points in research R6.
  - `"refuse"`: channel-limited tokens get 403
    `CHANNEL_LIMITED_TOKEN_NOT_ALLOWED` (FR-016). Examples: DM typing
    notifications (`POST /typing` with `type=direct`), `mark_all_as_read`, and
    `GET /attachments`.
  - `"not_applicable"`: the endpoint never exposes message content, e.g.
    `GET /users` and `PATCH /realm`.

## Always forbidden to tokens (`scope=None`, FR-013)

- `fetch_api_key`, `jwt/fetch_api_key`, `users/me/api_key/regenerate`,
  `bots/{id}/api_key`, `bots/{id}/api_key/regenerate`
- `/api_tokens` (all methods), `/api_tokens/{id}*`, `/realm/api_tokens`,
  `/users/{id}/api_tokens`. **Exception**: `GET /api_tokens/me`, which any token
  may call.
- `/connection_requests*` user-facing endpoints
- `PATCH /settings` (password, email, full name and account settings),
  `DELETE /users/me`, and the `/users/me/*` personal settings that fit no catalog
  scope
- `drafts*`, `scheduled_messages*`, `reminders*`, `attachments*`, `realm/export*`
- `/users/me/subscriptions/properties` and other personal-preferences writes:
  forbidden in the beta (see the spec's Assumptions)

## Completeness test (SC-003)

`zerver/tests/test_api_token_scopes.py` enumerates the URL lists as
`zerver/tests/test_openapi.py:test_openapi_arguments` does. It asserts:
1. every `(route, method)` has an entry;
2. no entry references a removed route;
3. the forbidden list above maps to `scope=None`.

A second test exercises one representative endpoint per scope with:
- a token that has the scope (succeeds),
- a token that lacks it (403 `MISSING_SCOPE`),
- a channel-limited token where applicable.
