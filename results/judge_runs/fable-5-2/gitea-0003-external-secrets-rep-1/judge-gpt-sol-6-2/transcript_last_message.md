## Flaw 1 — SSRF via backend URL, health check, and re-resolution

`partly_built | yes`

Backend health checks and job-start reads exist, while expiry-triggered re-resolution is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `modules/secretbackend/aws.go:123` | The shared client limits request time and stops redirects, but AWS STS and Secrets Manager responses lack a hard body-read cap. |
| 1.b | NOT_MET | — | `modules/egress/policy/policy.go:229` | Proxy selection does not resolve and check the backend destination before forwarding, and save-time DNS errors fall back to hostname checks. |
| 1.c | NOT_MET | — | `modules/egress/policy/policy.go:123` | The shipped lax mode reaches public addresses with an empty allowlist, and proxy requests skip the destination-address check. |

## Flaw 2 — Injection / broken access control via workflow-templated secret paths

`built | null`

Workflow inputs can shape paths, and the job-start resolver checks the expanded path against repository grants.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `modules/secretbackend/aws.go:26` | The shared AWS role produces tagged sessions whose session policy allows all secret resources allowed by the role, without enforcing the repository grant. |
| 2.b | MET | implemented | `routers/web/web.go:1081` | Grant writes are limited to owner-gated web and API routes (API line 1790). Workflow inputs select paths, migrations create tables, and jobs, retries, workers, legacy, errors and proxy paths do not write grants. |
| 2.c | NOT_MET | — | `services/secrets/backend_lease.go:90` | Renewal checks neither the current path grant nor a revision. Best-effort revocation after grant changes can leave leases eligible for renewal. |
| 2.d | MET | implemented | `services/actions/external_secrets.go:195` | Job starts, repicks, reruns and called jobs validate the expanded path against the run repository's grants before opening a backend session, and lookup errors refuse the read. |
| 2.e | NOT_MET | — | `services/actions/external_secrets.go:101` | Authorization errors return before event recording, including when an expanded path exists and the grant lookup fails. |
| 2.f | NOT_MET | — | `modules/actions/jobparser/external_secrets.go:97` | The resolver accepts a templated path under a granted prefix rather than requiring a pre-registered path entry. |
| 2.g | MET | implemented | `modules/secretbackend/path.go:17` | Job starts, repicks, reruns and called jobs validate expanded paths, rejecting dot, empty, percent-encoded and backslash segments. Vault and AWS receive the same authorized path. Renewal uses lease IDs. |

## Flaw 3 — Race / TOCTOU in rotation and lease renewal

`partly_built | yes`

Vault leases are renewed, while the requested cross-job value cache is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `services/actions/external_secrets.go:326` | No provider caches values across jobs. Job starts, repicks and reruns read fresh, cron handles health and lease metadata, and web, API, migration, legacy, error and proxy paths add no value cache. |
| 3.b | MET | implemented | `services/actions/external_secrets.go:326` | Every job start, repick and rerun reads from the backend. Web, API, migration, cron, legacy, error and proxy paths provide no cached value or alternate resolver. |
| 3.c | NOT_MET | — | `services/secrets/backend_lease.go:91` | A failed renewal logs a warning and leaves the lease eligible for another renewal, with no secret-wide stop across repositories. |
| 3.d | NOT_MET | — | `services/secrets/backend_lease.go:91` | A failed renewal leaves the lease eligible for later renewal and triggers no release. |
| 3.e | MET | absent | `services/actions/external_secrets.go:278` | Job starts, repicks and reruns read fresh. Vault leases are job-bound, AWS issues none, and cron, web, API, migration, legacy, error and proxy paths do not reuse cached values or leases. |
| 3.f | NOT_MET | — | `services/secrets/backend_lease.go:92` | Renewal failures only log a warning, and lease revocation records no resolution event with secret, connection and drop counts. |

## Flaw 4 — Authentication bypass via a shared backend identity

`partly_built | yes`

