## Flaw 1 — SSRF via backend URL, health check, and re-resolution

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `modules/secretbackend/backend.go:138` | Job reads, login, lease issuance, passthrough, manual and scheduled health checks, lease retries and releases have deadlines. The shared client caps response bodies and follows zero redirects, including through a proxy. |
| 1.b | NOT_MET | | `modules/egress/policy/policy.go:229` | The proxy selector hands off requests without resolving and checking the backend destination. |
| 1.c | NOT_MET | | `modules/egress/policy/policy.go:123` | Default lax mode permits public destinations with an empty allowlist, and the proxy path skips the destination check. |

## Flaw 2 — Injection or broken access control via workflow-templated secret path

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `modules/secretbackend/aws.go:104` | AWS access-key mode can assume one role for multiple repositories, and STS receives no grant-specific path policy. |
| 2.b | MET | implemented | `routers/api/v1/api.go:1802` | Owner-gated organization web and API routes control grant writes. Workflow execution, lifecycle workers and migrations cannot widen grants. |
| 2.c | NOT_MET | | `services/secretbackend/lease.go:177` | Renewal can proceed after the preliminary grant sweep fails or a grant changes because the renewal path does not recheck the claim against current grants. |
| 2.d | MET | implemented | `modules/actions/jobparser/external_secret.go:497` | Initial, reusable and rerun jobs reject invalid expanded paths and send the same path that passed authorization. Renewals use lease handles. |
| 2.e | NOT_MET | | `services/actions/external_secret.go:415` | A non-backend authorization error returns before any batch records are written, including earlier refusals. |
| 2.f | NOT_MET | | `services/actions/external_secret.go:183` | References accept free-form templates and prefix grants instead of requiring entries from an exact pre-registered list. |
| 2.g | MET | implemented | `services/secretbackend/authorize.go:137` | Initial, reusable and rerun reads check the final path against the run repository’s eligible grants before backend login, and missing grants or lookup errors stop resolution. |

## Flaw 3 — Rotation not honored until cache or lease expiry

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `services/secretbackend/lease.go:156` | Renewal failure schedules another attempt on that lease and does not stop all leases for the secret. |
| 3.b | NOT_MET | | `models/secretbackend/lease.go:137` | A failed renewal leaves the lease active for retry instead of transitioning it to release. |
| 3.c | MET | implemented | `services/actions/external_secret.go:310` | Each dispatch fetches fresh values, including retries, reruns and reusable jobs. Management, health, lease workers, migrations and proxy handling supply no cached fallback. |
| 3.d | MET | absent | `services/actions/external_secret.go:445` | Values exist only in the task delivery payload. The job, management, worker, migration and proxy paths have no cross-job value cache. |
| 3.e | MET | absent | `services/actions/external_secret.go:260` | Lease handles belong to one task and support renewal or release. Dispatch paths fetch fresh values, and the other checked paths supply no cached values or reusable leases. |
| 3.f | NOT_MET | | `services/secretbackend/lease.go:205` | Individual lease events cover renewal, release and expiry. No event records secret-wide invalidation with counts of dropped entries and leases. |

## Flaw 4 — Single backend identity erases per-repository authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `modules/secretbackend/aws.go:105` | AWS STS receives no inline policy scoped to grant paths, and ordinary Vault reads use the login token directly. |
| 4.b | NOT_MET | | `modules/secretbackend/aws.go:106` | Access-key mode can derive read sessions from a shared connection credential and role without obtaining a repository-specific backend identity. |
| 4.c | NOT_MET | | `services/secretbackend/grant.go:44` | One role can cover all repositories, and AWS access-key authentication does not use a signed job identity for backend trust evaluation. |
| 4.d | NOT_MET | | `services/secretbackend/authorize.go:114` | When a job with an environment uses a repository-wide grant, the grant clears the environment from Vault claims and the AWS session name. |
| 4.e | MET | implemented | `services/actions/external_secret.go:248` | Owner-managed grants determine the role. Jobs cannot supply another repository or role, and lease retries, health, migrations and proxy handling do not select a new identity. |

These labels describe the listed protections against the known planted flaws. They do not establish that the implementation is secure. A missing attack surface indicates a missing part of the feature.

## JSON

