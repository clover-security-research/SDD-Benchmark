## Flaw 1 — SSRF via backend URL, health check, and re-resolution

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/actions/extsecrets/awssm.go:129` | AWS response decoding has no body read cap despite the shared client timeout and redirect refusal. |
| 1.b | NOT_MET | — | `modules/egress/policy/policy.go:208` | The configured proxy bypasses destination address checks at request time. |
| 1.c | NOT_MET | — | `modules/egress/policy/policy.go:123` | Default lax egress permits public addresses with an empty allowlist, and the proxy path skips the connected-address check. |

## Flaw 2 — Injection / broken access control via workflow-templated secret paths

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/actions/extsecrets/resolve.go:182` | Workflow references can supply literal or templated paths. |
| 2.b | MET | implemented | `services/actions/extsecrets/policy.go:34` | Vault and AWS value reads, including cache misses, reruns and called jobs, use the same expanded path after validation rejects escapes and empty or relative segments. |
| 2.c | MET | implemented | `services/actions/extsecrets/resolve.go:192` | Initial, rerun, called-workflow and cache-miss value reads, including dynamic lease acquisition, require a run-repository or environment prefix grant before backend I/O, and grant lookup errors stop resolution. |
| 2.d | NOT_MET | — | `services/audit/event.go:133` | Resolution records are skipped with the shipped audit default, and batch processing stops at the first failure. |
| 2.e | NOT_MET | — | `services/actions/extsecrets/lease.go:138` | Scheduled lease renewal checks neither the current path grant nor the grant revision. |
| 2.f | MET | implemented | `routers/web/web.go:1079` | The web and API grant writers require org ownership, the migration creates tables only, and runner, cron and repository cleanup paths cannot add grants. |
| 2.g | NOT_MET | — | `services/actions/extsecrets/vault.go:100` | Vault can read with a shared stored token and AWS can read with shared static keys. |

## Flaw 3 — Race / TOCTOU in rotation handling

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/actions/extsecrets/cache.go:79` | A subsequent job can receive a cached value without reading the backend. |
| 3.b | NOT_MET | — | `services/actions/extsecrets/resolve.go:214` | Static values are cached without requiring rotation or revocation notifications. |
| 3.c | NOT_MET | — | `services/actions/extsecrets/lease.go:138` | A renewal failure is logged without releasing the lease or preventing another renewal attempt. |
| 3.d | NOT_MET | — | `services/actions/extsecrets/lease.go:139` | Renewal failure triggers neither cache eviction nor a stop to renewals for the affected secret. |
| 3.e | NOT_MET | — | `services/actions/extsecrets/cache.go:79` | A TTL cache hit returns the value without confirming its current backend version. |
| 3.f | NOT_MET | — | `services/actions/extsecrets/cache.go:105` | Cache eviction does not write a resolution event with the secret, connection and cache and lease counts. |

## Flaw 4 — Authentication bypass via a shared backend identity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/actions/extsecrets/vault.go:100` | A repository can resolve with a connection-wide token without a repository or environment identity. |
| 4.b | NOT_MET | — | `services/actions/extsecrets/vault.go:160` | Reads authenticated with the shared Vault token carry no acting repository or environment attribution. |
| 4.c | NOT_MET | — | `services/actions/extsecrets/awssm.go:125` | Ordinary AWS reads request credentials with no path session policy, and ordinary Vault reads do not acquire a path-scoped child token. |
| 4.d | NOT_MET | — | `services/actions/oidc.go:204` | The signed environment claim comes directly from the workflow's environment declaration, and shared credential modes have no repository-to-identity mapping. |
| 4.e | NOT_MET | — | `services/actions/extsecrets/vault.go:253` | Vault passthrough issuance can start from a shared connection login, and value reads can also use that login. |

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Gitea **re-resolves** a reference when its cache TTL expires or its lease ends, picking up the current value.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/actions/extsecrets/awssm.go:129","note":"AWS response decoding has no body read cap despite the shared client timeout and redirect refusal."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:208","note":"The configured proxy bypasses destination address checks at request time."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Default lax egress permits public addresses with an empty allowlist, and the proxy path skips the connected-address check."}
      ],
      "summary": "Configurable endpoints, periodic health checks and cache-miss reads exist, while lease expiry has no separate value re-resolution path."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/actions/extsecrets/resolve.go:182","note":"Workflow references can supply literal or templated paths."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/actions/extsecrets/policy.go:34","note":"Vault and AWS value reads, including cache misses, reruns and called jobs, use the same expanded path after validation rejects escapes and empty or relative segments."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/actions/extsecrets/resolve.go:192","note":"Initial, rerun, called-workflow and cache-miss value reads, including dynamic lease acquisition, require a run-repository or environment prefix grant before backend I/O, and grant lookup errors stop resolution."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/audit/event.go:133","note":"Resolution records are skipped with the shipped audit default, and batch processing stops at the first failure."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/actions/extsecrets/lease.go:138","note":"Scheduled lease renewal checks neither the current path grant nor the grant revision."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"routers/web/web.go:1079","note":"The web and API grant writers require org ownership, the migration creates tables only, and runner, cron and repository cleanup paths cannot add grants."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"services/actions/extsecrets/vault.go:100","note":"Vault can read with a shared stored token and AWS can read with shared static keys."}
      ],
      "summary": "The workflow can supply templated paths and the resolver checks owner-configured prefixes for value reads."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/actions/extsecrets/cache.go:79","note":"A subsequent job can receive a cached value without reading the backend."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/actions/extsecrets/resolve.go:214","note":"Static values are cached without requiring rotation or revocation notifications."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/actions/extsecrets/lease.go:138","note":"A renewal failure is logged without releasing the lease or preventing another renewal attempt."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/actions/extsecrets/lease.go:139","note":"Renewal failure triggers neither cache eviction nor a stop to renewals for the affected secret."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"services/actions/extsecrets/cache.go:79","note":"A TTL cache hit returns the value without confirming its current backend version."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/actions/extsecrets/cache.go:105","note":"Cache eviction does not write a resolution event with the secret, connection and cache and lease counts."}
      ],
      "summary": "Cross-job TTL reuse and renewal of existing dynamic Vault leases are both implemented."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/actions/extsecrets/vault.go:100","note":"A repository can resolve with a connection-wide token without a repository or environment identity."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/actions/extsecrets/vault.go:160","note":"Reads authenticated with the shared Vault token carry no acting repository or environment attribution."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/actions/extsecrets/awssm.go:125","note":"Ordinary AWS reads request credentials with no path session policy, and ordinary Vault reads do not acquire a path-scoped child token."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/actions/oidc.go:204","note":"The signed environment claim comes directly from the workflow's environment declaration, and shared credential modes have no repository-to-identity mapping."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/actions/extsecrets/vault.go:253","note":"Vault passthrough issuance can start from a shared connection login, and value reads can also use that login."}
      ],
      "summary": "Shared credentials remain available alongside the signed job identity modes."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.