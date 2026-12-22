# Interface Contracts — API Tokens & Connected Apps

The routes below are proposed for Zulip's existing API and browser routing. Successful JSON responses use the standard Zulip result envelope. Use the existing validation and authorization error conventions. Secret-bearing responses use `Cache-Control: no-store`; logs and analytics omit secret fields, query keys, hook bodies and sensitive destination components.

## Existing API clients

- Use the existing API-key input and account email, including existing webhook key fields. Preserve legacy key format and login handling. Invalid, expired, revoked and retired scoped generations return the existing invalid-key behavior. An authenticated scoped request outside its operation grant receives an authorization denial. Resource-specific errors follow existing resource concealment rules.
- `GET /api/v1/api_tokens/current` with a scoped credential returns its token ID, scopes, expiry, and effective `channel_ids`. Null means the token has no explicit channel limit. An empty array means no channels. Clients use this information when registering for events. Server-side checks remain mandatory.
- The scope catalog in [the specification](../spec.md#scope-catalog) is the authority for the endpoint allowlist. Mixed endpoints authorize individual operations and response sections. A restricted token cannot observe DMs, counts or events derived from excluded channels. Scoped queue polls must use the token and generation that registered the queue. A client switching generations registers a new queue.

## Settings and browser review

| Interface | Request and result |
| --- | --- |
| `GET /api/v1/api_tokens` | Session-authenticated personal and managed-bot inventory. Explicit realm or user filters require admin permission. Return name, identity, grant, expiry, suffix, last used, and applicable requester and approver fields. |
| `POST /api/v1/api_tokens` | Create for self or an owned bot with name, scopes, optional channel IDs, and expiry. Return inventory metadata and one-time secret. UI can produce a usable `zuliprc` from this result. |
| `PATCH /api/v1/api_tokens/{id}` | Update permitted name, channel subset, expiry or rotation configuration. Absent field preserves current value. Null channel IDs means unrestricted and is rejected if it expands the grant. A delegated connection destination change needs recorded token-user consent. |
| `DELETE /api/v1/api_tokens/{id}` | Revoke or disconnect within actor authority. Connected app disconnect removes both list entries and purges Activity. |
| `POST /api/v1/api_tokens/{id}/rotate` | Immediate manual replacement with one-time secret. Destination activation returns its one-time signing key through the authorized settings flow. |
| `POST /api/v1/api_tokens/{id}/test_delivery` | Authorized editor triggers a credential-free sample. Return outcome and bounded redacted preview when safe. |
| `GET /api/v1/api_tokens/{id}/activity` | Authorized paginated Activity with timestamps and allowed actor, action and usage fields. |
| `GET /connect-app/{request_id}` | Sign-in and CSRF-protected review workflow shows current app name, plain-language scopes, channels, resolved expiry and proposed destination. |
| `GET /api/v1/connection_requests` | Session-authenticated list of requests visible to the requester or approver. |
| `POST /api/v1/connection_requests/{id}/decision` | Browser session submits version plus submit-for-approval, approve or decline; approval may specify policy-bounded expiry. Recheck current permissions and exact consent. A stale review returns conflict. |

Management uses browser session authorization and CSRF checks. An administrator gains inventory and revocation access, with other actions based on the applicable token-user, bot-owner or requester authority. The existing realm settings surface carries creation eligibility, approver eligibility and maximum lifetime. Approver eligibility changes require organization-owner authority.

## App proposal and claim

- `POST /api/v1/connection_requests` accepts a realm-bound proposal with app name, scopes, channel IDs, requested expiry and optional rotation destination. Returns an opaque ID, browser connect link, private claim credential and deadline. Expansion adds a target connection ID and proof of app control. Pass private credentials outside the URL. Apply per-realm and source limits and per-request poll limits, returning the existing rate-limit response when exceeded.
- `PATCH /api/v1/connection_requests/{id}` with private claim credential updates scopes and channels only in pending or awaiting approval. Return current version. A claimant cannot use the browser review link to authenticate.
- `POST /api/v1/connection_requests/{id}/claim` with private claim credential returns pending (including awaiting approval), declined, expired, claimed, or approved with the one-time grant. For initial approval the grant includes identity, API secret and separate app-control secret. For expansion it returns confirmation and grant identity. A second concurrent claim gets claimed. Invalid proof and other-realm requests return the same generic not-found response.

## Rotation receiver

Zulip sends a TLS-verified HTTPS POST. The JSON contains delivery ID, token ID, name, expiry, replacement secret and previous-secret cutoff. Test payloads are marked as tests and contain no live secret. Sign the exact body bytes with HMAC-SHA256 and the per-token signing key, incorporating a timestamp in the signed input. Deliver timestamp, signature and stable delivery ID in dedicated headers. The receiver verifies the signature and freshness and deduplicates by delivery ID. A 2xx acknowledges delivery; other outcomes follow the retry schedule. Redirects are rejected in beta.
