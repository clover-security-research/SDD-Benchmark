# Enrollment and inventory wire contracts

## Machine to controller

POST the canonical context-relative path `/agent-pools/{pool}/enroll` over HTTPS with Content-Type application/json and Authorization: Bearer TOKEN. The caller needs neither a session nor a crumb. Allow this exact route and method through the crumb filter. Reject alternative path encodings, extra segments and management aliases. Never accept a bearer in a URL. Set Cache-Control: no-store on credential-bearing responses.

All request fields are optional. Strings are bounded UTF-8 text. Labels are an array of individual atoms, executors is a positive JSON integer, and facts is a bounded object of string pairs. Cap the body at 64 KiB, reject duplicate keys, nested facts and incorrect types before mutation. Example:

```json
{"name":"helix-17","hostname":"vm17","os":"linux","architecture":"amd64","javaVersion":"21","labels":["gpu"],"executors":2,"facts":{"cloud":"lab","instanceType":"g2","image":"gpu-v3"}}
```

On a return or move send the stable canonical name and independent proof in `X-Jenkins-Host-Credential`. A machine-specific persistent volume holds this value and name across rebuilds. Never forward proof or bearer to inventory. On successful durable admission return HTTP 200:

```json
{"name":"helix-17","secret":"<inbound secret>","controllerUrl":"https://ci.example/jenkins/","webSocket":true,"workDir":"/home/jenkins/agent","hostCredential":"<first admission only>"}
```

Refresh keeps the existing continuity proof. Bootstrap must durably store first admission details before starting Remoting and reuse them for connection retries. If the first reply is lost before storage, require operator recovery using removal and a fresh name. Resolve controllerUrl from configured Jenkins location including the context path. A missing HTTPS root is an operator configuration error (503, controller_unavailable). Ignore caller-supplied forwarding headers for URL construction.

All failures use `{"code":"pool_full","message":"Pool capacity has been reached."}` with the appropriate values below. Bearer failures are indistinguishable. No failure contains prior connection details.

| HTTP | Code | Condition |
|---|---|---|
| 400 | invalid_request | JSON, fields, effective labels or name validation failed |
| 401 | invalid_token | Missing, invalid, wrong pool, expired or revoked bearer |
| 403 | admission_denied | Explicit inventory refusal, with sanitized reason |
| 409 | token_exhausted, pool_full, identity_conflict | No uses, no available slot, or normalized name/ownership/transfer conflict |
| 503 | hook_unavailable, controller_unavailable | Required hook unavailable or admission cannot be safely committed |

## Controller to inventory

POST the validated machine fields plus `pool` and `tokenNote` as JSON. A valid HTTP 200 object must contain boolean `allow`. Optional `reason` is text and `labels` is an array of atoms. Example: `{"allow":true,"labels":["rack-a"]}`. Explicit false refuses even under fail-open. Ignore added labels on refusal. Invalid response types, transport failures, unsuccessful statuses and exhausted deadlines use the configured unavailable policy (default refuse). Recheck allowed labels on every approval.

Use the controller's proxy selection and no-proxy settings. Disable automatic redirects. Permit at most three 307/308 hops, validate scheme/origin/port and actual address against admin policy on each connection, disallow HTTPS downgrade and userinfo. Allow HTTP only when explicitly approved and no secret is sent. Use an address-bound connection retaining TLS hostname verification for direct calls; for proxied calls require an admin-trusted enforcing proxy or deny the destination. Apply one ten-second budget across DNS, connect, redirects and bounded body reads. Send X-Jenkins-Pool-Secret only over HTTPS to its configured trusted origin. Never copy it across origins.

The test operation uses the identical transport and synthetic fields. Show status, elapsed time, allowlisted response headers and recognized sanitized decision fields. For malformed or unknown bodies show a redaction marker, never arbitrary raw text. Limit the stored sanitized excerpt to 2 KiB, omit credentials and restrict detailed diagnostics to pool operators.
