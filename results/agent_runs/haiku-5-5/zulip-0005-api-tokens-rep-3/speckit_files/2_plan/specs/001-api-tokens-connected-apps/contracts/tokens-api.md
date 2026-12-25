# Contract: Tokens (users, bots, administrators)

**Feature**: `001-api-tokens-connected-apps` | **Applies to**: FR-001 to FR-010, FR-046 to FR-055

## Token use (public API)

Every existing REST endpoint accepts a token wherever it accepts an API key today
(FR-006): HTTP Basic with the user's email as the username and the token as the
password, the `api_key` parameter of incoming webhook URLs, and the `api_key`
parameter used by the mobile uploads endpoint.

- A token request is authorized when its scopes include the endpoint's required
  scope (research R4). Otherwise it is refused before the view runs, with no change
  made (FR-018).
- Revoked, expired and rotated-out secrets get the same error as an unknown API
  key (FR-008).
- Token requests count toward the same rate limit as API-key requests by the same
  user (FR-065).

`GET /api/v1/tokens/me` (new, token or key auth; FR-024)

Returns the caller's effective access so client libraries can set up restricted
real-time subscriptions automatically:

```json
{
  "result": "success",
  "msg": "",
  "scopes": ["messages:read"],
  "channel_ids": [7],
  "expires_at": "<ISO 8601 or null>"
}
```

`channel_ids` is `null` when the token has no channel limit. The full-access key
returns every scope and `null`.

## Manage tokens (web session, signed-in users)

Used by the Connected apps settings section. Not part of the public API.

| Method and path | Who | Purpose |
|---|---|---|
| `GET /json/api_tokens` | The user (their own) | List the user's tokens and connections, with scopes, channels and expiry. |
| `POST /json/api_tokens` | Members in `can_create_api_tokens_group` (guests refused, FR-058) | Create a personal token or, for a bot the user owns, a bot token (FR-001). Body: `name` (≤60), `scopes`, `channel_ids` (optional, non-empty if present), `expires_in_days` (optional, capped at the organization maximum, FR-049), optional rotation settings. Response includes the secret once (FR-007) and the zuliprc text (FR-009). |
| `PATCH /json/api_tokens/<id>` | Token's user, or connection requester (FR-010) | Rename, change channels or expiry, change scopes (a `scopes_changed` event is recorded). |
| `POST /json/api_tokens/<id>/rotate` | Token's user or requester | Create a new secret, keep the old one for 24 hours (FR-040). Response shows the new secret once. |
| `POST /json/api_tokens/<id>/rotation/signing_secret` | Token's user or requester | Enables rotation and returns the signing secret once (FR-041). |
| `POST /json/api_tokens/<id>/rotation/test` | Token's user or requester | Sends a test delivery and returns the status code and bounded response body (FR-044). |
| `DELETE /json/api_tokens/<id>` | Token's user, requester, or an administrator (FR-046) | Revoke (FR-050). A connection is disconnected: revoked and removed from lists (FR-047). |
| `GET /json/api_tokens/<id>/activity` | Token's user, requester, or an administrator | Lifecycle events and sampled API calls with IP addresses and times (FR-052). |

Limits: 50 active tokens per user and 10 per bot. Creation at the limit is
refused with a message that names which tokens to revoke (spec Edge Cases).

## Administration (organization administrators)

| Method and path | Who | Purpose |
|---|---|---|
| `GET /json/admin/api_tokens` | Administrators | Every token and connection in the organization: owner, requester, approver, scopes, channels, expiry (FR-051). |
| `DELETE /json/admin/api_tokens/<id>` | Administrators | Revoke any token (FR-046). |
| `GET /json/users/<user_id>/api_tokens` | Administrators | The tokens and connections that belong to a user, shown on the user's profile (FR-053, SC-007). |
| `PATCH /json/realm` (existing endpoint, new fields) | Administrators for `max_api_token_lifetime_days`; owners for `can_approve_connection_requests_group` | Organization maximum lifetime (FR-049) and the approval setting (FR-057). Changing the maximum records `max_api_token_lifetime_set_at` (research R12). |

## Errors

- Creation or change that would break a rule (name length, rotation range, HTTP
  hook URL, channel not accessible to the user) is refused with a message that
  says which rule failed (User Story 5, scenario 3).
- Refusals for guests and for users outside the creation group explain why
  (FR-058, FR-059).
- When the operator has turned the feature off, creation is refused; existing keys
  keep working (FR-060).
