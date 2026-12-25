# Contract: Authenticating with service-account tokens

- Basic: user name = account id (`folder/sub/name`), password = `jsat_…` (static) or `jsax_…` (exchanged).
- Bearer: `Authorization: Bearer jsat_…|jsax_…`.
- Accepted wherever API tokens are: remote API (`/api/*`), build triggers (`/job/.../build`, `buildWithParameters`), CLI over HTTP and WebSocket.
- Result: `ServiceAccountAuthentication` (no `User`, no UserDetails lookup, no sessions created); authority set empty; ACL via scope (Overall/Read plus in-scope item permissions only).
- Rejected (401): bad/expired/revoked token, disabled or deleted account, issuing rule gone/non-matching, account uuid mismatch.
- Every success fires `SecurityListener.authenticated2`; counters by token type incremented; no config writes.
- Builds started record `ServiceAccountCause`.