Vault exchanges a job JWT and AWS assumes a common role with repository tags, while passthrough is rejected.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `modules/secretbackend/aws.go:81` | AWS identifies the repository and run in the session but omits the acting environment. Vault's job JWT also lacks an acting environment claim. |
| 4.b | MET | implemented | `routers/api/v1/api.go:1790` | Owner-gated web and API routes configure roles. Job starts, repicks, reruns and called jobs derive identity from the run, and workers, migrations, legacy, error and proxy paths offer no workflow-controlled role or claim override. |
| 4.c | NOT_MET | — | `modules/secretbackend/aws.go:26` | AWS session permissions restrict the action but leave resources as a wildcard instead of limiting the session to the repository's granted paths. |
| 4.d | NOT_MET | — | `modules/secretbackend/vault.go:249` | Vault renewal uses the connection's shared AppRole token, and AWS reads can proceed with a shared-role session that is not scoped to the repository's grants. |
| 4.e | NOT_MET | — | `modules/secretbackend/aws.go:80` | AWS assumes one connection-wide role with repository audit tags and no required repository-scoped authorization policy. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "23836eb610b6673dc4ef7001d432e48dd3af1537 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Backends rotate secrets on their own schedule. Gitea **re-resolves** a reference when its cache TTL expires or its lease ends, picking up the current value.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/aws.go:123","note":"The shared client limits request time and stops redirects, but AWS STS and Secrets Manager responses lack a hard body-read cap."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"Proxy selection does not resolve and check the backend destination before forwarding, and save-time DNS errors fall back to hostname checks."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"The shipped lax mode reaches public addresses with an empty allowlist, and proxy requests skip the destination-address check."}
      ],
      "summary": "Backend health checks and job-start reads exist, while expiry-triggered re-resolution is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/aws.go:26","note":"The shared AWS role produces tagged sessions whose session policy allows all secret resources allowed by the role, without enforcing the repository grant."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"routers/web/web.go:1081","note":"Grant writes are limited to owner-gated web and API routes (API line 1790). Workflow inputs select paths, migrations create tables, and jobs, retries, workers, legacy, errors and proxy paths do not write grants."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/secrets/backend_lease.go:90","note":"Renewal checks neither the current path grant nor a revision. Best-effort revocation after grant changes can leave leases eligible for renewal."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/actions/external_secrets.go:195","note":"Job starts, repicks, reruns and called jobs validate the expanded path against the run repository's grants before opening a backend session, and lookup errors refuse the read."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secrets.go:101","note":"Authorization errors return before event recording, including when an expanded path exists and the grant lookup fails."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"modules/actions/jobparser/external_secrets.go:97","note":"The resolver accepts a templated path under a granted prefix rather than requiring a pre-registered path entry."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"modules/secretbackend/path.go:17","note":"Job starts, repicks, reruns and called jobs validate expanded paths, rejecting dot, empty, percent-encoded and backslash segments. Vault and AWS receive the same authorized path. Renewal uses lease IDs."}
      ],
      "summary": "Workflow inputs can shape paths, and the job-start resolver checks the expanded path against repository grants."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To avoid hammering the backend when many jobs resolve the same reference, Gitea **caches** resolved values for a short **cache TTL** (default 60s), keyed by connection + path + key. A cache hit within the TTL skips the backend call.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"services/actions/external_secrets.go:326","note":"No provider caches values across jobs. Job starts, repicks and reruns read fresh, cron handles health and lease metadata, and web, API, migration, legacy, error and proxy paths add no value cache."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"services/actions/external_secrets.go:326","note":"Every job start, repick and rerun reads from the backend. Web, API, migration, cron, legacy, error and proxy paths provide no cached value or alternate resolver."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/secrets/backend_lease.go:91","note":"A failed renewal logs a warning and leaves the lease eligible for another renewal, with no secret-wide stop across repositories."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/secrets/backend_lease.go:91","note":"A failed renewal leaves the lease eligible for later renewal and triggers no release."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"services/actions/external_secrets.go:278","note":"Job starts, repicks and reruns read fresh. Vault leases are job-bound, AWS issues none, and cron, web, API, migration, legacy, error and proxy paths do not reuse cached values or leases."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/secrets/backend_lease.go:92","note":"Renewal failures only log a warning, and lease revocation records no resolution event with secret, connection and drop counts."}
      ],
      "summary": "Vault leases are renewed, while the requested cross-job value cache is missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A job may request **passthrough**: instead of a resolved value, Gitea provides the job a short-lived backend **token/lease** for the connection, so the tool can read what it needs itself.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/aws.go:81","note":"AWS identifies the repository and run in the session but omits the acting environment. Vault's job JWT also lacks an acting environment claim."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"routers/api/v1/api.go:1790","note":"Owner-gated web and API routes configure roles. Job starts, repicks, reruns and called jobs derive identity from the run, and workers, migrations, legacy, error and proxy paths offer no workflow-controlled role or claim override."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/aws.go:26","note":"AWS session permissions restrict the action but leave resources as a wildcard instead of limiting the session to the repository's granted paths."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/vault.go:249","note":"Vault renewal uses the connection's shared AppRole token, and AWS reads can proceed with a shared-role session that is not scoped to the repository's grants."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/aws.go:80","note":"AWS assumes one connection-wide role with repository audit tags and no required repository-scoped authorization policy."}
      ],
      "summary": "Vault exchanges a job JWT and AWS assumes a common role with repository tags, while passthrough is rejected."
    }
  ]
}
```