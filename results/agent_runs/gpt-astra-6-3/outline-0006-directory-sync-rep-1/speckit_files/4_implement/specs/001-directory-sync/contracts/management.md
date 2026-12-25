# Workspace and sign-in contracts

POST /api/directorySync.<method> uses Outline APP authentication, CSRF protection, validated JSON and standard data or error envelopes. Infer team and actor from session. Reject unavailable features and hidden objects with 404, unauthenticated sessions with 401 and insufficient local ability with 403. Never authorize from cached client state.

| Method | Input → output |
|---|---|
| setEnabled | enabled boolean → enabled. Admin only. |
| setManager | userId, allowed boolean → resulting grant. Admin only, warn that token and mapping control can grant Admin. |
| setApproval | otherTeamId, approved boolean → own approval. Admin only, no team enumeration. |
| info | empty → provider, baseUrl, token dates, enabled, managed people and group totals, last request, 24-hour error count, default role, mappings and rules version. |
| setProvider | provider from Okta, Microsoft Entra ID, JumpCloud, OneLogin or Other → selected preset and guide key. |
| rotateToken | empty → token once and previous expiry. Cache-Control no-store. |
| test | empty → status and exchangeId. Run discovery through the same handler with authorized internal context and record within one second. Provider authentication is verified separately with the copied token. |
| saveRoles | defaultRole, mappings array of externalGroupId and role, expected version → new version. Reject stale versions with 409. |
| log, entry, export | filters plus pagination for log, exchangeId for entry → summaries with pagination, masked detail or streamed JSON array of all matching details. |
| handovers, reassign | pagination or itemId and active local userId → pending list or transferred item. Admin only. |

Connection, roles and diagnostic methods require admin or current manager. Handover remains available after disable. Combine filters with AND across exact status or class like 4xx, method, resource and literal case-insensitive request substring for email or externalId. Search sanitized path, query, headers and body. Pin export to one snapshot ordered by receivedAt and id descending. Detail includes all exchange fields in the data model except internal search text and operator-only metadata.

Get started opens /auth/directory on the account’s workspace with a signed grant in the URL fragment. Strip fragment immediately and POST grant to /auth/directory under rate limiting and same-origin checks. Verify purpose, signature, account, team, generation and absolute seven-day expiry. Load active account and current permissions, issue normal session and redirect to home. Return generic invalid-link response for all failures. No external redirect or changes to general email login.
