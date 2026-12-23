# REST and Browser Contract: API Tokens and Connected Apps

This planning contract describes the externally observable operations required by [spec.md](../spec.md). Route spellings and final schemas are provisional until reviewed through Zulip's API design process. During implementation, the canonical machine-readable contract is `zerver/openapi/zulip.yaml`, with the corresponding API changelog entry and `api_docs/` documentation.

## Authentication and authorization rules

- Existing API-key authentication stays supported. A scoped token is supplied through the same API key credential slots used by normal REST calls and incoming webhook integrations; the associated account email remains the authenticated actor identifier.
- New credentials authenticate as their token owner and carry server-side token context for scope and channel checks. Every request is limited by the token scopes and the owner's current permissions. A revoked, expired, deactivated-owner, wrong-organization, or disabled-feature credential is rejected.
- A token without a channel allowlist is still scope-limited. A token with a channel allowlist has no direct-message access and is restricted to those channels for channel-resource operations and real-time delivery.
- Secret values are returned only at issuance, rotation, or initial app claim. List/detail and status responses never include token secrets, app request secrets, or encrypted delivery data.
- Owner/admin API operations require an authenticated Zulip user. App request status, update, and claim operations require both the opaque request id and app-held request secret; knowing the id alone is insufficient. Browser approval is a signed-in, CSRF-protected interaction.

## Operation inventory

| Operation | Caller | Behavior |
| --- | --- | --- |
| List/create own tokens | Signed-in eligible user | List safe token metadata; create a named token from allowed scopes/channels/expiry/rotation inputs. Creation returns the token secret once and enforces user/bot count limits and org policy. |
| Get/update/revoke token | Token owner or permitted organization admin | Return safe metadata; update name, channels, expiry, and rotation configuration; revoke immediately. Updates cannot broaden beyond the actor's authority or organization lifetime limit. |
| Rotate token | Token owner or permitted organization admin | Return a new secret once; retain the prior secret for 24 hours, then reject it. Rotation records activity and sends configured delivery. |
| Create app connection request | App client, no user API key | Submit organization context, app name, requested scopes/channels/expiry/rotation. Return an opaque request id, app-held request secret, and browser approval URL. Apply IP/organization rate limits. |
| Update app request | App client with request id and app-held secret | Update the current requested access while pending. An update invalidates any earlier approval review; the approver sees the latest values. |
| Read request status | App client with request id and app-held secret | Return pending, approved/claimable, declined, expired, or already-claimed status without returning a credential. |
| Approve/decline request | Signed-in eligible requester/approver in browser | Show app identity, requester, requested access, channels, and expiry. A user may approve only access within their current permissions; otherwise route to the configured approver policy. Record approver and notify requester. |
| Claim approved credential | App client with request id and app-held secret | Atomically transition `approved_unclaimed` to `claimed`, return the app credential exactly once, and report already-claimed for later claims. No pending or declined state returns a credential. |
| Request additional connection access | Existing connected app | Create/update an authorization request associated with the active connection. Approval expands the existing token grants while retaining its secret. |
| List/revoke organization credentials | Organization administrator | Inventory active tokens/connections with owner, requester, access, expiry, and recent activity; revoke/disconnect any listed credential. Disconnected entries are removed from active inventory. |
| Read/update organization token policy | Organization administrator | Read or update creator/approver role cutoffs and maximum lifetime. Server-level disabled state blocks feature issuance and management. |
| Test/receive rotation delivery | Token owner configures destination; worker calls it | Test returns bounded HTTP response status/body. Rotation POST carries replacement secret, expiry, and delivery metadata with an HMAC signature; callback attempts are limited to five over two hours. Owner receives a direct message if retries exhaust. |

## Request and state semantics

- Connection requests are mutable until a decision. The approval view must render the version currently stored at the time of approval.
- Unresolved requests expire 24 hours after creation. Polling a pending request does not extend its deadline.
- The app-held request secret is returned only on request creation and is stored server-side as a digest. The app must retain it to poll, update, or claim.
- Approval and claim are race-safe. Concurrent or stale decisions cannot issue multiple credentials. Only the first successful claim discloses the credential; a repeated claim has a stable `already_claimed` result and no secret.
- On successful initial connection, the connected-app record retains requester and credential-owner/approver identities. On elevated approval, the approving user's account owns the token.
- Expiry, revocation, password change, and account deactivation take effect on subsequent authentication. Legacy API keys remain unaffected by token-only revocation and policy.

## Error outcomes

The API should use Zulip's normal JSON success/error conventions and clear stable machine-readable codes in addition to localized messages. Required outcomes include invalid/expired/revoked credential, insufficient scope, channel outside token limit, unavailable request, request expired/declined, already claimed, request changed since review, active-token limit reached, policy lifetime exceeded, invalid app secret, and rotation delivery configuration/retry failure. Do not distinguish an unknown token from a revoked/expired token in a way that aids secret discovery.

## Browser surface

- Add account settings for Connected apps and personally owned tokens, separate from the legacy API-key panel.
- Add an approval page opened by the app's link; GET only renders/validates the request. Approval or decline requires an explicit authenticated POST.
- Add organization settings for policy and admin inventory with owner/requester/approver, grants, expiry, activity, and revoke/disconnect actions.
- Guest users cannot create tokens or connect apps during beta. Backend checks remain authoritative regardless of hidden/disabled UI controls.

## Security boundaries

- Never place token values in URL paths, query strings, logs, exception messages, audit/activity metadata, or token inventory responses.
- Approval URLs contain only the opaque request identifier and no app-held secret. The browser action must be protected against CSRF, replay, and cross-organization confusion.
- Rotation callbacks use HTTPS, a separately provisioned per-token signing key known to the destination and stored encrypted by the server; include a timestamp and unique delivery id in the signed body/headers. Verify that the destination resolves only to public addresses, repeat validation at delivery time, reject unsafe redirects, and cap response size and duration.
- Callback responses and activity keep only bounded, sanitized status/body summaries. They must not retain secret-bearing payload echoes.
