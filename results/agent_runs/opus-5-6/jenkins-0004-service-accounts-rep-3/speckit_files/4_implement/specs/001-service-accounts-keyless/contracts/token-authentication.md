# Contract: Using Service-Account Tokens

Requirements: FR-013 to FR-023, FR-043, FR-044.

## Token format

| Kind | Form |
|---|---|
| Static | `jksa_s_` + 43 base64url characters (256 random bits) |
| Exchanged | `jksa_x_` + base64url(payload) + `.` + base64url(HMAC-SHA256) |

The MAC covers the `jksa_x_` prefix and payload. Clients must treat both kinds as opaque. The maximum length is 6 KB.

## Accepted forms

```http
Authorization: Bearer jksa_…
Authorization: Basic base64("<account id>:jksa_…")
```

- Works for the remote API, build triggers, and the CLI over HTTP and WebSocket (`-bearer`, or `-auth <id>:<token>`).
- With Basic, the user name must be the current id of the token's account under the `IdStrategy`.
- Tokens in a URL or form are never read.

## Outcomes

| Credential | Result |
|---|---|
| Valid | Request runs as the service account; no session, no crumb needed |
| Starts with `jksa_` but malformed, unknown, expired, revoked, or for another id | `401`; no password or anonymous fallback |
| Any, while the controller is still loading accounts | `503` |
| Bearer or Basic without a `jksa_` secret | Handled exactly as before this feature |

An action the token does not allow gives `403`, or `404` where Jenkins hides the item.

## Permissions

- **Items**: only inside granted folders, only granted permissions and what they imply.
- **Controller**: Overall/Read only.
- **Views**: readable inside folders with Item/Read. **Agents, clouds, users**: nothing.
- **Ancestors of a granted folder**: can be passed through in a URL or full name; opening them gives `404`.
- **Service-account pages and user pages**: `404`, whatever the scope.
