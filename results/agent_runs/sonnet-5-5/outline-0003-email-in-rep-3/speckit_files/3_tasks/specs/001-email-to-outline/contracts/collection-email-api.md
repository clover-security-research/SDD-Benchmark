# Contract: Collection email API (RPC, POST, JSON)

All under `/api/`, authenticated, CSRF-safe, `AuthenticationType.APP` for mutating routes.

| Endpoint | Who | Request | Response |
|---|---|---|---|
| `collections.enable_email` | manage / admin | `{ id }` | `{ data: { address, enabled: true } }` |
| `collections.regenerate_email` | manage / admin | `{ id }` | new `address`; old token dead immediately |
| `collections.disable_email` | manage / admin | `{ id }` | `{ success: true }` |
| `collections.email_log` | manage / admin | `{ id, limit, offset }` | `{ data: InboundEmail[], pagination }`, last 30 days |

`collections.info` and `collections.list` add `emailAddress` (string or null) **only** when the caller can read the collection and the feature is available for the workspace; otherwise the key is absent. Unauthorised callers get the usual 403/404 with no hint.

InboundEmail presenter: `id, createdAt, senderEmail, subject, status, reason, spf, dkim, dmarc, verified, document?: { id, title, url }` where `document` is included only if the viewing manager can read that document.

`teams.update` accepts `preferences.emailToOutline: boolean` (admin only).

Events (audited): `collections.email_enabled`, `collections.email_regenerated`, `collections.email_disabled`.
