# Contract: Outbound requests

`apps/api/plane/git_sync/http.py`. **The only way Git Sync contacts a provider**, including OAuth token exchange. A unit test fails if any other module in `plane/git_sync/` or the Git Sync tasks and views imports `requests`, `urllib` request functions or `httpx`.

```python
client = GitSyncHttpClient(policy=OutboundPolicy.for_connection(connection))
client.request("GET", "/api/v4/version", purpose=CallPurpose.API) -> ProviderResponse
```

Callers pass a **path**, or a full URL taken from a pagination link. Either is resolved against, and must stay within, the connection's origin.

## Steps for each request and each redirect

1. Scheme, host and port equal the allowed origin; otherwise `CrossOriginRedirect`, naming the target.
2. Scheme is `https`, or `http` when self-managed and accepted for this connection.
3. Host is on the permitted-host list, if one is set.
4. Resolve once. **Every** returned address must pass the table below; otherwise `DestinationNotPermitted` and nothing is sent.
5. Take a rate-limit token.
6. Read and decrypt credentials now, not earlier.
7. Connect to the checked address, with the real host name for `Host`, SNI and certificate checks.
8. Read at most 10 MB. Record the call, redacted, whatever the outcome.

| Address | Self-managed | Cloud |
|---|---|---|
| Public | yes | yes |
| `10/8`, `172.16/12`, `192.168/16`, `fc00::/7` | yes | no |
| Cloud metadata, wherever it lies | no | no |
| Loopback, link-local, unspecified, multicast, reserved, CGNAT, and IPv6 forms embedding them | no | no |
| Plane's own host and backing services | no | no |

The list of Plane's own addresses is resolved at most every 60 seconds. If a *configured* backing service cannot be resolved, the last known addresses stay blocked.

Base URL checks on save: `http`/`https`, host present, valid port, optional path; user info, query and fragment refused; IDNA-normalized. IP literals follow the table.

## Limits

| | |
|---|---|
| Timeouts | 15 s connect, 30 s read |
| Redirects | 3, same origin; only `GET` and `HEAD` |
| Rate | 50/second per connection |
| Attempts | 5 in tasks, 1 in interactive requests and tests |
| Listing | 5,000 items |

## What is recorded

- Header values only for: `accept`, `content-type`, `content-length`, `date`, `server`, `via`, `user-agent`, `retry-after`, `x-request-id`, `x-github-request-id`, `x-gitlab-meta`, `x-gitlab-event`, `x-github-event`, `x-github-delivery`, `ratelimit-*`, `x-ratelimit-*`, `location` (query removed), `www-authenticate` (scheme only). All others: name, `[masked]`.
- URLs: values of `token`, `private_token`, `access_token`, `code`, `client_secret`, `secret` and `state` masked, user info removed.
- `CallPurpose.CREDENTIALS`: no bodies. `CallPurpose.OWNER_BROWSE`: no response body.
- Request bodies are never stored.
