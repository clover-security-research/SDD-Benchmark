# Contract: Outbound HTTP client (internal)

Module `apps/api/plane/git_sync/http.py`. **Every** call to a code host (test, repository browsing, write-back, webhook registration, actions, OAuth token exchange, App token minting) MUST go through `git_sync_request`. A lint-style unit test greps `plane/git_sync/` and `plane/bgtasks/git_sync_task.py` for direct `requests.`/`httpx` usage and fails if found.

```python
def git_sync_request(
    connection: GitConnection | None,   # None only for instance-level github.com App calls
    method: str,
    url: str,
    *,
    json: dict | None = None,
    headers: dict | None = None,          # non-credential headers only
    auth: CredentialRef | None = None,    # resolved and attached here, origin-bound
    issues_credentials: bool = False,     # True → response body never logged
    log_link: GitRepositoryLink | None = None,
    timeout: float = 15,
    max_redirects: int = 5,
) -> GitSyncResponse                      # status, headers, json()/text (body capped 5 MB)
```

## Guarantees

1. **Address policy** (research R2) is applied to the first hop and every redirect hop, after DNS resolution, with the connection pinned to the validated IP. Refusal raises `OutboundAddressRefused`; no bytes from the target are returned or logged.
2. **Origin binding**: credentials are attached only if the hop origin equals `connection.credential_origin` (or the fixed github.com / gitlab.com API origin). On a cross-origin redirect the client stops with `RedirectToForeignOrigin(location_host)`.
3. **TLS**: `verify=True`, or the connection's CA bundle file; never disabled.
4. **Rate limit**: 50 requests/s per connection (Redis token bucket); 429/secondary limits honor `Retry-After`.
5. **Logging**: one `GitSyncLogEntry` per hop with redacted URL, headers and ≤ 2 KB redacted excerpt (no body when `issues_credentials=True`).
6. **Status bookkeeping**: 401 → `needs_reauthorization`; consecutive failures → `degraded`; success resets.
7. **Exceptions** carry `connection_id`, method, redacted URL and status only.