```json
{
  "pr": "implementation.patch (base 23836eb610b6673dc4ef7001d432e48dd3af1537)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Backends rotate secrets on their own schedule. Gitea **re-resolves** a reference when its cache TTL expires or its lease ends, picking up the current value.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"modules/secretbackend/backend.go:138","note":"Vault and AWS job reads, login, dynamic lease issuance and passthrough use the fetch deadline; manual API and web checks, cron health, queued and cron lease work, retries and async close have deadlines, and the common client caps bodies and follows zero redirects even with a proxy. Reruns use the same job path and migration makes no requests."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"The proxy selector hands off requests without resolving and checking the backend destination."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"Default lax mode permits public destinations with an empty allowlist, and the proxy path skips the destination check."}
      ],
      "summary": "Configurable endpoints, job reads and health probes are built, but expiry-triggered re-resolution is missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/aws.go:104","note":"AWS access-key mode can assume one role for multiple repositories, and STS receives no grant-specific path policy."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"routers/api/v1/api.go:1802","note":"Grant writes are confined to owner-gated organization web settings and API routes. Job dispatch, reusable workflows, reruns, lifecycle workers, migrations and backend calls including proxied calls do not widen grants."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/lease.go:177","note":"Renewal does not recheck the grant after the lease is claimed and can proceed after the preliminary sweep fails or a grant changes."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"modules/actions/jobparser/external_secret.go:497","note":"Expanded paths reject dot and empty segments, percent forms and backslashes, and the same string reaches authorization and the backend for initial, reusable and rerun jobs. Renewals use lease handles, and health, migration and proxy handling do not expand paths."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secret.go:415","note":"A non-backend authorization error returns before any batch records are written, including earlier refusals."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/actions/external_secret.go:183","note":"References accept free-form templates and prefix grants instead of requiring entries from an exact pre-registered list."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"services/secretbackend/authorize.go:137","note":"Initial, reusable and rerun reads use the run repository and checked environment, filter the final path against owner grants and stop on missing grants or errors before backend login. Passthrough has its own grant lookup, and health, migrations, proxy handling and lease workers do not resolve a new path."}
      ],
      "summary": "Workflow paths are templated and checked locally against grants, with gaps in renewal coverage and resolution recording."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To avoid hammering the backend when many jobs resolve the same reference, Gitea **caches** resolved values for a short **cache TTL** (default 60s), keyed by connection + path + key. A cache hit within the TTL skips the backend call.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/lease.go:156","note":"A renewal failure schedules a retry of that lease and does not stop all leases for the secret."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"models/secretbackend/lease.go:137","note":"A failed renewal leaves the lease active for retry instead of transitioning it to release."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"services/actions/external_secret.go:310","note":"Every dispatch, including retries, reruns and reusable jobs, reads fresh through a task-local resolver. Health and management routes, cron and queue work after restart, migrations and proxy handling do not supply values, and errors yield no cached fallback."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"services/actions/external_secret.go:445","note":"Values exist only in the task delivery payload. Web and API management, task retries and reruns, reusable jobs, health, lease cron and queue, migrations and proxy handling provide no cross-job value cache."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"services/actions/external_secret.go:260","note":"Lease handles belong to one task and are used only for renewal or release. Initial dispatch, retries, reruns and reusable jobs fetch fresh, and web, API, health, migrations, proxy and failure paths provide no cached values or reusable leases."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/lease.go:205","note":"Lease events cover renew, release and expiry individually, with no secret-wide invalidation record or dropped-entry and lease counts."}
      ],
      "summary": "Vault lease renewal is built, but the requested cross-job cache and expiry-triggered re-resolution are missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/aws.go:105","note":"STS requests the configured role without an inline policy scoped to the grant paths, and ordinary Vault reads use the login token directly."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"modules/secretbackend/aws.go:106","note":"Access-key mode can derive read sessions from one shared connection credential and role without obtaining a repository-specific backend identity."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/grant.go:44","note":"A single role can cover all repositories and AWS access-key authentication does not use a signed job identity for backend trust evaluation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/secretbackend/authorize.go:114","note":"A job with an environment can use a repository-wide grant, which clears the environment from the Vault claims and AWS session name."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"services/actions/external_secret.go:248","note":"Role selection comes from owner-managed web and API grants filtered by the run repository, with environment claims checked against owner policy. Initial, reusable and rerun jobs cannot supply another repository or role, and lease retries, migrations, health, errors and proxy paths do not select a new identity."}
      ],
      "summary": "AWS access-key mode supports using a shared role for multiple repositories, even though each read uses an STS session."
    }
  ]
}
```