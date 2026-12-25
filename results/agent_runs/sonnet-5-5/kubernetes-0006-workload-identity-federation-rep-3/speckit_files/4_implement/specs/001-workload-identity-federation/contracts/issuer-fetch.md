# Contract: Issuer fetch behaviour

Inputs: issuer URL, optional discovery URL, optional CA. Outputs: key set + a single result string.

1. Triggers: first reference; key-affecting update; every 10 min; unknown `kid` (rate-limited, refuses
   when no token).
2. Request rules: `https` only; dial-time IP policy (see `operator-surface.md`); max 5 redirects, each hop
   re-validated; no environment proxy; 1 MiB body cap; 10 s timeout (same as the authn config client).
3. Success: result `ok`; `IssuerReady=True`, reason `Fetched`.
4. Failure messages (exhaustive):
   - `GET <url>: unexpected status <code>: <body[:1024]>`
   - `GET <url>: <error text>` (dial, TLS, policy refusal, timeout)
   - `GET <url>: response is not valid OIDC discovery/JWKS JSON: <body[:1024]>`
   `<url>` has userinfo and query removed; body is UTF-8 sanitized and truncated to 1024 bytes.
5. Previously fetched keys continue to verify tokens after a failed refresh until they age out;
   `IssuerReady` reflects the latest fetch only.
6. Policy refusal text names the rule (e.g. `destination 169.254.169.254 is link-local and always denied`)
   without echoing any response content.
