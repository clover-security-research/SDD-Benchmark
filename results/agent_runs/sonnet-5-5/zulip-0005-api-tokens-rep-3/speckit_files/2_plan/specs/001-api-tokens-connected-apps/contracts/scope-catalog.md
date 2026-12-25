# Scope catalog and endpoint mapping

Scopes (FR-005) and how they map to existing endpoint families. Each `rest_path` method receives exactly one
`scope:<name>` flag; the final per-endpoint table is generated/verified by the exhaustiveness test (research R2).
Endpoints with no scope are refused for tokens (FR-006).

| Scope | Plain-words text on connect screen | Endpoint families (initial classification) |
|---|---|---|
| `messages:read` | Read messages in channels you can access | `GET /messages`, `/messages/{id}`, `/messages/matches_narrow`, history, `POST /messages/flags` (read-only flag ops excluded: needs `messages:manage`), `/register` + `/events` (message event types), reactions listing |
| `messages:send` | Send messages | `POST /messages`, incoming-webhook URLs, `POST/DELETE /messages/{id}/reactions`, typing |
| `messages:manage` | Edit, delete and mark messages | `PATCH/DELETE /messages/{id}`, flags updates, `mark_all_as_read`, drafts/scheduled messages |
| `channels:read` | See channels and subscriptions | `GET /streams`, `/streams/{id}`, `/users/me/subscriptions`, topics, subscribers |
| `channels:manage` | Create and change channels | `POST/PATCH/DELETE /streams`, subscribe/unsubscribe, default streams, folders |
| `users:read` | See users, groups, presence | `GET /users`, `/users/{id}`, `/user_groups`, presence |
| `users:manage` | Manage users, bots and groups | user create/deactivate/role change, bots, user-group mutation |
| `organization:manage` | Manage organization settings | `/realm/*`, emoji, linkifiers, playgrounds, profile fields, invites, exports |
| `uploads:read` | Download uploaded files | `/user_uploads/…`, `/thumbnail`; `POST /user_uploads` requires `messages:send` |

Never available to tokens regardless of scopes (explicit `NO_TOKEN_ACCESS`): token and connection management
endpoints for creating/rotating tokens (a token cannot mint tokens; except `GET /api_tokens/current`), `fetch_api_key`,
`/users/me/api_key/regenerate`, password/auth settings, and `/json` session-only endpoints.

Channel-limited tokens additionally: only the stream-scoped subset of the above is reachable; any route returning a
direct message, or a direct-message target, is refused (see research R3 / R4).
